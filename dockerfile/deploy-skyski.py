#!/usr/bin/env python3
"""Interactive fresh installation of the verified Skyski single-container image.
Requires an already working, same-host Console Docker Compose and generated Nginx setup.
No production credentials embedded, no database edits, no preinstalled Java.
"""
import argparse
import getpass
import hashlib
import http.cookiejar
import http.client
import json
import os
import re
import secrets
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

IMAGE = "skyskitown/mcsmanager:v10.22.2-skyski"
TAG = "v10.22.2-skyski"
SOURCE = "eeadb619c23a7c7edf66d16ff11aa932dd6adae8"
ARCHIVE = "mcsmanager-v10.22.2-skyski-all-in-one-linux-amd64-docker.tar.gz"
FILES = (ARCHIVE, "ALL-IN-ONE-SHA256SUMS.txt", "ALL-IN-ONE-SOURCE.txt", "ALL-IN-ONE-IMAGE-ID.txt")
ENV_KEYS = ("CONSOLE_DOMAIN", "CONSOLE_PROXY_KEY", "CONSOLE_OIDC_CLIENTS",
            "SKYSKI_EMAIL_GATEWAY_KEY", "SKYSKI_FOXEL_GATEWAY_KEY", "SKYSKI_FOXEL_GATEWAY_HOST",
            "SKYSKI_MCSM_GATEWAY_KEY", "SKYSKI_MCSM_GATEWAY_HOST",
            "SKYSKI_MCSM_SOCKET_ENABLED", "SKYSKI_MCSM_FILES_ENABLED", "SKYSKI_STRICT_DIRECT_ACCESS")
NAME = "MCSManager"
VOLUME = "mcsm-data"
INIT = "MCSManager-init"

class DeployError(Exception):
    pass

def require(condition, message):
    if not condition:
        raise DeployError(message)

def run(args, *, cwd=None, data=None, allow=False, timeout=300):
    result = subprocess.run(args, cwd=cwd, input=data, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=timeout)
    if result.returncode and not allow:
        # Commands or stderr can contain sensitive runtime configuration.
        raise DeployError("命令失败: " + " ".join(args[:2]) + "。请检查本机服务及权限。")
    return result

def docker(*args, **kwargs):
    return run(["docker", *args], **kwargs)

def compose(directory, *args, **kwargs):
    return docker("compose", *args, cwd=directory, **kwargs)

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for block in iter(lambda: fp.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def verify_bundle(directory):
    for name in FILES:
        require((directory / name).is_file(), "缺少发行文件: " + name)
    require((directory / "ALL-IN-ONE-SOURCE.txt").read_text().strip() == SOURCE,
            "不是已验收的一体化构建提交。")
    expected = {}
    for line in (directory / "ALL-IN-ONE-SHA256SUMS.txt").read_text().splitlines():
        match = re.fullmatch(r"([a-f0-9]{64}) [ *]([A-Za-z0-9_.-]+)", line)
        require(match is not None and match[2] not in expected, "校验文件格式异常。")
        expected[match[2]] = match[1]
    require(set(expected) == set(FILES) - {"ALL-IN-ONE-SHA256SUMS.txt"}, "校验文件列表不正确。")
    for name, value in expected.items():
        require(digest(directory / name) == value, "校验失败: " + name)
    image_id = (directory / "ALL-IN-ONE-IMAGE-ID.txt").read_text().strip()
    require(re.fullmatch(r"sha256:[a-f0-9]{64}", image_id), "镜像 ID 格式异常。")
    return image_id

def download_bundle(directory):
    url = "https://api.github.com/repos/SkyskiTown/MCSManager/releases/tags/" + TAG
    q = urllib.request.Request(url, headers={"User-Agent":"Skyski-deployment", "Accept":"application/vnd.github+json"})
    with urllib.request.urlopen(q, timeout=30) as r:
        release = json.load(r)
    require(release["tag_name"] == TAG and not release["draft"] and not release["prerelease"], "发行版未正式发布。")
    assets = {a["name"]: a for a in release["assets"]}
    for name in FILES:
        require(name in assets and re.fullmatch(r"sha256:[a-f0-9]{64}", assets[name].get("digest") or ""),
                "一体化正式附件尚未发布或缺少摘要: " + name)
    for name in FILES:
        asset = assets[name]
        print("下载 " + name, flush=True)
        url = "https://github.com/SkyskiTown/MCSManager/releases/download/" + TAG + "/" + name
        with urllib.request.urlopen(url, timeout=120) as r, (directory / name).open("wb") as f:
            shutil.copyfileobj(r, f)
        require((directory / name).stat().st_size == asset["size"]
                and "sha256:" + digest(directory / name) == asset["digest"], "发行文件下载校验失败。")

def private_write(path, content, mode=0o600):
    fd, name = tempfile.mkstemp(prefix="."+path.name+".", dir=path.parent)
    try:
        with os.fdopen(fd, "w") as fp:
            fp.write(content)
            fp.flush()
            os.fsync(fp.fileno())
        os.chmod(name, mode)
        if path.exists():
            st = path.stat()
            os.chown(name, st.st_uid, st.st_gid)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)

def merge_env(original, updates):
    seen = set()
    out = []
    for line in original.splitlines():
        m = re.match(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=", line)
        if m and m[1] in updates:
            require(m[1] not in seen, "环境变量重复: " + m[1])
            seen.add(m[1])
            out.append(m[1] + "=" + updates[m[1]])
        else:
            out.append(line)
    out.extend(k+"="+v for k,v in updates.items() if k not in seen)
    return "\n".join(out)+"\n"

def validate_host(domain, host):
    label = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    require(re.fullmatch(label+r"(?:\."+label+r")+", domain), "Console 基础域名不正确。")
    require(re.fullmatch(label+r"\."+re.escape(domain), host)
            and host not in ("console."+domain, "email."+domain),
            "必须使用 Console 同一基础域名下的独立管理子域名。")

class Api:
    def __init__(self, origin, central=False, ca_cert=None):
        self.origin = origin
        ctx=ssl.create_default_context(cafile=ca_cert) if ca_cert else ssl.create_default_context()
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),
                        urllib.request.HTTPSHandler(context=ctx),
                        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.central = central
    def request(self, path, body=None):
        headers = {"Content-Type":"application/json","X-Requested-With":"XMLHttpRequest"}
        if self.central:
            headers.update({"Origin":self.origin,"X-Skyski-Request":"1"})
        q = urllib.request.Request(self.origin+path, headers=headers,
                    data=None if body is None else json.dumps(body).encode())
        try:
            with self.opener.open(q,timeout=20) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            raise DeployError("接口请求失败: "+path.split("?")[0]+" (HTTP "+str(e.code)+")") from None

def wait_for(fn, label, seconds=75):
    until = time.monotonic()+seconds
    while time.monotonic()<until:
        try:
            result=fn()
            if result:
                return result
        except (OSError, ValueError, DeployError):
            pass
        time.sleep(1)
    raise DeployError(label)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def verify_public_entry(host, issuer, ca_cert=None, strict=False):
    # Nginx reload is asynchronous. Confirm both exact redirect hops without
    # trusting arbitrary destinations or accepting a bare HTTP 200 as SSO.
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),
        urllib.request.HTTPSHandler(context=ssl.create_default_context(cafile=ca_cert)),
        NoRedirect(),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def redirect(url, expected):
        try:
            with opener.open(url,timeout=10):
                return None
        except urllib.error.HTTPError as e:
            try:
                if e.code not in expected:
                    return None
                return e.headers.get("Location")
            finally:
                e.close()
    if strict:
        for path in ("/","/_skyski/start","/api/auth/"):
            try:
                with opener.open("https://"+host+path,timeout=10):return False
            except http.client.RemoteDisconnected:continue
            except (OSError,urllib.error.URLError):return False
        return True
    start="https://"+host+"/_skyski/start"
    if redirect("https://"+host+"/",(302,303))!=start:
        return False
    target=redirect(start,(303,))
    if not target:
        return False
    parts=urlsplit(target)
    return (parts.scheme=="https" and parts.netloc==urlsplit(issuer).netloc
            and parts.path=="/enter" and parts.query.startswith("state=")
            and not parts.fragment)

def verify_managed_admin(api, host, strict=False):
    # Use the authenticated installer session for a real OIDC flow; no bypass,
    # no local password login, no separate seeded application session.
    origin="https://"+host
    if strict:
        def exchange(step,body):
            req=urllib.request.Request(origin+"/_skyski/provision/"+step,
                data=json.dumps(body).encode(),headers={"Content-Type":"application/json","Origin":api.origin,"X-Skyski-Request":"1"})
            with api.opener.open(req,timeout=20) as r:
                require(r.geturl()==req.full_url and r.status==200,"服务凭证交换失败。")
                return json.load(r)
        prepared=exchange("prepare",{})
        ticket=api.request("/api/provision/ticket",{"host":host,"state":prepared["state"]})
        require(exchange("redeem",{"code":ticket["code"]}).get("ok") is True,"服务凭证兑换失败。")
        with api.opener.open(origin+"/",timeout=20) as r:
            if r.geturl()!=origin+"/" or r.status!=200:return False
    else:
        with api.opener.open(origin+"/_skyski/start",timeout=20) as r:
            if r.geturl()!=origin+"/":return False
    with api.opener.open(origin+"/api/auth/sso/authorize",timeout=30) as r:
        if r.status!=200 or not r.geturl().startswith(origin+"/"):
            return False
    req=urllib.request.Request(origin+"/api/auth/",
        headers={"X-Requested-With":"XMLHttpRequest"})
    with api.opener.open(req,timeout=20) as r:
        user=json.load(r)
    return user.get("status")==200 and user.get("data",{}).get("userName")=="admin"

def render(directory, services, env, cert, key, certificates=None):
    # Run existing checked-out generator inside the installed Console's Python
    # environment. Do not install extra Python dependencies on the host.
    code = """import json,sys
p=json.load(sys.stdin)
ns={'__name__':'skyski_render','__file__':'/app/deploy/render_nginx.py'}
exec(compile(p['source'],ns['__file__'],'exec'),ns)
e=p['env']
print(ns['render'](e['CONSOLE_DOMAIN'],e['CONSOLE_PROXY_KEY'],p['cert'],p['key'],p['services'],
email_gateway_key=e.get('SKYSKI_EMAIL_GATEWAY_KEY',''),
foxel_gateway_key=e.get('SKYSKI_FOXEL_GATEWAY_KEY',''),
foxel_gateway_host=e.get('SKYSKI_FOXEL_GATEWAY_HOST',''),
mcsm_gateway_key=e.get('SKYSKI_MCSM_GATEWAY_KEY',''),
mcsm_gateway_host=e.get('SKYSKI_MCSM_GATEWAY_HOST',''),
mcsm_socket_enabled=e.get('SKYSKI_MCSM_SOCKET_ENABLED')=='1',
mcsm_files_enabled=e.get('SKYSKI_MCSM_FILES_ENABLED')=='1',**({'strict_direct_access':True,'certificates':p['certificates']} if e.get('SKYSKI_STRICT_DIRECT_ACCESS')=='1' else {})),end='')
"""
    payload = dict(source=(directory/"deploy/render_nginx.py").read_text(),
                   services=services,env=env,cert=cert,key=key,certificates=certificates)
    return compose(directory,"exec","-T","console","python","-c",code,data=json.dumps(payload)).stdout

def preflight(directory, service_file, nginx_file):
    require(os.geteuid()==0,"请在 Debian 服务器终端使用 sudo python3 运行脚本。")
    for command in ("docker","nginx","systemctl","openssl"):
        require(shutil.which(command), "缺少程序: "+command)
    require(os.uname().machine=="x86_64","仅支持 Linux x86-64。")
    for p in (directory/".env",directory/"compose.yaml",directory/"deploy/render_nginx.py",service_file,nginx_file):
        require(p.is_file() and not p.is_symlink(),"找不到普通配置文件: "+str(p))
    docker("info")
    require(docker("container","inspect",NAME,allow=True).returncode!=0
            and docker("container","inspect",INIT,allow=True).returncode!=0
            and docker("volume","inspect",VOLUME,allow=True).returncode!=0,
            "检测到现有 MCSManager 容器或数据卷; 此脚本只支持全新部署, 不覆盖数据。")
    for port in (23333,24444):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1",port))
            except OSError:
                raise DeployError("本机端口已被使用: "+str(port)) from None
    env = json.loads(compose(directory,"exec","-T","console","python","-c",
        "import os,json; print(json.dumps(dict(os.environ)))").stdout)
    effective = json.loads(compose(directory,"config","--format","json").stdout)["services"]["console"]
    require(all(env.get(k)==v for k,v in effective.get("environment",{}).items()),
            "Console 当前容器与 Compose 配置不一致, 请先按原方式同步。")
    require(effective.get("ports") and any(str(p.get("published"))=="8090" and
            p.get("target")==8090 and p.get("host_ip")=="127.0.0.1" for p in effective["ports"]),
            "仅支持 Console 已在 127.0.0.1:8090 的标准 Compose 部署。")
    require(env.get("CONSOLE_DOMAIN") and env.get("CONSOLE_PROXY_KEY"),"Console 环境不完整。")
    require(not any(env.get(k) for k in ENV_KEYS if k.startswith("SKYSKI_MCSM_")),
            "Console 已有 MCSManager 配置, 请勿重复安装。")
    services = json.loads(service_file.read_text())
    require(isinstance(services,dict),"服务列表应为 JSON 对象。")
    nginx = nginx_file.read_text()
    def unique(pattern):
        values = set(re.findall(pattern,nginx,re.M))
        require(len(values)==1,"无法识别唯一证书路径; 不覆盖自定义 Nginx。")
        return values.pop()
    strict=env.get("SKYSKI_STRICT_DIRECT_ACCESS")=="1"
    certificates=None
    if strict:
        certificates={}
        for match in re.finditer(r"(?m)^server \{\n\s*listen [^\n]+;\n\s*ssl_certificate (/[A-Za-z0-9_./-]+);\n\s*ssl_certificate_key (/[A-Za-z0-9_./-]+);\n[^\n]+\n[^\n]+\n\s*server_name ([a-z0-9.-]+);",nginx):
            crt,priv,host=match.groups()
            require(host not in certificates,"证书域名重复。")
            certificates[host]=[crt,priv]
        central="console."+env["CONSOLE_DOMAIN"]
        require(set(certificates)=={central,*services},"无法识别独立域名证书配置。")
        cert,key=certificates[central]
    else:
        cert=unique(r"^\s*ssl_certificate\s+(/[A-Za-z0-9_./-]+);")
        key=unique(r"^\s*ssl_certificate_key\s+(/[A-Za-z0-9_./-]+);")
    require(all(Path(p).is_file() for pair in (certificates or {"central":[cert,key]}).values() for p in pair),"证书文件不存在。")
    require(render(directory,services,env,cert,key,certificates)==nginx,
            "Nginx 现有配置不是当前生成器的原样输出; 为保护其他服务, 已停止。")
    loaded = run(["nginx","-T"])
    require("# configuration file "+str(nginx_file)+":" in loaded.stdout,
            "指定的 Nginx 文件未加载。")
    require("conflicting server name" not in loaded.stderr,"存在重复的 Nginx 域名。")
    return env, services, nginx, cert, key, certificates

BIND_CODE = r"""
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const input=JSON.parse(fs.readFileSync(0,'utf8'));
const p='/data/web/data/SystemConfig/config.json', dir='/data/web/data/User';
const cfg=JSON.parse(fs.readFileSync(p,'utf8'));
const matches=fs.readdirSync(dir).filter(n=>n.endsWith('.json')).map(n=>{
const f=path.join(dir,n); return [f,JSON.parse(fs.readFileSync(f,'utf8'))];
}).filter(([f,u])=>u.userName==='admin'&&u.permission===10);
if(matches.length!==1||matches[0][1].ssoBound)throw Error('Expected fresh local admin');
const [file,user]=matches[0]; user.ssoBound=true;user.ssoSub=input.subject;
Object.assign(cfg,{httpIp:'127.0.0.1',httpPort:23333,ssl:false,prefix:'',
reverseProxyMode:true,reverseProxyHeader:'X-Real-IP',loginCheckIp:false,
enableApiKey:false,dataPlane:'proxy',ssoEnabled:true,ssoType:'oidc',
ssoOnlyMode:true,ssoAutoRedirect:true,ssoProviderName:'Skyski Console',
ssoIssuer:input.issuer,ssoScopes:'openid profile',ssoClientId:'mcsm',
ssoClientSecret:input.secret,ssoCallbackUrl:'https://'+input.host+'/api/auth/sso/callback',
ssoUserIdField:'sub',ssoTokenAuthMethod:'client_secret_basic'});
function save(f,v){const t=f+'.'+crypto.randomUUID()+'.tmp';
fs.writeFileSync(t,JSON.stringify(v,null,2)+'\n',{mode:0o600,flag:'wx'});fs.renameSync(t,f);}
save(file,user);save(p,cfg);
"""

def deploy(args):
    directory = Path(args.console_dir or input("已有 Console 项目目录 [/opt/Skyski-Console]: ").strip()
                     or "/opt/Skyski-Console").resolve()
    service_file = (directory/args.services).absolute()
    nginx_file = Path(args.nginx_config).absolute()
    env,services,old_nginx,cert,key,certificates = preflight(directory,service_file,nginx_file)
    domain = env["CONSOLE_DOMAIN"]
    issuer = "https://console."+domain
    host = args.host or input("MCSManager 管理域名 [mcsm."+domain+"]: ").strip() or "mcsm."+domain
    validate_host(domain,host)
    require(host not in services,"该域名已经配置, 不覆盖。")
    require("'" not in (env.get("CONSOLE_OIDC_CLIENTS") or ""),"原 OIDC 配置含特殊引号, 请使用人工迁移方式。")
    strict=env.get("SKYSKI_STRICT_DIRECT_ACCESS")=="1"
    target_cert,target_key=cert,key
    if strict:
        target_cert=str(Path(getattr(args,"cert",None) or input("MCSManager HTTPS 证书路径 [/etc/letsencrypt/live/"+host+"/fullchain.pem]: ").strip() or "/etc/letsencrypt/live/"+host+"/fullchain.pem").absolute())
        target_key=str(Path(getattr(args,"cert_key",None) or input("MCSManager HTTPS 私钥路径 [/etc/letsencrypt/live/"+host+"/privkey.pem]: ").strip() or "/etc/letsencrypt/live/"+host+"/privkey.pem").absolute())
        require(all(re.fullmatch(r"/[A-Za-z0-9_./-]+",p) and Path(p).is_file() for p in (target_cert,target_key)),"MCSManager 证书或私钥路径错误。")
        require(run(["openssl","x509","-in",target_cert,"-noout","-checkend","86400"],allow=True).returncode==0,"MCSManager 证书已过期或不足 24 小时。")
        require(run(["openssl","x509","-in",target_cert,"-pubkey","-noout"]).stdout.strip()==run(["openssl","pkey","-in",target_key,"-pubout"],data="").stdout.strip(),"MCSManager 证书与私钥不匹配。")
        certificates={**certificates,host:[target_cert,target_key]}
    check = run(["openssl","x509","-in",target_cert,"-noout","-checkhost",host])
    require("does match certificate" in check.stdout,"HTTPS 证书未覆盖 MCSManager 域名。")
    clients=json.loads(env.get("CONSOLE_OIDC_CLIENTS") or "{}")
    require(isinstance(clients,dict) and "mcsm" not in clients,"已有 mcsm OIDC 客户端, 不覆盖。")
    print("请先在 DNS 中确认 "+host+" 指向本服务器。")
    require(input("确认全新部署、DNS 已设置并已备份 Console 数据? 输入 YES: ").strip()=="YES","已取消。")
    # Download or validate the exact release artifact before requesting credentials.
    with tempfile.TemporaryDirectory(prefix="skyski-download-") as tmp:
        bundle=Path(args.bundle).resolve() if args.bundle else Path(tmp)
        if not args.bundle:
            download_bundle(bundle)
        image_id=verify_bundle(bundle)
        existing=docker("image","inspect","--format","{{.Id}}",IMAGE,allow=True)
        require(existing.returncode!=0 or existing.stdout.strip()==image_id,
                "本机同名镜像不同, 不自动覆盖。")
        docker("load","-i",str(bundle/ARCHIVE),timeout=600)
        require(docker("image","inspect","--format","{{.Id}}",IMAGE).stdout.strip()==image_id,"导入镜像 ID 不一致。")
    # All credentials go only to the operator-confirmed HTTPS Console.
    ca_cert=str(Path(args.ca_cert).resolve()) if args.ca_cert else None
    if ca_cert:
        require(Path(ca_cert).is_file(),"CA 证书不存在。")
        ssl.create_default_context(cafile=ca_cert)
    api=Api(issuer,True,ca_cert)
    name=input("Console 管理员用户名: ").strip()
    password=getpass.getpass("Console 管理员密码: ")
    login=api.request("/api/login",{"name":name,"password":password})
    del password
    require(login.get("requires_totp") is True,"未收到独立二步验证挑战, 请检查 Console。")
    api.request("/api/verify",{"code":getpass.getpass("身份验证器 6 位动态验证码: "),"remember":False})
    me=api.request("/api/me")
    require(me.get("role")=="admin" and me.get("name")==name,"必须使用 Console 管理员。")
    catalog=api.request("/api/admin/catalog")
    require(not any(s["host"]==host for s in catalog["services"]),"Console 已有该服务, 不覆盖。")
    owners=[u for u in catalog["users"] if u["name"]==name and u["role"]=="admin" and u["active"]]
    require(len(owners)==1 and owners[0].get("subject"),"无法确认管理员绑定身份。")
    subject=owners[0]["subject"]
    oidc, gateway, chunk=(secrets.token_hex(32) for _ in range(3))
    clients["mcsm"]=dict(host=host,redirect_uri="https://"+host+"/api/auth/sso/callback",secret=oidc,require_pkce=True)
    updated={**env,"SKYSKI_MCSM_GATEWAY_HOST":host,"SKYSKI_MCSM_GATEWAY_KEY":gateway,
             "SKYSKI_MCSM_SOCKET_ENABLED":"1","SKYSKI_MCSM_FILES_ENABLED":"1",
             "CONSOLE_OIDC_CLIENTS":json.dumps(clients,separators=(",",":"))}
    new_services={**services,host:"127.0.0.1:23333"}
    candidate=render(directory,new_services,updated,cert,key,certificates)
    env_file=directory/".env"
    old_env=env_file.read_text()
    old_services=service_file.read_text()
    old_mode=nginx_file.stat().st_mode & 0o777
    backup=Path(tempfile.mkdtemp(prefix="skyski-mcsm-backup-",dir="/root"))
    for file, content in ((backup/"console.env",old_env),(backup/"services.json",old_services),(backup/"nginx.conf",old_nginx)):
        private_write(file,content)
    print("配置备份: "+str(backup))
    env_text=merge_env(old_env,{k:("'"+updated[k]+"'" if k=="CONSOLE_OIDC_CLIENTS" else updated[k])
                     for k in ("SKYSKI_MCSM_GATEWAY_HOST","SKYSKI_MCSM_GATEWAY_KEY",
                     "SKYSKI_MCSM_SOCKET_ENABLED","SKYSKI_MCSM_FILES_ENABLED","CONSOLE_OIDC_CLIENTS")})
    local_pw=secrets.token_urlsafe(22)+"Aa1!"
    private_write(backup/"local-admin.txt","admin\n"+local_pw+"\n")
    managed_env=backup/"mcsm.env"
    private_write(managed_env,"\n".join([
        "MCSM_SKYSKI_NETWORK=host","SKYSKI_MCSM_GATEWAY_HOST="+host,
        "SKYSKI_MCSM_GATEWAY_KEY="+gateway,"SKYSKI_MCSM_CONSOLE_PORT=8090",
        "SKYSKI_MCSM_SOCKET_ENABLED=1","SKYSKI_MCSM_FILES_ENABLED=1",
        "SKYSKI_MCSM_CHUNKS_ENABLED=1","SKYSKI_MCSM_CHUNK_KEY="+chunk])+"\n")
    changed_console=changed_nginx=created_service=created_volume=created_init=created_final=False
    try:
        print("初始化容器及本地管理员...")
        docker("volume","create",VOLUME);created_volume=True
        docker("run","-d","--name",INIT,"-p","127.0.0.1::23333","-v",VOLUME+":/data",IMAGE);created_init=True
        local=Api("http://"+docker("port",INIT,"23333/tcp").stdout.strip())
        status=wait_for(lambda: (r if (r:=local.request("/api/auth/status")).get("status")==200 else None),
                        "初始化容器未就绪。")
        require(status["data"]["isInstall"] is False,"不是全新数据卷。")
        require(local.request("/api/auth/install",{"username":"admin","password":local_pw}).get("status")==200,
                "本地管理员初始化失败。")
        require(local.request("/api/auth/status")["data"]["isInstall"] is True,"管理员未初始化。")
        docker("stop","-t","30",INIT);docker("rm",INIT);created_init=False
        docker("run","--rm","-i","--network","none","--entrypoint","node","-v",VOLUME+":/data",IMAGE,"-e",BIND_CODE,
               data=json.dumps(dict(subject=subject,issuer=issuer,host=host,secret=oidc)))
        print("配置 Console 和正式容器...")
        require(env_file.read_text()==old_env and service_file.read_text()==old_services
                and nginx_file.read_text()==old_nginx,"其他进程修改了配置, 停止以免覆盖。")
        changed_console=True
        private_write(env_file,env_text)
        config=json.loads(compose(directory,"config","--format","json").stdout)["services"]["console"]["environment"]
        require(all(config.get(k)==updated[k] for k in ("CONSOLE_OIDC_CLIENTS","SKYSKI_MCSM_GATEWAY_HOST",
                "SKYSKI_MCSM_GATEWAY_KEY","SKYSKI_MCSM_SOCKET_ENABLED","SKYSKI_MCSM_FILES_ENABLED")),
                "Compose 环境变量解析结果不匹配。")
        compose(directory,"up","-d","--force-recreate","--no-deps","console")
        wait_for(lambda:api.request("/api/me").get("role")=="admin","Console 重建后无法恢复管理员会话。")
        extra=[]
        if ca_cert:
            extra=["--mount","type=bind,src="+ca_cert+",dst=/run/skyski-ca.pem,readonly",
                   "-e","NODE_EXTRA_CA_CERTS=/run/skyski-ca.pem"]
        docker("run","-d","--name",NAME,"--network","host","-v",VOLUME+":/data",
               "--env-file",str(managed_env),"--restart","unless-stopped","--stop-timeout","30",*extra,IMAGE)
        created_final=True
        def healthy():
            return docker("inspect","--format","{{.State.Health.Status}}",NAME).stdout.strip()=="healthy"
        wait_for(healthy,"正式容器健康检查失败。",120)
        print("配置 HTTPS 代理和服务目录...")
        private_write(service_file,json.dumps(new_services,indent=2,ensure_ascii=False)+"\n")
        changed_nginx=True
        private_write(nginx_file,candidate)
        tested=run(["nginx","-t"])
        require("conflicting server name" not in tested.stderr,"Nginx 域名重复。")
        run(["systemctl","reload","nginx"])
        # Check exact catalog absence before registering; never overwrite an existing service.
        api.request("/api/admin/services/create",dict(host=host,title="MCSManager",description="Minecraft 服务器管理",active=True,order=0))
        created_service=True
        require(any(s["host"]==host for s in api.request("/api/me")["services"]),"服务未出现在管理员工作台。")
        # systemctl reload returns before the new worker configuration is active.
        # Allow bounded retries for propagation, but never accept a missing redirect.
        wait_for(lambda:verify_public_entry(host,issuer,ca_cert,strict),
                 "HTTPS 代理未就绪或未认证访问行为不正确。",60)
        print("PASS 未登录访问直接断开连接。" if strict else "PASS 未登录访问通过两段跳转进入 Console。")
        require(verify_managed_admin(api,host,strict),"实际 Console SSO 管理员登录验收失败。")
        print("PASS 实际 Console SSO 管理员登录。")
        try:
            api.request("/api/logout",{})
        except (DeployError,OSError):
            print("请在 Console 中检查并退出本次安装会话。")
        if strict:
            require(verify_public_entry(host,issuer,ca_cert,True),"退出后的匿名访问检查失败。")
        print("部署完成。请通过 "+issuer+" 登录"+("后直接访问 https://"+host if strict else "并点击 MCSManager")+", 完成浏览器验收。")
        print("镜像未预装 Java。按 README 手动安装所需版本。")
        print("本地恢复资料仅保存在 root 私密目录: "+str(backup))
    except BaseException:
        print("安装未完成, 正在尝试恢复原服务配置。",file=sys.stderr)
        errors=[]
        def rollback(label,fn):
            try:fn()
            except BaseException:errors.append(label)
        if created_service:
            def remove_service():
                current=api.request("/api/admin/catalog")
                if any(s["host"]==host for s in current["services"]):
                    api.request("/api/admin/services/"+host+"/delete",{})
            rollback("服务目录",remove_service)
        if changed_nginx:
            rollback("Nginx",lambda:(private_write(nginx_file,old_nginx,old_mode),run(["nginx","-t"]),run(["systemctl","reload","nginx"])))
        if changed_console:
            rollback("Console",lambda:(private_write(env_file,old_env),private_write(service_file,old_services),compose(directory,"up","-d","--force-recreate","--no-deps","console")))
        if created_final:rollback("正式容器",lambda:docker("rm","-f",NAME))
        if created_init:rollback("初始化容器",lambda:docker("rm","-f",INIT))
        if created_volume:print("已保留新建的数据卷, 不自动删除。")
        print("备份位置: "+str(backup),file=sys.stderr)
        if errors:print("需要人工恢复: "+", ".join(errors),file=sys.stderr)
        raise

def main():
    p=argparse.ArgumentParser(description="Skyski Console + MCSManager 一体化首次部署")
    p.add_argument("--console-dir",help="已部署的 Console 项目目录")
    p.add_argument("--host",help="MCSManager 管理域名")
    p.add_argument("--cert",help="严格模式下 MCSManager 独立证书 PEM 路径")
    p.add_argument("--cert-key",help="严格模式下 MCSManager 独立私钥 PEM 路径")
    p.add_argument("--services",default="deploy/services.local.json",help="原服务列表 (相对 Console 目录)")
    p.add_argument("--nginx-config",default="/etc/nginx/conf.d/skyski-console.conf")
    p.add_argument("--bundle",help="已下载并经可信来源核对的四个一体化发行文件所在目录")
    p.add_argument("--ca-cert",help="可选: 私有 PKI 的可信 CA PEM 文件, 不关闭 HTTPS 校验")
    args=p.parse_args()
    try:deploy(args)
    except (DeployError,OSError,ValueError,KeyError,subprocess.SubprocessError,KeyboardInterrupt):
        # Never dump configuration, exception subprocess arguments or credentials.
        e=sys.exc_info()[1]
        print("部署停止: "+(str(e) if isinstance(e,DeployError) else type(e).__name__),
              file=sys.stderr)
        return 1
    return 0

if __name__=="__main__":
    sys.exit(main())

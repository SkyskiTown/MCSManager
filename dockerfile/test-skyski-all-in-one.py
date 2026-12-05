"""Real imported image; no config files, env or commands passed to docker run."""
import http.cookiejar,json,pathlib,subprocess,time,urllib.request,urllib.error,uuid
image="skyskitown/mcsmanager:v10.22.2-skyski"
name="skyski-aio-"+uuid.uuid4().hex[:10]
vol=name+"-data"
def docker(*args):return subprocess.check_output(["docker",*args],text=True).strip()
def exec_node(code,*args):return docker("exec",name,"node","-e",code,*args)
def create():
    docker("run","-d","--name",name,"-p","127.0.0.1::23333","-v",vol+":/data",image)
    url="http://"+docker("port",name,"23333/tcp")
    jar=http.cookiejar.CookieJar()
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(jar))
    def req(path,body=None):
        q=urllib.request.Request(url+path,data=None if body is None else json.dumps(body).encode(),headers={"Content-Type":"application/json","X-Requested-With":"XMLHttpRequest"})
        with opener.open(q,timeout=5) as r:return json.load(r)
    for _ in range(120):
        try:
            status=req("/api/auth/status")
            if status["status"]==200:return url,opener,req,status["data"]
        except (OSError,urllib.error.URLError):pass
        time.sleep(.5)
    raise AssertionError("Auto-initialized application not ready")
def config():
    return json.loads(exec_node("const fs=require('fs');const dir='/data/web/data/RemoteServiceConfig';const names=fs.readdirSync(dir).filter(x=>x.endsWith('.json'));const d=JSON.parse(fs.readFileSync('/data/daemon/data/Config/global.json'));const n=JSON.parse(fs.readFileSync(dir+'/'+names[0]));console.log(JSON.stringify({id:names[0].slice(0,-5),key:d.key,matching:d.key===n.apiKey,count:names.length,bind:d.ip}))"))
def cleanup():subprocess.run(["docker","rm","-f",name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=False)
try:
    docker("volume","create",vol)
    url,opener,req,status=create()
    assert status["isInstall"] is False
    with opener.open(url+"/",timeout=5) as r:assert r.status==200 and b"<html" in r.read().lower()
    before=config()
    assert before["matching"] and before["count"]==1 and before["bind"]=="127.0.0.1" and len(before["key"])==64
    assert docker("exec",name,"id","-u")=="1000"
    assert "21." in docker("exec",name,"java","--version")
    assert not json.loads(docker("inspect",name))[0]["HostConfig"]["Privileged"]
    assert "24444/tcp" not in json.loads(docker("inspect",name))[0]["HostConfig"]["PortBindings"]
    # Native admin setup, no unsafe integration-test bypass or seeded accounts.
    pw="Isolated-"+uuid.uuid4().hex+"-Aa1!"
    assert req("/api/auth/install",{"username":"localadmin","password":pw})["status"]==200
    assert req("/api/auth/status")["data"]["isInstall"] is True
    token=req("/api/auth/token")["data"]
    result=req("/api/instance?daemonId="+before["id"]+"&token="+token,{"nickname":"AIO test","startCommand":"node -e \"setInterval(()=>{},1000)\"","stopCommand":"exit","cwd":"","ie":"utf-8","oe":"utf-8"})
    assert result["status"]==200 and result["data"]["instanceUuid"],result
    instance=result["data"]["instanceUuid"]
    assert req("/api/instance?daemonId="+before["id"]+"&uuid="+instance+"&token="+req("/api/auth/token")["data"])["data"]["config"]["nickname"]=="AIO test"
    print("PASS default image-only boot, real administrator setup and automatic connected daemon")
    docker("stop","--time","30",name)
    docker("rm",name)
    url,opener,req,status=create()
    assert status["isInstall"] is True and config()==before
    assert req("/api/auth/login",{"username":"localadmin","password":pw})["status"]==200
    assert req("/api/instance?daemonId="+before["id"]+"&uuid="+instance+"&token="+req("/api/auth/token")["data"])["data"]["config"]["nickname"]=="AIO test"
    print("PASS recreated container retains administrator, daemon key, node and actual instance")
except BaseException:
    subprocess.run(["docker","logs","--tail","40",name],check=False)
    raise
finally:
    cleanup()
    subprocess.run(["docker","volume","rm",vol],check=False)

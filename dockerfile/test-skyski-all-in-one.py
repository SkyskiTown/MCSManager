"""Real imported image; no config files, env or commands passed to docker run."""
import http.cookiejar,json,os,pathlib,re,subprocess,tempfile,time,urllib.request,urllib.error,uuid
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
        try:
            with opener.open(q,timeout=10) as r:return json.load(r)
        except urllib.error.HTTPError as e:
            raise AssertionError(f'{path.split(chr(63))[0]}: HTTP {e.code}') from e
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
    docker("exec",name,"sh","-c","! command -v java && test -d /data/java")
    assert not json.loads(docker("inspect",name))[0]["HostConfig"]["Privileged"]
    assert "24444/tcp" not in json.loads(docker("inspect",name))[0]["HostConfig"]["PortBindings"]
    # Native admin setup, no unsafe integration-test bypass or seeded accounts.
    pw="Isolated-"+uuid.uuid4().hex[:16]+"-Aa1!"
    assert 9<=len(pw)<=36
    assert req("/api/auth/install",{"username":"localadmin","password":pw})["status"]==200
    assert req("/api/auth/status")["data"]["isInstall"] is True
    token=req("/api/auth/token")["data"]
    result=req("/api/instance?daemonId="+before["id"]+"&token="+token,{"nickname":"AIO test","startCommand":"node -e \"setInterval(()=>{},1000)\"","stopCommand":"exit","cwd":"","ie":"utf-8","oe":"utf-8"})
    assert result["status"]==200 and result["data"]["instanceUuid"],result
    instance=result["data"]["instanceUuid"]
    assert req("/api/instance?daemonId="+before["id"]+"&uuid="+instance+"&token="+req("/api/auth/token")["data"])["data"]["config"]["nickname"]=="AIO test"
    print("PASS default image-only boot without Java, real administrator setup and automatic connected daemon")
    # Install two genuine user-selected JDK archives into the persisted volume,
    # without rebuilding the image, installing OS packages or running as root.
    versions=(("17",os.environ["AIO_TEST_JAVA17"]),("21",os.environ["AIO_TEST_JAVA21"]))
    for version,source in versions:
        target="/data/java/jdk-"+version
        docker("exec",name,"mkdir","-p",target)
        with tempfile.TemporaryFile() as archive:
            subprocess.run(["tar","-C",source,"-cf","-","."],stdout=archive,check=True)
            archive.seek(0)
            subprocess.run(["docker","exec","-i",name,"tar","--no-same-owner","-xf","-","-C",target],stdin=archive,check=True)
        actual=docker("exec",name,target+"/bin/java","--version")
        assert re.search(r"\b"+version+r"\.",actual),actual
    docker("exec",name,"ln","-s","jdk-17","/data/java/default")
    assert re.search(r"\b17\.",docker("exec",name,"java","--version"))
    docker("exec",name,"ln","-sfn","jdk-21","/data/java/default")
    assert re.search(r"\b21\.",docker("exec",name,"java","--version"))
    print("PASS manually installed multiple real Java runtimes, absolute paths and default selection")
    # An actual Java instance launched by the native panel/daemon API, not just
    # java --version. No game download, proprietary license or unsafe test bypass.
    source=r'''import java.nio.file.*;
import java.util.*;
class Probe {
  public static void main(String[] args) throws Exception {
    Path dir=Path.of("/data/java/probe-"+args[0]);
    Files.createDirectories(dir);
    Scanner input=new Scanner(System.in);
    String run=UUID.randomUUID().toString();
    Files.writeString(dir.resolve("run"),run);
    Files.writeString(dir.resolve("version"),System.getProperty("java.version"));
    while(input.hasNextLine()) {
      String line=input.nextLine().trim();
      if(line.equals("stop")) {
        Files.writeString(dir.resolve("stopped"),run);
        return;
      }
      if(line.equals("ping")) Files.writeString(dir.resolve("reply"),run);
    }
  }
}'''
    exec_node("require('fs').writeFileSync('/data/java/Probe.java',process.argv[1])",source)
    def wait_value(fn,label,timeout=60):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            value=fn()
            if value:return value
            time.sleep(.7)
        raise AssertionError(label)
    for version,_ in versions:
        def read_probe(field):
            return exec_node("const fs=require('fs');try{console.log(fs.readFileSync('/data/java/probe-'+process.argv[1]+'/'+process.argv[2],'utf8'))}catch(e){if(e.code!=='ENOENT')throw e}",version,field)
        # Preserve native rate limits between independent requests.
        time.sleep(1.1)
        token=req("/api/auth/token")["data"]
        result=req("/api/instance?daemonId="+before["id"]+"&token="+token,{"nickname":"Java "+version+" lifecycle","startCommand":"/data/java/jdk-"+version+"/bin/java /data/java/Probe.java "+version,"stopCommand":"stop","cwd":"","ie":"utf-8","oe":"utf-8","processType":"general","terminalOption":{"pty":False}})
        assert result["status"]==200 and result["data"]["instanceUuid"],result["status"]
        query="daemonId="+before["id"]+"&uuid="+result["data"]["instanceUuid"]+"&token="+token
        def action(op,extra=""):
            time.sleep(1.1)
            response=req("/api/protected_instance/"+op+"?"+query+extra)
            assert response["status"]==200,(op,response["status"])
        def stopped():
            return req("/api/instance?"+query)["data"]["status"]==0
        action("open")
        first=wait_value(lambda:read_probe("run"),"Java instance did not start")
        assert read_probe("version").startswith(version+".")
        action("command","&command=ping")
        wait_value(lambda:read_probe("reply")==first,"Java instance did not receive command")
        action("restart")
        second=wait_value(lambda:(v if (v:=read_probe("run")) and v!=first else ""), "Java instance did not restart")
        assert read_probe("stopped")==first
        action("command","&command=ping")
        wait_value(lambda:read_probe("reply")==second,"Restarted Java instance did not receive command")
        action("stop")
        wait_value(lambda:read_probe("stopped")==second,"Java instance did not stop cleanly")
        wait_value(stopped,"Panel did not report stopped state")
        print("PASS native instance lifecycle with manually installed Java "+version)
    docker("stop","--time","30",name)
    docker("rm",name)
    url,opener,req,status=create()
    assert status["isInstall"] is True and config()==before
    assert req("/api/auth/login",{"username":"localadmin","password":pw})["status"]==200
    assert req("/api/instance?daemonId="+before["id"]+"&uuid="+instance+"&token="+req("/api/auth/token")["data"])["data"]["config"]["nickname"]=="AIO test"
    for version,_ in versions:
        assert re.search(r"\b"+version+r"\.",docker("exec",name,"/data/java/jdk-"+version+"/bin/java","--version"))
    assert re.search(r"\b21\.",docker("exec",name,"java","--version"))
    print("PASS recreated container retains administrator, daemon key, node, instance and manually installed Java runtimes")
except BaseException:
    logs=subprocess.run(["docker","logs","--tail","40",name],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,check=False).stdout
    for line in logs.splitlines():
        if not re.search(r"key|密钥|token|password|密码|secret",line,re.I):print(line)
    raise
finally:
    cleanup()
    subprocess.run(["docker","volume","rm",vol],check=False)

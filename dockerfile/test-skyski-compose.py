"""Actual disposable Linux host-network Compose smoke; no production volumes."""
import json,os,pathlib,socket,subprocess,tempfile,time,urllib.request,urllib.error
compose=pathlib.Path(__file__).with_name("compose.skyski.yml").resolve()
def port():
    with socket.socket() as s:
        s.bind(("127.0.0.1",0))
        return s.getsockname()[1]
with tempfile.TemporaryDirectory(prefix="mcsm-compose-") as tmp:
    root=pathlib.Path(tmp)
    dp,wp=port(),port()
    assert dp!=wp
    for side in ("daemon","web"):
        for name in ("data","logs"):
            (root/side/name).mkdir(parents=True)
    daemon=root/"daemon/data/Config";daemon.mkdir()
    panel=root/"web/data/SystemConfig";panel.mkdir()
    (daemon/"global.json").write_text(json.dumps(dict(version=2,ip="127.0.0.1",port=dp,prefix="",key="disposable-compose-smoke-key",ssl=False,language="en_us",whiteListPanelIp=True,whiteListPanelIps=["127.0.0.1","::1"],enableSoftShutdown=False)))
    (panel/"config.json").write_text(json.dumps(dict(httpIp="127.0.0.1",httpPort=wp,ssl=False,prefix="",language="en_us",enableApiKey=False,redisUrl="",gzip=False)))
    env={**os.environ,"MCSM_UID":str(os.getuid()),"MCSM_GID":str(os.getgid()),"MCSM_DATA_ROOT":str(root)}
    cmd=["docker","compose","-p","skyski-mcsm-ci","-f",str(compose)]
    def run(*args):return subprocess.check_output(cmd+list(args),env=env,text=True)
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def ready():
        for url in (f"http://127.0.0.1:{dp}/",f"http://127.0.0.1:{wp}/api/auth/status"):
            for _ in range(120):
                try:
                    with opener.open(urllib.request.Request(url,headers={"X-Requested-With":"XMLHttpRequest"}),timeout=1) as r:
                        if r.status==200:
                            if "/api/auth/status" in url:assert json.load(r)["data"]["isInstall"] is False
                            break
                except (OSError,urllib.error.URLError):pass
                time.sleep(.5)
            else:raise AssertionError("Container application not ready")
    try:
        run("config","--quiet")
        run("up","-d","--no-build")
        ready()
        for side in ("web","daemon"):
            cid=run("ps","-q",side).strip();assert cid
            info=json.loads(subprocess.check_output(["docker","inspect",cid],text=True))[0]
            assert info["State"]["Running"] and info["HostConfig"]["NetworkMode"]=="host"
            assert not info["HostConfig"]["Privileged"]
            assert all(m["Destination"]!="/var/run/docker.sock" for m in info["Mounts"])
            assert run("exec","-T",side,"node","--version").strip().startswith("v22.")
        assert "21." in run("exec","-T","daemon","java","--version")
        (root/"daemon/data/persistence-probe.txt").write_text("persistent")
        (root/"web/data/persistence-probe.txt").write_text("persistent")
        old=run("ps","-q","daemon").strip()
        run("up","-d","--force-recreate","--no-build")
        ready()
        assert old!=run("ps","-q","daemon").strip()
        for side in ("daemon","web"):
            assert run("exec","-T",side,"cat",f"/opt/mcsmanager/{side}/data/persistence-probe.txt").strip()=="persistent"
        print("PASS Compose real panel/daemon startup, JDK, isolation and data persistence after recreation")
    except BaseException:
        print(run("logs","--tail","30"))
        raise
    finally:
        run("down","--timeout","10","--remove-orphans")

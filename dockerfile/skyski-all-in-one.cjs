// Auto-create only missing configuration, preserve persisted accounts and instances.
"use strict";
const fs=require("node:fs"), path=require("node:path"), crypto=require("node:crypto"), net=require("node:net");
const {spawn}=require("node:child_process");
const root="/data", home="/opt/mcsmanager";
const mode=process.env.MCSM_SKYSKI_NETWORK||"bridge";
const managed=Boolean(process.env.SKYSKI_MCSM_GATEWAY_KEY);
if(process.getuid()===0) throw Error("Run as a non-root user");
if(!["bridge","host"].includes(mode)) throw Error("MCSM_SKYSKI_NETWORK must be bridge or host");
if(managed && mode!=="host") throw Error("Console gateway mode requires Linux host networking and MCSM_SKYSKI_NETWORK=host");
if(managed && (!process.env.SKYSKI_MCSM_GATEWAY_HOST || !process.env.SKYSKI_MCSM_CHUNK_KEY)) throw Error("Console gateway and chunk settings are required");
const bind=mode==="host"?"127.0.0.1":"0.0.0.0";
process.umask(0o077);
for(const side of ["web","daemon"])for(const name of ["data","logs"])fs.mkdirSync(path.join(root,side,name),{recursive:true,mode:0o700});
fs.mkdirSync(path.join(root,"java"),{recursive:true,mode:0o700});
const dp=path.join(root,"daemon/data/Config/global.json");
const wp=path.join(root,"web/data/SystemConfig/config.json");
const nodes=path.join(root,"web/data/RemoteServiceConfig");
fs.mkdirSync(nodes,{recursive:true,mode:0o700});
function read(file){return JSON.parse(fs.readFileSync(file,"utf8"))}
function create(file,value){
  fs.mkdirSync(path.dirname(file),{recursive:true,mode:0o700});
  const tmp=file+"."+crypto.randomUUID()+".tmp";
  fs.writeFileSync(tmp,JSON.stringify(value,null,2)+"\n",{flag:"wx",mode:0o600});
  try{fs.linkSync(tmp,file)}catch(e){if(e.code!=="EEXIST")throw e}finally{fs.unlinkSync(tmp)}
  return read(file);
}
const daemon=fs.existsSync(dp)?read(dp):create(dp,{version:2,ip:"127.0.0.1",port:24444,prefix:"",key:crypto.randomBytes(32).toString("hex"),ssl:false,language:"zh_cn",whiteListPanelIp:true,whiteListPanelIps:["127.0.0.1","::1"],enableSoftShutdown:false});
if(daemon.ip!=="127.0.0.1"||daemon.port!==24444||daemon.ssl||typeof daemon.key!=="string"||daemon.key.length<32||daemon.whiteListPanelIp!==true||!daemon.whiteListPanelIps?.includes("127.0.0.1"))throw Error("Invalid persisted daemon listener or private key; refusing to overwrite");
if(managed && !fs.existsSync(wp))throw Error("Initialize the administrator in standalone mode and configure Console SSO before enabling the gateway");
const web=fs.existsSync(wp)?read(wp):create(wp,{httpIp:bind,httpPort:23333,ssl:false,prefix:"",language:"zh_cn",enableApiKey:false,redisUrl:"",gzip:false,reverseProxyMode:false,dataPlane:"proxy",ssoEnabled:false,ssoOnlyMode:false,ssoAutoRedirect:false});
if(web.httpIp!==bind||web.httpPort!==23333||web.ssl||web.dataPlane!=="proxy")throw Error("Persisted Web config must match the selected networking mode, port 23333 and proxy data plane; refusing to overwrite");
if(managed && !(web.ssoEnabled&&web.ssoOnlyMode&&web.ssoAutoRedirect&&web.reverseProxyMode))throw Error("Configure Console SSO before enabling its gateway");
if(!managed&&web.ssoEnabled&&web.ssoOnlyMode)throw Error("SSO-only data requires the configured Console gateway");
const existing=fs.readdirSync(nodes).filter(n=>n.endsWith(".json"));
if(!existing.length)create(path.join(nodes,crypto.randomUUID().replaceAll("-","")+".json"),{ip:"127.0.0.1",port:24444,prefix:"",apiKey:daemon.key,remarks:"Local Docker Daemon"});
else if(!existing.some(n=>{const v=read(path.join(nodes,n));return v.ip==="127.0.0.1"&&v.port===24444&&v.apiKey===daemon.key}))throw Error("Existing node configuration does not match the internal daemon; refusing to overwrite");
const children=new Set();
let stopping=false, failed=false, finishTimer;
function shutdown(error=false){
  if(error)failed=true;
  if(stopping)return;
  stopping=true;
  // Stop panel first; ask daemon to terminate and preserve instance shutdown semantics.
  for(const child of children)child.kill("SIGTERM");
  finishTimer=setTimeout(()=>{for(const child of children)child.kill("SIGKILL");process.exit(1)},25000);
  finishTimer.unref();
  if(!children.size)process.exit(failed?1:0);
}
function launch(side){
  const proc=spawn(process.execPath,["--max-old-space-size=8192","--enable-source-maps","app.js"],{cwd:path.join(home,side),env:{...process.env,MCSM_SKYSKI_SIDE:side},stdio:"inherit"});
  children.add(proc);
  proc.on("error",err=>{console.error(side+" launch failed:",err.message);children.delete(proc);shutdown(true);if(!children.size)process.exit(1)});
  proc.on("exit",(code,signal)=>{children.delete(proc);if(!stopping){console.error(side+" exited:",code,signal);shutdown(true)}if(stopping&&!children.size){clearTimeout(finishTimer);process.exit(failed?1:0)}});
}
function listening(port){
  return new Promise(resolve=>{const s=net.connect({host:"127.0.0.1",port});let done=false;const finish=value=>{if(done)return;done=true;s.destroy();resolve(value)};s.setTimeout(1000);s.once("connect",()=>finish(true));s.once("error",()=>finish(false));s.once("timeout",()=>finish(false))});
}
for(const signal of ["SIGTERM","SIGINT"])process.on(signal,()=>shutdown());
(async()=>{
  launch("daemon");
  for(let i=0;i<120;i++){
    if(stopping)return;
    if(await listening(24444)){launch("web");console.log("Skyski MCSManager initialized; Web port 23333, private daemon 24444");return}
    await new Promise(r=>setTimeout(r,500));
  }
  throw Error("Internal daemon did not become ready");
})().catch(e=>{console.error(e.message);shutdown(true)});

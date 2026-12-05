// Fail closed on missing or public management listener configuration.
const fs = require("node:fs");
const { spawn } = require("node:child_process");
const side = process.env.MCSM_SKYSKI_SIDE;
const spec = {
  web: ["data/SystemConfig/config.json", "httpIp", "httpPort"],
  daemon: ["data/Config/global.json", "ip", "port"]
}[side];
if (!spec) throw Error("Unknown image side");
const [file, bind, port] = spec;
const config = JSON.parse(fs.readFileSync(file, "utf8"));
if (config[bind] !== "127.0.0.1" || !Number.isInteger(config[port]) || config[port] < 1024 || config[port] > 65535)
  throw Error("Set the management listener to 127.0.0.1 and a valid unprivileged port before starting");
if (process.argv[2] !== "app.js") throw Error("Unexpected application entrypoint");
const child = spawn(process.execPath, ["--max-old-space-size=8192", "--enable-source-maps", "app.js"], { stdio: "inherit" });
for (const signal of ["SIGTERM","SIGINT"]) process.on(signal, () => child.kill(signal));
child.on("error", err => { console.error(err); process.exit(1); });
child.on("exit", (code, signal) => process.exit(code ?? (signal ? 1 : 0)));

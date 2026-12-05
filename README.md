# MCSManager - Skyski 适配版

## Debian Docker 部署教程

本项目是 [MCSManager 官方项目](https://github.com/MCSManager/MCSManager) 的 Fork, 适配 Skyski Console 统一鉴权与单点登录。当前正式版为 [v10.22.2-skyski](https://github.com/SkyskiTown/MCSManager/releases/tag/v10.22.2-skyski), 对应官方 Web 10.22.2 / Daemon 4.19.4。

本教程使用本仓库发布的实际 Docker 镜像, 不使用官方安装脚本、Docker Hub 官方镜像或 latest 标签, 不需要在 Debian 宿主机安装 Node.js、Java 或编译源码。

- 部署目标: Debian 12/13, amd64 (x86-64), Docker Engine 和 Docker Compose v2。
- 镜像内含 Node.js 22, Daemon 另含 Java 21。
- Web 和 Daemon 使用 Linux host 网络, 管理端口仅监听 127.0.0.1。
- 数据与日志持久化至宿主机; 运行实例使用容器内普通进程, 不挂载宿主机 Docker Socket。
- 测试记录: [原生完整回归](https://github.com/SkyskiTown/MCSManager/actions/runs/47511299143), [Docker 构建、恢复与实际发行包验收](https://github.com/SkyskiTown/MCSManager/actions/runs/47511299121), [正式发布](https://github.com/SkyskiTown/MCSManager/actions/runs/47512080173)。最终发行镜像也通过了 Console 联合验收及官方 Minecraft 1.21.1 实例启动、重启、指令及存档验证。CI 宿主机为 Ubuntu 24.04, 不是 Debian 实机; 本教程按 Debian 官方 Docker 安装方式和已验收的发行包编写, 实际服务器仍需完成文末检查。

## 1. 安装 Docker

以下服务器命令使用 root shell 执行。若使用有 sudo 权限的普通用户, 先执行:

```bash
sudo -i
```

检查系统与架构:

```bash
cat /etc/os-release
dpkg --print-architecture
```

架构必须为 amd64。本发行包不包含 ARM 镜像。

如果已安装 Docker Engine 和 Compose v2, 检查以下命令成功后跳至第 2 步:

```bash
docker version
docker compose version
```

如果是新安装的 Debian, 使用 [Docker 官方 Debian 安装说明](https://docs.docker.com/engine/install/debian/) 安装 Docker Engine 与 Compose 插件:

```bash
apt update
apt install -y ca-certificates curl openssl python3
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc

. /etc/os-release
cat > /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/debian
Suites: $VERSION_CODENAME
Components: stable
Architectures: amd64
Signed-By: /etc/apt/keyrings/docker.asc
EOF

apt update
apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
systemctl enable --now docker
docker version
docker compose version
```

已有 Docker 或 containerd 服务的服务器不要直接卸载旧软件包; 先确认现有业务、备份与软件包冲突。已有 Docker 的服务器也应安装 curl、openssl、python3。

## 2. 下载正式发行包

默认安装目录为 /opt/skyski-mcsm。先创建目录, 然后下载六个正式附件:

```bash
apt install -y ca-certificates curl openssl python3
install -d -m 0755 /opt/skyski-mcsm
cd /opt/skyski-mcsm

VERSION=v10.22.2-skyski
BASE_URL="https://github.com/SkyskiTown/MCSManager/releases/download/$VERSION"

for FILE in \
  "mcsmanager-$VERSION-linux-amd64-docker.tar.gz" \
  compose.yml DEPLOYMENT.md SHA256SUMS.txt SOURCE_COMMIT.txt IMAGE_IDS.txt
do
  curl --fail --location --retry 3 "$BASE_URL/$FILE" -o "$FILE" || exit 1
done

sha256sum -c SHA256SUMS.txt || exit 1
test "$(cat SOURCE_COMMIT.txt)" = 320ae29ecd1420f146d3b6e6f2b9ecceeba9b5c5 || exit 1
```

所有校验项均必须显示 OK。若服务器无法下载 GitHub 附件, 可在其他电脑从 [Release 页面](https://github.com/SkyskiTown/MCSManager/releases/tag/v10.22.2-skyski) 下载六个文件, 使用 SFTP/SCP 上传至同一目录, 再执行校验。

导入两个镜像:

```bash
docker load -i "mcsmanager-$VERSION-linux-amd64-docker.tar.gz"
docker image inspect --format '{{.Id}}' \
  skyskitown/mcsmanager-web:v10.22.2-skyski \
  skyskitown/mcsmanager-daemon:v10.22.2-skyski \
  | diff - IMAGE_IDS.txt
```

diff 无输出并返回 0 表示镜像 ID 一致。不要执行 docker compose pull, 该 Compose 配置使用已导入的本地镜像。

## 3. 初始化配置与数据目录

以下初始化命令仅用于首次安装, 不可在已有业务数据的目录中重复执行。

创建独立、非登录的容器运行用户:

```bash
cd /opt/skyski-mcsm
id skyski-mcsm >/dev/null 2>&1 || \
  useradd --system --user-group --no-create-home --shell /usr/sbin/nologin skyski-mcsm
```

先检查 TCP 23333、24444 端口是否已被其他服务使用:

```bash
ss -ltnp | grep -E ':(23333|24444)[[:space:]]' || true
```

如果已有占用, 不要停止其他业务; 先决定两个未占用端口, 并同步修改下面的配置及 Console 代理设置。以下使用默认端口。

执行初始化脚本。它会生成独立随机 Daemon 密钥, 并创建仅 root 可读的 .env 文件。先以独立运行模式初始化管理员, 再接入 Console。

```bash
cd /opt/skyski-mcsm
python3 - <<'PY'
import json
import os
import pathlib
import pwd
import secrets
import uuid

base = pathlib.Path("/opt/skyski-mcsm")
root = base / "persist"
env = base / ".env"
if root.exists() or env.exists():
    raise SystemExit("Data directory or .env already exists; refusing to overwrite")

user = pwd.getpwnam("skyski-mcsm")
uid, gid = user.pw_uid, user.pw_gid
if uid == 0 or gid == 0:
    raise SystemExit("Use an unprivileged UID and GID")

os.umask(0o077)
key = secrets.token_hex(32)

for side in ("web", "daemon"):
    for name in ("data", "logs"):
        (root / side / name).mkdir(parents=True)

def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")

write_json(root / "daemon/data/Config/global.json", {
    "version": 2,
    "ip": "127.0.0.1", "port": 24444, "prefix": "",
    "key": key, "ssl": False, "language": "zh_cn",
    "whiteListPanelIp": True,
    "whiteListPanelIps": ["127.0.0.1", "::1"],
    "enableSoftShutdown": False
})
write_json(root / "web/data/SystemConfig/config.json", {
    "httpIp": "127.0.0.1", "httpPort": 23333,
    "ssl": False, "prefix": "", "language": "zh_cn",
    "enableApiKey": False, "redisUrl": "", "gzip": False,
    "reverseProxyMode": False, "dataPlane": "proxy",
    "ssoEnabled": False, "ssoOnlyMode": False, "ssoAutoRedirect": False
})
write_json(root / ("web/data/RemoteServiceConfig/" + uuid.uuid4().hex + ".json"), {
    "ip": "127.0.0.1", "port": 24444, "prefix": "",
    "apiKey": key, "remarks": "Local Docker Daemon"
})

env.write_text(
    f"MCSM_DATA_ROOT={root}\n"
    f"MCSM_UID={uid}\nMCSM_GID={gid}\n"
    "SKYSKI_MCSM_GATEWAY_KEY=\n"
    "SKYSKI_MCSM_GATEWAY_HOST=\n"
    "SKYSKI_MCSM_CONSOLE_PORT=8090\n"
    "SKYSKI_MCSM_SOCKET_ENABLED=0\n"
    "SKYSKI_MCSM_FILES_ENABLED=0\n"
    "SKYSKI_MCSM_CHUNKS_ENABLED=0\n"
    "SKYSKI_MCSM_CHUNK_KEY=\n",
    encoding="utf-8"
)
os.chmod(env, 0o600)
for path in (root, *root.rglob("*")):
    os.chown(path, uid, gid)
    os.chmod(path, 0o700 if path.is_dir() else 0o600)
print("Initial configuration created")
PY
```

数据目录如下:

```text
/opt/skyski-mcsm/
  compose.yml
  .env
  persist/
    web/
      data/
      logs/
    daemon/
      data/
        Config/global.json
        InstanceData/
      logs/
```

配置和密钥均为本机私密数据, 不要上传 GitHub。InstanceData 目录由 Daemon 按需建立, 存放实例文件。

## 4. 启动 MCSManager

```bash
cd /opt/skyski-mcsm
docker compose --env-file .env -f compose.yml config --quiet
docker compose --env-file .env -f compose.yml up -d --no-build
docker compose --env-file .env -f compose.yml ps
```

查看启动日志:

```bash
docker compose --env-file .env -f compose.yml logs --tail=80
```

检查本地端口和初始化状态:

```bash
ss -ltnp | grep -E ':(23333|24444)[[:space:]]'
curl -fsS http://127.0.0.1:24444/
curl -fsS -H 'X-Requested-With: XMLHttpRequest' \
  http://127.0.0.1:23333/api/auth/status
```

Web 和 Daemon 应监听 127.0.0.1, 不得监听 0.0.0.0。首次启动时 Web 的 isInstall 应为 false。若启动尚未完成, 查看日志后重试。

## 5. 首次登录和管理员初始化

管理端口不对公网开放。请在自己的电脑上打开终端 (不是在服务器执行), 建立 SSH 隧道:

```bash
ssh -N -L 127.0.0.1:23333:127.0.0.1:23333 登录用户名@你的服务器地址
```

将 "登录用户名" 与 "你的服务器地址" 替换成实际值。保持 SSH 隧道运行, 在本机浏览器打开 http://127.0.0.1:23333/ 。

1. 按初始化页面提示创建管理员, 使用独立强密码并安全保存。
2. 登录后检查节点管理, 确认 Local Docker Daemon 已连接。
3. 若节点未连接, 查看 Daemon 日志, 核对地址 127.0.0.1、端口 24444、协议及密钥。密钥保存在 persist/daemon/data/Config/global.json 的 key 字段, 必须与 Web 节点配置中的 apiKey 一致。不要将密钥贴到公开渠道。
4. 如需普通用户, 先创建本地账户, 再按实际职责分配实例权限。
5. 初始化完成后关闭 SSH 隧道, 保持管理端口仅本地可达。

仅需独立管理面板的用户可继续通过 SSH 隧道使用。需要 Skyski Console 统一鉴权的用户继续第 6 步。

## 6. 接入 Skyski Console

本节以 Console、Nginx 和 MCSManager 位于同一台 Debian 主机为前提。Console 必须已安装并可通过可信 HTTPS 访问, 默认内部端口 8090。实际 Console 部署、服务注册与代理配置请参阅 [Skyski-Console 私密仓库](https://github.com/SkyskiTown/Skyski-Console) 的部署教程和 deploy/render_nginx.py; 需有仓库访问权限。

以下域名均为示例, 请替换为实际服务器域名:

- Console: https://console.example.com
- MCSManager: https://mcsm.example.com
- MCSManager 内部地址: 127.0.0.1:23333
- OIDC Client ID: mcsm
- 回调: https://mcsm.example.com/api/auth/sso/callback

### 6.1. 配置身份服务及反向代理

在 Console 中注册实际 MCSManager 域名并授予用户服务访问权限。将 mcsm 客户端加入现有 CONSOLE_OIDC_CLIENTS 对象, 不覆盖其他项目的客户端。client secret 使用独立随机值 (openssl rand -hex 32), 启用 PKCE, 回调严格匹配 HTTPS 域名。客户端配置结构如下:

```json
{
  "mcsm": {
    "host": "mcsm.example.com",
    "redirect_uri": "https://mcsm.example.com/api/auth/sso/callback",
    "secret": "替换为独立OIDC客户端密钥",
    "require_pkce": true
  }
}
```

Console 与 Nginx 还需使用相同的独立 MCSManager 网关密钥、网关域名, 并按实际 Console 部署文档启用终端及文件代理。网关密钥、OIDC 客户端密钥、Daemon 密钥和分片传输密钥必须分别生成, 不复用其他服务密钥。

将实际管理域名映射至 127.0.0.1:23333, 在现有私密 services 配置中增加此项, 使用 Console 仓库中的生成器配置 HTTPS、auth_request、WebSocket 和分片上传代理。不要用普通 proxy_pass 替代鉴权代理, 不要删除已部署的其他虚拟主机。

生成及检查配置后, 先执行 nginx -t, 通过才可重载。不要公开 Console 内部端口、MCSManager 管理端口或 /internal/mcsm/revalidate。

### 6.2. 预绑定 MCSManager 用户

Console 管理员需在用户管理中读取各用户的永久 subject, 并将它与既有 MCSManager 本地账户一一对应。不能依据同名账户自动绑定, 不能使用用户名代替 subject。

启用网关前先停止容器, 备份数据 (见第 8 节):

```bash
cd /opt/skyski-mcsm
docker compose --env-file .env -f compose.yml stop
```

本地用户配置位于 persist/web/data/User/。只在确认目标本地账户与 Console 身份对应后, 将该账户的 ssoSub 设置为 Console 永久 subject, ssoBound 设置为 true。保持原有 uuid、密码哈希、permission 与 instances 不变。确保每个 subject 只绑定一个本地账户, 至少保留一个已绑定的有效管理员。不要把普通账户绑定至管理员。

可以在服务器上使用安全的本地编辑器修改相应 JSON; 完成后检查 JSON 格式、文件所有权和权限。不要复制 CI 测试账户或凭据。实际手工绑定操作应在部署时逐账户确认; 当前 CI 使用明确预绑定的账户验收, 并不会替你自动建立生产账户。

### 6.3. 配置 Web SSO 和容器变量

编辑 persist/web/data/SystemConfig/config.json, 保留所有已有字段, 将以下字段合并到现有 JSON (不要用此片段覆盖整个文件):

```json
{
  "reverseProxyMode": true,
  "reverseProxyHeader": "X-Real-IP",
  "loginCheckIp": false,
  "enableApiKey": false,
  "dataPlane": "proxy",
  "ssoEnabled": true,
  "ssoType": "oidc",
  "ssoOnlyMode": true,
  "ssoAutoRedirect": true,
  "ssoProviderName": "Skyski Console",
  "ssoIssuer": "https://console.example.com",
  "ssoScopes": "openid profile",
  "ssoClientId": "mcsm",
  "ssoClientSecret": "替换为与Console一致的OIDC客户端密钥",
  "ssoCallbackUrl": "https://mcsm.example.com/api/auth/sso/callback",
  "ssoUserIdField": "sub",
  "ssoTokenAuthMethod": "client_secret_basic"
}
```

保留 httpIp=127.0.0.1、httpPort=23333、ssl=false 等本地监听配置。TLS 由 Nginx 处理。

编辑 /opt/skyski-mcsm/.env, 保留 MCSM_DATA_ROOT、MCSM_UID、MCSM_GID, 修改以下变量:

```dotenv
SKYSKI_MCSM_GATEWAY_KEY=替换为与Console和Nginx一致的网关密钥
SKYSKI_MCSM_GATEWAY_HOST=mcsm.example.com
SKYSKI_MCSM_CONSOLE_PORT=8090
SKYSKI_MCSM_SOCKET_ENABLED=1
SKYSKI_MCSM_FILES_ENABLED=1
SKYSKI_MCSM_CHUNKS_ENABLED=1
SKYSKI_MCSM_CHUNK_KEY=替换为独立随机分片传输密钥
```

网关密钥需要与 Console 及 Nginx 配置一致; 分片传输密钥由同一 Compose 文件同时传给 Web、Daemon。启用终端和文件传输前, 确认 Console 代理也已启用相应功能。

保持 .env 为 root 所有、0600 权限, 配置数据仍由专用运行 UID/GID 所有。JSON 语法检查:

```bash
cd /opt/skyski-mcsm
python3 -m json.tool persist/web/data/SystemConfig/config.json >/dev/null
python3 -m json.tool persist/daemon/data/Config/global.json >/dev/null
docker compose --env-file .env -f compose.yml config --quiet
docker compose --env-file .env -f compose.yml up -d --force-recreate --no-build
```

修改 .env 后必须重建容器, 仅执行 restart 不会更新环境变量。不要输出完整 Compose config 到公共日志, 因为其中可能包含密钥。

使用浏览器访问实际 Console HTTPS 域名, 完成密码及二步验证, 再通过服务入口访问 MCSManager。确认管理员、普通用户和未授权用户的表现均正确。启用网关后, 不能再通过本地密码登录或自行绑定 SSO, 也不能通过直接访问 Web 端口绕过网关。若无法登录, 停止服务并使用先前备份排查配置, 不要将管理端口公开。

## 7. 部署 Minecraft 实例

Daemon 已内置 Java 21, 无需在宿主机另装 Java。将自己的 Minecraft/Spigot 服务端及相关文件放在 MCSManager 分配的实例目录, 并使用面板创建普通进程类型的 Java 实例。遵守游戏服务端的 EULA 及许可要求。

示例启动命令 (请将 server.jar 改成实际文件名, 按内存调整参数):

```bash
java -Xms512M -Xmx2G -jar server.jar nogui
```

停止指令通常为 stop。实例工作目录使用 Daemon 容器内部路径 /opt/mcsmanager/daemon/data/InstanceData/..., 不要填写宿主机 /opt/skyski-mcsm/persist/... 路径。实例数据目录已映射到宿主机。

如需对玩家开放游戏端口, 单独配置 Minecraft 监听地址、游戏端口、宿主机防火墙及路由器/云安全组。管理端口 23333、24444 和 Console 内部端口 8090 不得对外开放。此版本未挂载 Docker Socket, 不支持从 MCSManager 内管理宿主机 Docker 容器; 这里的游戏实例是 Daemon 容器内的普通进程。

## 8. 日常维护、备份与升级

服务器上执行:

```bash
cd /opt/skyski-mcsm

# 查看状态
docker compose --env-file .env -f compose.yml ps

# 查看日志
docker compose --env-file .env -f compose.yml logs -f --tail=100

# 启动
docker compose --env-file .env -f compose.yml up -d --no-build

# 重启 (先通过面板正常停止游戏实例)
docker compose --env-file .env -f compose.yml restart

# 停止 (先通过面板正常停止游戏实例)
docker compose --env-file .env -f compose.yml stop
```

容器配置使用 restart: unless-stopped, Docker 服务启动后会恢复原本正在运行的容器。手动停止的容器需按需要再次启动。不要为了更新而删除 persist 目录。

### 8.1. 冷备份

先在面板正常停止全部游戏实例并确认存档保存, 再停止 Web 与 Daemon。备份 persist、.env、compose.yml 和本次版本的校验文件。以下备份放在 /var/backups/skyski-mcsm, 建议另存一份到独立磁盘。

```bash
cd /opt/skyski-mcsm
docker compose --env-file .env -f compose.yml stop
install -d -m 0700 /var/backups/skyski-mcsm
umask 077
BACKUP="/var/backups/skyski-mcsm/mcsm-$(date +%Y%m%d-%H%M%S).tar.gz"
tar -C /opt/skyski-mcsm -czf "$BACKUP" \
  persist .env compose.yml SOURCE_COMMIT.txt IMAGE_IDS.txt SHA256SUMS.txt
sha256sum "$BACKUP" > "$BACKUP.sha256"
tar -tzf "$BACKUP" >/dev/null
docker compose --env-file .env -f compose.yml up -d --no-build
```

备份含账户、密钥和存档, 应严格控制访问权限。另行备份 Console 数据、OIDC 私钥和 Nginx 配置, 否则仅恢复 MCSManager 可能无法恢复统一登录。

### 8.2. 恢复

恢复前停止游戏实例及容器, 确认备份校验通过。在新目录预先解包并检查, 再按维护计划恢复; 不直接覆盖现有唯一数据。示例 (将备份文件路径换成实际路径):

```bash
cd /opt/skyski-mcsm
docker compose --env-file .env -f compose.yml down
BACKUP=/var/backups/skyski-mcsm/你的实际备份文件.tar.gz
sha256sum -c "$BACKUP.sha256" || exit 1
RESTORE=$(mktemp -d /opt/mcsm-restore.XXXXXX)
tar -xzf "$BACKUP" -C "$RESTORE" || exit 1
ls -la "$RESTORE"
```

检查备份版本、文件所有权和 .env 中的绝对数据路径, 确认与本机匹配。将现有 persist 及配置保留为另一份备份, 再将已检查的恢复文件迁回安装目录, 必要时按 .env 中的实际 UID/GID 修正属主。使用同版本的已校验镜像重新启动, 检查用户、节点、实例和存档。切勿在容器运行时覆盖数据。

### 8.3. 升级自定义版本

本项目按官方 Release 一一对应命名。例如 v10.22.2-skyski 对应官方 v10.22.2。

请只从本 Fork 的 Release 下载经过验收的新版本, 停止游戏、冷备份, 核对发行包与源码标识, 导入新版本的两张镜像并使用该版本配套 Compose 配置重建 Web、Daemon。保留原版镜像、原配套 Compose 和备份, 便于回退。不得使用上游官方安装脚本、官方更新包或单独升级其中一侧。Docker 适配版已禁止原地自更新。

新版本迁移需遵守该版本的发行说明; 目前不存在已验收的下一版本迁移流程。

## 9. 部署验收及故障排查

部署完成后逐项确认:

- docker compose ps 显示 Web 和 Daemon 正常运行, 管理监听仅为 127.0.0.1。
- Console HTTPS 证书、二步验证、SSO 回调、管理员与普通用户权限正确。
- 未授权用户、伪造网关请求及外部直连不能访问面板。
- 创建测试实例, 验证启动、终端输入输出、重启与正常停止。
- 实际上传、下载测试文件, 核对字节或 SHA-256; 验证退出后原会话与终端权限撤销。
- 停止测试实例后重建容器, 确认数据和配置保留; 冷备份应能恢复到新目录。
- 在已授权的测试环境验证 Minecraft 实例与存档, 不用生产存档进行破坏性测试。

常见问题:

| 问题 | 检查项 |
| --- | --- |
| 容器启动后退出 | 查看 compose logs; 检查 data/Config/global.json 或 data/SystemConfig/config.json 是否存在、JSON 合法且绑定 127.0.0.1 |
| Permission denied | 检查持久化目录实际 UID/GID 与 .env 一致, 不要使用 chmod 777 |
| 镜像不存在 | 执行第 2 步 docker load 并核对标签; 不执行 docker compose pull |
| 无法连接 Daemon | 核对本地地址、24444、节点密钥、Daemon 日志 |
| Console 返回 403 或循环跳转 | 核对服务授权、域名、网关密钥、OIDC 回调、账户 subject 及 Nginx 代理配置 |
| 终端或分片上传失败 | 检查 Console 代理的功能开关、WebSocket、分片密钥与受控请求大小限制; 不要直接暴露 Daemon |
| 无法启动游戏 | 检查 Java 版本、实例工作目录、启动指令及内存配置 |

## 项目信息

- [Skyski 适配版正式发布](https://github.com/SkyskiTown/MCSManager/releases)
- [Docker 发行配置](dockerfile/compose.skyski.yml)
- [适配说明](SKYSKI-COMPATIBILITY.md)
- [官方上游项目](https://github.com/MCSManager/MCSManager)
- [保留的上游原始 README](README.upstream.md)
- [官方文档](https://docs.mcsmanager.com/zh_cn/), 其中官方安装和在线更新步骤不适用于本适配版。

本项目沿用上游 [Apache License 2.0](LICENSE), 保留原作者版权与许可声明。Skyski 适配版并非 MCSManager 官方发布。

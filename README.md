# MCSManager - Skyski 适配版

基于官方 MCSManager Web 10.22.2 / Daemon 4.19.4, 适配 Skyski Console 统一鉴权。

版本: **v10.22.2-skyski**  
运行环境: Debian/Linux x86-64, Docker。  
部署方式: 一体化镜像, 无需 Compose、Node.js 安装或手动初始化 JSON, 不预装 Java。

## 1. 下载并导入镜像

打开 [v10.22.2-skyski Release](https://github.com/SkyskiTown/MCSManager/releases/tag/v10.22.2-skyski), 下载一体化发行附件:

- mcsmanager-v10.22.2-skyski-all-in-one-linux-amd64-docker.tar.gz
- ALL-IN-ONE-SHA256SUMS.txt
- ALL-IN-ONE-SOURCE.txt
- ALL-IN-ONE-IMAGE-ID.txt

请以 Release 实际附件为准。如果尚未出现带 all-in-one 的文件, 说明正式附件上传尚未完成。仅下载上述一体化镜像及其校验文件。

将四个文件放在同一目录, 校验:

```bash
sha256sum -c ALL-IN-ONE-SHA256SUMS.txt
```

全部 OK 后, 在 Docker 管理界面导入 tar.gz 镜像 (若界面只支持 tar, 先解压 gzip 外层)。也可通过 Debian 终端导入:

```bash
docker load -i mcsmanager-v10.22.2-skyski-all-in-one-linux-amd64-docker.tar.gz
docker image inspect --format '{{.Id}}' skyskitown/mcsmanager:v10.22.2-skyski | diff - ALL-IN-ONE-IMAGE-ID.txt
```

镜像名称: skyskitown/mcsmanager:v10.22.2-skyski。

本镜像是离线 Docker 发行包, 不要求从 Docker Hub 拉取。新 Debian 主机若尚未安装 Docker, 参阅 [Docker 官方 Debian 安装说明](https://docs.docker.com/engine/install/debian/)。

## 2. 创建容器

在 Docker 管理界面选择上述镜像, 创建容器:

| 设置项 | 设置值 |
| --- | --- |
| 容器名称 | MCSManager |
| 网络 | Bridge |
| Web TCP 端口 | 宿主机 23333 -> 容器 23333 |
| 持久化存储 | 命名卷 mcsm-data -> /data |
| 启动命令 | 保持镜像默认 |
| 环境变量 | 默认无需填写 |
| 自动重启 | unless-stopped |
| 停止超时 | 30 秒 |
| 特权模式 | 关闭 |
| Docker Socket | 不挂载 |

建议仅将管理端口绑定到 127.0.0.1, 或限定在可信管理网络并设置防火墙。不要将未初始化的管理面板直接暴露至互联网。Daemon 的 24444 端口只在容器内部使用, 无需映射。

优先使用命名卷, 自动初始化文件权限。如果改用宿主机目录, 必须确保容器 UID/GID 1000 能读取和写入; 不使用 chmod 777。不删除 /data 卷, 以免丢失账号、实例、配置和 Java。

上述操作的 Debian 终端等价命令:

```bash
docker run -d \
  --name MCSManager \
  -p 127.0.0.1:23333:23333 \
  -v mcsm-data:/data \
  --restart unless-stopped \
  --stop-timeout 30 \
  skyskitown/mcsmanager:v10.22.2-skyski
```

## 3. 首次启动

启动容器后, Web、Daemon 及内部节点会自动初始化, 不需要填写节点密钥。

如果使用本机绑定, 在自己的电脑建立 SSH 隧道:

```bash
ssh -N -L 23333:127.0.0.1:23333 登录用户名@你的服务器地址
```

在本机浏览器访问 http://127.0.0.1:23333/ 。

若已选择可信局域网地址映射, 可从授权的管理电脑访问 http://你的服务器地址:23333/ 。

按原生初始化页面提示创建管理员。没有内置管理员密码, 密码须满足 MCSManager 原生规则。进入面板后确认 Local Docker Daemon 已连接。

## 4. 手动安装 Java

镜像不预装任何 Java, 也不会自动下载。MCSManager 面板本身无需 Java。只有运行 Java 游戏实例时才需要安装相应版本。

### 4.1. 下载 Java

访问 [Eclipse Adoptium](https://adoptium.net/temurin/releases/), 自行选择所需 Java 主版本、Linux、x64、JDK 或 JRE, 下载 tar.gz 压缩包及对应 SHA-256 校验值。也可以使用其他可信发行商提供的兼容 Linux x86-64 运行时。不要下载 Windows 或 ARM 版。

### 4.2. 安装到持久化目录

以 Java 17 为例。实际版本、文件名和校验值请按下载内容替换。先在 Debian 宿主机核对压缩包的 SHA-256:

```bash
sha256sum your-jdk.tar.gz
```

确认与发行商提供的校验值一致后, 创建安装目录并导入。以下命令在 Debian 宿主机执行, 容器名称为 MCSManager:

```bash
docker exec MCSManager mkdir -p /data/java/jdk-17
docker exec -i MCSManager tar --no-same-owner -xzf - \
  -C /data/java/jdk-17 --strip-components=1 < your-jdk.tar.gz
docker exec MCSManager /data/java/jdk-17/bin/java -version
```

如果使用 Docker 图形管理界面, 可打开容器终端, 使用 curl 下载发行商提供的实际 tar.gz 链接到 /tmp/your-jdk.tar.gz, 核对 SHA-256 后执行:

```bash
mkdir -p /data/java/jdk-17
tar --no-same-owner -xzf /tmp/your-jdk.tar.gz \
  -C /data/java/jdk-17 --strip-components=1
/data/java/jdk-17/bin/java -version
```

上述解压命令假设压缩包内有一个顶层目录。若压缩包没有顶层目录, 则去掉 --strip-components=1。安装使用容器默认的非 root 用户, 无需 apt 或特权模式。每个版本使用独立的空目录, 不覆盖已有运行时。

### 4.3. 多版本共存和默认 Java

按相同方法安装其他兼容版本, 例如 /data/java/jdk-21。为不同游戏实例指定各自的 Java 路径, 不需要全局固定 Java 版本。

在容器终端设置默认 Java (可选):

```bash
ln -sfn jdk-17 /data/java/default
java -version
```

切换默认 Java 时将 jdk-17 替换为目标版本目录。已运行的游戏实例不会自动切换, 应正常停止后再重新启动。对于需要指定版本的实例, 推荐直接使用绝对路径。

### 4.4. 创建游戏实例时选择 Java

在 MCSManager 的实例启动命令中填写实际运行时路径, 例如:

```bash
/data/java/jdk-17/bin/java -Xms512M -Xmx2G -jar server.jar nogui
```

需要 Java 21 的游戏可将路径改为 /data/java/jdk-21/bin/java。服务端文件名、Java 版本和内存参数按实际游戏要求调整。

所有 Java 运行时和默认版本链接均保存在 /data 卷, 容器重建时使用原卷即可保留。真实 Java 17、21 的手动安装、切换、实例启动、指令、重启及停止已经验收; 其他版本需按自身兼容性选择。

## 5. 创建 Minecraft / Spigot 实例

在面板中创建普通进程实例, 上传实际服务端文件, 选择相匹配的 Java 路径及启动命令。停止命令通常为 stop。按所用服务端许可及 EULA 操作。

Bridge 网络下, 需要让玩家连接游戏时, 在创建或重建容器时另行映射实际游戏端口 (例如 TCP 25565), 并在防火墙及游戏服务器中设置对应地址。不要映射 Daemon 管理端口 24444。重建时选择原来的 /data 持久化卷。

正式 Minecraft 1.21.1 生命周期已通过实际一体化镜像验收 (手动安装 Java 21, 浏览器启动、终端命令、重启、正常保存并停止)。其他 Minecraft 或 Spigot 版本不等于已经逐个实测。

## 6. 接入 Skyski Console (可选)

独立运行无需此步骤。接入现有 Console 仍需实际域名、OIDC 客户端、用户 subject 绑定、网关与分片传输密钥及 Nginx 代理配置。

先通过独立模式初始化管理员, 备份 /data 并正常停止游戏与容器。按 Console 私密部署文档注册实际管理域名、OIDC 客户端及代理, 预绑定本地账户与永久 subject。

Web 配置位于 /data/web/data/SystemConfig/config.json, 用户目录为 /data/web/data/User/, Daemon 配置为 /data/daemon/data/Config/global.json。保留已有节点密钥。Web 的 httpIp 改为 127.0.0.1, httpPort 保持 23333, dataPlane 保持 proxy。将实际 OIDC 参数、SSO-only、自动跳转及反向代理设置合并进原有 JSON, 不覆盖整个配置。至少保留一个正确绑定的管理员。

重建同一容器时选择 Linux Host 网络, 不映射端口, 继续挂载相同 /data 卷, 设置以下环境变量 (实际密钥须与 Console 配置匹配, 不公开):

```dotenv
MCSM_SKYSKI_NETWORK=host
SKYSKI_MCSM_GATEWAY_HOST=你的实际MCSManager管理域名
SKYSKI_MCSM_GATEWAY_KEY=你的实际网关密钥
SKYSKI_MCSM_CONSOLE_PORT=8090
SKYSKI_MCSM_SOCKET_ENABLED=1
SKYSKI_MCSM_FILES_ENABLED=1
SKYSKI_MCSM_CHUNKS_ENABLED=1
SKYSKI_MCSM_CHUNK_KEY=你的独立分片传输密钥
```

网关和分片密钥分别生成, 不与其他服务共用。上述功能开关必须与 Console/Nginx 代理设置匹配。确认 Nginx 配置校验通过再重载。通过 Console 完成二步验证后进入管理页面, 验证管理员、普通账户、终端与文件操作。管理端口不得公开。

完整的 Console 配置以 [Skyski-Console 私密仓库](https://github.com/SkyskiTown/Skyski-Console) 为准, 需要仓库访问权限。已通过一体化容器的真实 SSO、浏览器、终端、磁盘及权限验收。

## 7. 日常维护及备份

在 Docker 管理界面查看容器日志、状态, 或使用:

```bash
docker logs --tail 100 MCSManager
docker start MCSManager
```

停止前先在面板正常停止所有游戏, 确认保存完成。再执行 docker stop -t 30 MCSManager。

冷备份示例 (命名卷 mcsm-data, 已停止所有实例及容器):

```bash
install -d -m 0700 /var/backups/skyski-mcsm
docker run --rm --user 0:0 \
  --entrypoint tar \
  -v mcsm-data:/data:ro \
  -v /var/backups/skyski-mcsm:/backup \
  skyskitown/mcsmanager:v10.22.2-skyski \
  -czf /backup/mcsm-data.tar.gz -C /data .
chmod 600 /var/backups/skyski-mcsm/mcsm-data.tar.gz
sha256sum /var/backups/skyski-mcsm/mcsm-data.tar.gz
```

备份中含私密账户及配置, 请妥善保存, 不覆盖唯一备份。恢复应先在新卷中解包、验证并保留现有卷作为回退。升级使用本 Fork 配套发行镜像, 不使用上游在线更新覆盖适配代码。

## 项目信息

- [正式 Release](https://github.com/SkyskiTown/MCSManager/releases)
- [上游项目](https://github.com/MCSManager/MCSManager)
- [许可](LICENSE)

一体化镜像经 Linux CI 实际验收; Debian 实机及特定 Docker 图形管理界面的操作尚未逐一实测。本 Fork 不代表 MCSManager 官方发布。

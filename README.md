# MCSManager - Skyski 适配版

基于官方 MCSManager Web 10.22.2 / Daemon 4.19.4, 适配 Skyski Console 统一鉴权。

版本: **v10.22.2-skyski**  
运行环境: Debian/Linux x86-64, Docker。  
推荐部署: 一体化镜像, 无需 Compose、Node.js 安装或手动初始化 JSON, 不预装 Java。

## 1. 下载并导入镜像

打开 [v10.22.2-skyski Release](https://github.com/SkyskiTown/MCSManager/releases/tag/v10.22.2-skyski), 下载一体化发行附件:

- mcsmanager-v10.22.2-skyski-all-in-one-linux-amd64-docker.tar.gz
- ALL-IN-ONE-SHA256SUMS.txt
- ALL-IN-ONE-SOURCE.txt
- ALL-IN-ONE-IMAGE-ID.txt

请以 Release 实际附件为准。如果尚未出现带 all-in-one 的文件, 说明新增附件尚未发布。原双容器附件仍保留, 不要误选。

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

本镜像不预装 Java, 也不会自动下载 Java。面板和节点无需 Java 即可运行。需要运行 Java 游戏时, 用户自行选择适用的 Linux x86-64 JDK/JRE, 核对官方压缩包校验值。

在 Docker 管理界面打开容器终端, 将压缩包上传至 /data/java/。也可以从 Debian 宿主机执行:

```bash
docker cp your-jdk.tar.gz MCSManager:/tmp/your-jdk.tar.gz
docker exec -it MCSManager sh
```

容器内执行 (以下以 Java 17 为例, 按实际压缩包名称、版本及目录结构调整):

```bash
mkdir -p /data/java/jdk-17
tar --no-same-owner -xzf /tmp/your-jdk.tar.gz \
  -C /data/java/jdk-17 --strip-components=1
/data/java/jdk-17/bin/java -version
```

上述解压命令假设压缩包有一个顶层目录。没有顶层目录时去掉 --strip-components=1。

不同版本可分别安装至 /data/java/jdk-17、/data/java/jdk-21 等。创建实例时直接填写所需 Java 路径, 例如:

```bash
/data/java/jdk-17/bin/java -Xms512M -Xmx2G -jar server.jar nogui
```

如果希望使用普通 java 命令, 可手动设定默认版本:

```bash
ln -sfn jdk-17 /data/java/default
java -version
```

所有安装在 /data/java 内的运行时会随持久化卷保留。真实 Java 17、21 的安装、切换、实例启动、指令、重启和停止已验收; 其他版本须按自身兼容性选择。

## 5. 创建 Minecraft / Spigot 实例

在面板中创建普通进程实例, 上传实际服务端文件, 选择相匹配的 Java 路径及启动命令。停止命令通常为 stop。按所用服务端许可及 EULA 操作。

Bridge 网络下, 需要让玩家连接游戏时, 在创建或重建容器时另行映射实际游戏端口 (例如 TCP 25565), 并在防火墙及游戏服务器中设置对应地址。不要映射 Daemon 管理端口 24444。重建时选择原来的 /data 持久化卷。

正式 Minecraft 1.21.1 生命周期已通过实际一体化镜像验收 (手动安装 Java 21, 浏览器启动、终端命令、重启、正常保存并停止)。其他 Minecraft 或 Spigot 版本不等于已经逐个实测。

## 6. 接入 Skyski Console (可选)

独立运行无需此步骤。接入现有 Console 仍需实际域名、OIDC 客户端、用户 subject 绑定、网关与分片传输密钥及 Nginx 代理配置。

先通过独立模式初始化管理员, 备份 /data。停止游戏与容器, 按 [原 Console 配置教程](README.compose.md#6-接入-skyski-console) 配置 SSO、账户绑定和代理; Web 配置改为 /data/web/data/SystemConfig/config.json, 用户目录改为 /data/web/data/User/, Daemon 配置为 /data/daemon/data/Config/global.json。保留现有节点密钥, 不另建节点。

一体化容器的 Console 模式使用 Linux Host 网络, 不映射端口, Web 的 httpIp 设为 127.0.0.1, httpPort 固定 23333。创建容器时设置 MCSM_SKYSKI_NETWORK=host, 并按原教程填写实际 SKYSKI_MCSM_* 网关变量。继续挂载相同的 /data 卷。旧教程的双容器 Compose 启停命令、路径及预装 Java 说明不适用于此模式。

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

备份中含私密账户及配置, 请妥善保存, 不覆盖唯一备份。恢复应先在新卷中解包、验证并保留现有卷作为回退。升级使用本 Fork 配套发行镜像, 不使用上游在线更新覆盖适配代码。已有双容器部署不要直接套用新卷, 需要单独规划数据迁移。

## 项目信息

- [正式 Release](https://github.com/SkyskiTown/MCSManager/releases)
- [原双容器部署教程](README.compose.md) (旧双容器 Daemon 内置 Java 21, 与推荐的一体化镜像不同)
- [上游 README](README.upstream.md)
- [上游项目](https://github.com/MCSManager/MCSManager)
- [许可](LICENSE)

一体化镜像经 Linux CI 实际验收; Debian 实机及特定 Docker 图形管理界面的操作尚未逐一实测。本 Fork 不代表 MCSManager 官方发布。

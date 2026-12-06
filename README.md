# MCSManager - Skyski 适配版

**v10.22.2-skyski | Debian x86-64 | Docker 一体化镜像**

专为 Skyski Console 统一鉴权设计。安装完成后, 通过 Console 登录并点击 MCSManager 即可进入管理面板。不预装 Java, 用户自行选择安装所需版本。

## 1. 安装前准备

以下条件已经满足时, 不需要重复安装:

- 同一台 Debian x86-64 服务器上已有 Docker、Docker Compose、Python 3、OpenSSL、Nginx 和正常工作的 Skyski Console。
- Console 使用其标准 Compose 部署, Nginx 配置由 Console 自带生成器生成, 内部端口为 8090。
- Console 管理员可以通过 HTTPS 登录并完成二步验证。
- 已为 MCSManager 管理域名设置 DNS, 现有可信 HTTPS 证书覆盖该域名。
- 已备份 Console 数据及配置, 当前服务器没有旧 MCSManager 容器、数据卷或相同域名配置。

尚未安装 Docker? 参阅 [Docker 官方 Debian 教程](https://docs.docker.com/engine/install/debian/)。

尚未安装 Console? 先按照 [Skyski-Console 仓库](https://github.com/SkyskiTown/Skyski-Console) 的部署说明安装。Console 是必需组件, 不是可选功能。脚本不会重新安装 Console, 不会自动申请证书或修改 DNS。

## 2. 一键部署

### 2.1. 下载脚本

在 [正式 Release 下载页](https://github.com/SkyskiTown/MCSManager/releases/tag/v10.22.2-skyski) 下载 deploy-skyski.py 和 DEPLOY-SHA256SUMS.txt, 放到 Debian 服务器的同一文件夹中。

如果尚未看到这两个附件或带 all-in-one 的镜像, 说明正式附件上传仍未完成, 不要使用旧镜像替代。

在文件所在的服务器目录打开终端, 输入:

```bash
sha256sum -c DEPLOY-SHA256SUMS.txt
```

显示 deploy-skyski.py: OK 后继续。若提示 FAILED, 重新下载。

### 2.2. 执行安装

在同一个 Debian 服务器终端输入:

```bash
sudo python3 deploy-skyski.py
```

按屏幕提示填写:

| 提示 | 填写方法 |
| --- | --- |
| 已有 Console 项目目录 | Console 实际安装目录, 默认 /opt/Skyski-Console |
| MCSManager 管理域名 | 你的实际域名, 例如 mcsm.skyski.top, 不带 https:// |
| 确认全新部署、DNS 及备份 | 确认无误后输入 YES |
| Console 管理员用户名 | 你原来的 Console 管理员账户 |
| Console 管理员密码 | 原账户密码 (输入时不会显示字符) |
| 身份验证器动态验证码 | 当前 6 位验证码 |

脚本自动下载、校验并导入一体化镜像, 创建容器与数据卷, 初始化管理员, 配置独立密钥、单点登录、Host 网络、Nginx 代理及 Console 服务目录, 并实际验证登录。无需自行编写 JSON 或逐项填写 Docker 环境变量。

### 2.3. 安装完成

看到部署完成提示后, 打开你原来的 Console HTTPS 网址, 完成登录, 点击 MCSManager 卡片。确认能进入面板并看到本地节点。不要直接开放 23333 或 24444 管理端口。

若服务器不能从 GitHub 下载镜像, 先自行下载 Release 中以下四个附件, 放到同一个文件夹:

- mcsmanager-v10.22.2-skyski-all-in-one-linux-amd64-docker.tar.gz
- ALL-IN-ONE-SHA256SUMS.txt
- ALL-IN-ONE-SOURCE.txt
- ALL-IN-ONE-IMAGE-ID.txt

核对可信来源和校验值后, 例如附件在 /opt/mcsm-downloads, 在服务器执行:

```bash
sudo python3 deploy-skyski.py --bundle /opt/mcsm-downloads
```

把 /opt/mcsm-downloads 换成实际存放目录。脚本会再次检查文件完整性和镜像标识。

如果脚本报告已有 MCSManager、非标准 Nginx 或配置不一致, 不要强制覆盖或删除旧数据。查看 [安装器使用说明](dockerfile/SKYSKI-INSTALLER.md) 和 [完整手动部署与故障排查](dockerfile/SKYSKI-MANUAL.md)。脚本支持首次安装, 不支持旧数据迁移或任意自定义代理。发生错误会尝试恢复原配置并保留备份和新建数据卷, 但仍须检查恢复结果。普通用户的实例权限及账户绑定按手动教程管理。

## 3. 手动安装 Java (需要运行 Java 游戏时)

完成第 2 节一键部署后, 就可以按需要安装 Java。MCSManager 不预装任何 Java 版本。Java 是运行 Minecraft / Spigot 等 Java 服务端所需的程序, 而不是管理面板的依赖。

不同游戏版本需要的 Java 版本可能不同, 例如此次实测的 Minecraft 1.21.1 使用 Java 21。下面以安装 Java 17 为例, 你可以按需要安装其他兼容版本。不要把示例版本当成所有游戏的要求。

### 3.1. 下载 Java

1. 打开 [Eclipse Adoptium 下载页面](https://adoptium.net/temurin/releases/)。
2. 选择 Java 版本, 例如 17 或 21。
3. 操作系统选择 Linux, 架构选择 x64。
4. 类型可选择 JDK (本教程采用 JDK)。
5. 下载 .tar.gz 格式的压缩包, 并记录同一文件的官方 SHA-256 校验值。

Windows 版 .msi、.exe 或 ARM/aarch64 版不能用于这个 Linux x86-64 容器。

### 3.2. 进入容器并安装

方法 A: 使用 Docker 图形管理界面。

在 Adoptium 下载页复制所选 .tar.gz 文件的实际下载链接。在 Docker 管理界面打开 MCSManager 容器, 点击终端/控制台/Exec, 选择 sh。

下列命令在容器终端内执行。先把 "你的Java压缩包实际下载链接" 替换成刚才复制的完整 HTTPS 链接, 保留双引号。

```bash
curl -fL "你的Java压缩包实际下载链接" -o /tmp/your-jdk.tar.gz
sha256sum /tmp/your-jdk.tar.gz
```

输出的校验值与下载页提供的 SHA-256 相同后, 再执行:

```bash
mkdir -p /data/java/jdk-17
tar --no-same-owner -xzf /tmp/your-jdk.tar.gz -C /data/java/jdk-17 --strip-components=1
/data/java/jdk-17/bin/java -version
```

看到 Java 17 的版本信息即表示安装成功。若安装 Java 21, 将三行命令里的 jdk-17 全部替换成 jdk-21。

上述解压方式适用于有一个顶层目录的 Adoptium 压缩包。如果使用其他发行商的压缩包, 先检查目录结构; 没有顶层目录时删除 --strip-components=1。不要把新版本解压到已有 Java 的目录里。

方法 B: 文件已下载到 Debian 服务器, 或容器不能联网。

将 Java 压缩包复制到 Debian 服务器, 在文件所在文件夹打开终端。为了方便, 可以先将下载的压缩包重命名为 your-jdk.tar.gz。

以下命令在 Debian 服务器终端执行, 不是容器终端:

```bash
sha256sum your-jdk.tar.gz
```

与官方校验值核对一致后执行:

```bash
docker exec MCSManager mkdir -p /data/java/jdk-17
docker exec -i MCSManager tar --no-same-owner -xzf - -C /data/java/jdk-17 --strip-components=1 < your-jdk.tar.gz
docker exec MCSManager /data/java/jdk-17/bin/java -version
```

两种方法任选一种。看到版本号即可, 无需重启 MCSManager。

### 3.3. 安装多个 Java 版本 (可选)

安装 Java 17 和 Java 21 后, 它们分别位于:

```text
/data/java/jdk-17/bin/java
/data/java/jdk-21/bin/java
```

它们互不冲突。可以继续安装其他兼容版本, 只需使用不同的安装目录。

如果希望直接输入 java 而不必填写完整路径, 在容器终端执行:

```bash
ln -sfn jdk-17 /data/java/default
java -version
```

这会将 Java 17 设为默认版本。希望改为 Java 21 时, 将第一行的 jdk-17 换成 jdk-21 后重新执行。已经运行的游戏不会立即改变 Java 版本, 需正常停止后再启动。

推荐给每个游戏实例填写具体的 Java 路径, 这样切换默认版本也不会影响其他实例。

Java 安装目录 /data/java 属于持久化存储卷。保留原来的 /data 卷, 重建容器后已安装的 Java 也会保留。不要在容器内用 apt 安装 Java 后期望其能自动随卷保存。

## 4. 创建 Minecraft / Spigot 实例 (按需)

先根据所用服务端的版本选择并安装合适的 Java。

1. 登录 Skyski Console, 点击 MCSManager 卡片进入面板, 进入实例管理, 创建普通进程实例。
2. 选择自动生成的本地节点, 设置实例名称, 例如 Minecraft。
3. 在实例的文件管理中上传你的服务端文件, 例如 server.jar。
4. 在实例设置的启动命令中填写:

```bash
/data/java/jdk-21/bin/java -Xms512M -Xmx2G -jar server.jar nogui
```

这条命令以 Java 21 为例。若游戏要求其他 Java 版本, 将 Java 路径改成已安装的实际路径; server.jar 改成你的实际服务端文件名。2G 是示例最大堆内存, 请根据服务器可用内存调整。停止命令填写 stop。

按照游戏服务端的许可和 EULA 要求完成首次初始化。点击启动, 在终端中查看服务端是否正常完成启动。

正式部署完成后使用 Host 网络, 不需要也不应在 Docker 界面添加端口映射。游戏服务使用宿主机的实际监听端口, 例如 TCP 25565。游戏的 server-ip 通常留空, 端口不得与宿主机其他服务冲突。按需要在防火墙、路由器及云安全组允许玩家访问游戏端口, 仅开放游戏需要的端口。不要开放 23333、24444 或 Console 的内部端口。

玩家连接地址使用服务器 IP 和实际游戏端口, 而不是管理页面的 23333 端口。只开放实际需要的游戏端口, 不对外开放管理端口。公网访问另需考虑防火墙、路由及安全设置。

## 5. 日常使用与备份

在 Docker 管理界面, 点击 MCSManager 容器可以查看运行状态和日志。启动和停止容器与启动和停止游戏实例不同。

关闭容器前, 先在 MCSManager 网页内正常停止所有游戏, 确认游戏保存完成, 再点击 Docker 的停止按钮。若使用 Debian 终端:

```bash
docker stop -t 30 MCSManager
```

重新启动已创建的容器:

```bash
docker start MCSManager
```

不要随意点击删除存储卷、清除数据或重置配置。重新安装容器时, 继续使用原 mcsm-data 卷。不同版本升级前先备份, 不使用官方在线更新替换本适配版。

### 5.1. 备份 (建议)

如果管理界面提供存储卷备份功能, 在正常停止所有实例和容器后, 备份 mcsm-data 卷或挂载至 /data 的实际服务器文件夹。不要仅备份镜像; 镜像本身不含你的账号和游戏数据。

使用命名卷 mcsm-data 时, 也可在 Debian 服务器的管理员终端执行:

```bash
sudo install -d -m 0700 /var/backups/skyski-mcsm
BACKUP="mcsm-data-$(date +%Y%m%d-%H%M%S).tar.gz"
sudo docker run --rm --user 0:0 --entrypoint tar \
  -v mcsm-data:/data:ro \
  -v /var/backups/skyski-mcsm:/backup \
  skyskitown/mcsmanager:v10.22.2-skyski \
  -czf "/backup/$BACKUP" -C /data .
sudo chmod 600 "/var/backups/skyski-mcsm/$BACKUP"
sudo sha256sum "/var/backups/skyski-mcsm/$BACKUP"
```

备份文件位于 /var/backups/skyski-mcsm, 文件名包含时间, 不会覆盖正常情况下的上一次备份。将备份另存至安全磁盘, 不要公开备份内容。以上备份命令只适用于名为 mcsm-data 的命名卷; 如果使用文件夹挂载, 应备份实际文件夹。

备份完成后再启动容器。恢复时应先在新卷中解包检查, 保留原卷以便回退, 不在容器运行中覆盖数据。正式部署还必须定期备份 Console 自身数据、.env、OIDC 签名密钥及 Nginx 配置, 并妥善保存 MCSManager 容器环境变量中的网关和分片密钥。


## 6. 故障排查与验收说明

- [安装器使用说明](dockerfile/SKYSKI-INSTALLER.md)
- [一体化镜像完整手动部署、账户绑定与故障排查](dockerfile/SKYSKI-MANUAL.md)
- [正式 Release](https://github.com/SkyskiTown/MCSManager/releases)
- [上游 MCSManager](https://github.com/MCSManager/MCSManager)
- [许可证](LICENSE)

一键部署脚本经实际 Linux CI 验收, 使用同一个已经通过原生回归、Console 联合验收、Java 17/21 生命周期和 Minecraft 1.21.1 实例测试的一体化镜像。真实安装、Console SSO、保留现有服务/OIDC 客户端及拒绝重复安装均通过。CI 为 Ubuntu 24.04 Linux 环境, 不代表每种 Debian 生产配置或故障回退场景均已实测。本 Fork 不代表上游官方发行。

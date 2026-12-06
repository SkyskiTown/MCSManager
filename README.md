# MCSManager - Skyski 适配版

## Debian Docker 一体化安装教程 (新手版)

当前版本: v10.22.2-skyski (Web 10.22.2 / Daemon 4.19.4)  
适用环境: Debian/Linux x86-64, 已安装 Docker。  
安装方式: 导入一体化镜像, 创建容器, 打开浏览器。无需 Compose, 无需在 Debian 安装 Node.js 或 Java, 无需手动建立节点。镜像不预装 Java, 需要运行 Java 游戏时再自行安装。

### 先看这里

如果服务器已经装好 Docker, 而且有 Docker 图形管理界面, 只需要完成第 1 至第 4 步即可打开 MCSManager。第 5 步安装 Java 是为了运行游戏, 不影响面板正常使用。SSH 远程访问和 Skyski Console 联动均为可选功能。

本文以服务器局域网 IP 地址 192.168.1.100 为例。请把它换成你自己的服务器地址, 不要照抄示例 IP。不同 Docker 管理界面的按钮名称可能不同, 但填写的内容相同。

## 第 1 步: 确认服务器已经安装 Docker

服务器是实际运行 Debian 和 MCSManager 的电脑; 你日常使用的 Windows 电脑或手机只是用浏览器打开管理页面。

如果服务器已经有 Docker 管理界面, 能看到镜像、容器和存储卷等栏目, 跳到第 2 步。

如果使用的是纯 Debian, 可以打开 Debian 终端, 输入:

```bash
docker --version
```

若显示 Docker 的版本号, 说明已经安装。若提示 command not found, 请先按照 [Docker 官方 Debian 安装教程](https://docs.docker.com/engine/install/debian/) 安装 Docker Engine。纯 Debian 不会自动附带 Docker 图形界面; 没有图形界面时, 使用本教程每一步附带的终端命令即可。

在 Debian 终端运行 hostname -I 可查看服务器 IP 地址。通常使用与你电脑在同一局域网的 IP, 而不是 Docker 自己创建的网段。也可以在路由器的设备列表里查看。

本文的 Debian 终端命令需要有 Docker 操作权限。如果出现 permission denied, 使用有权限的管理员账户, 或在 Docker 命令前加 sudo。不要为了访问 Docker 而随意给其他人管理员权限。

## 第 2 步: 下载镜像并导入

### 2.1. 下载文件

打开 [正式版下载页面](https://github.com/SkyskiTown/MCSManager/releases/tag/v10.22.2-skyski), 在 Assets (附件) 中下载:

| 文件名 | 用途 |
| --- | --- |
| mcsmanager-v10.22.2-skyski-all-in-one-linux-amd64-docker.tar.gz | 要导入的 Docker 镜像 |
| ALL-IN-ONE-SHA256SUMS.txt | 检查下载文件是否完整 |
| ALL-IN-ONE-IMAGE-ID.txt | 检查导入的镜像 |
| ALL-IN-ONE-SOURCE.txt | 记录镜像的实际构建提交 |

如果 Release 尚未出现带 all-in-one 的镜像, 说明正式附件上传尚未完成, 请不要使用其他名称的镜像。Source code (zip) 和 Source code (tar.gz) 是 GitHub 自动生成的源码, 不是可以导入 Docker 的镜像。

### 2.2. 检查下载是否完整

将上述四个文件放到同一个文件夹里。校验不是安装程序, 只是检查文件有无损坏。

如果使用 Debian, 在该文件夹内打开终端, 执行:

```bash
sha256sum -c ALL-IN-ONE-SHA256SUMS.txt
```

看到每个文件显示 OK 即可继续。如果出现 FAILED, 重新下载有问题的文件, 不要使用损坏文件。

如果文件下载到了 Windows, 可以打开文件所在文件夹, 在地址栏输入 powershell 并按回车, 执行:

```powershell
Get-FileHash -Algorithm SHA256 .\mcsmanager-v10.22.2-skyski-all-in-one-linux-amd64-docker.tar.gz
```

将显示的 Hash 与 ALL-IN-ONE-SHA256SUMS.txt 中镜像文件对应的那一串字符比较, 忽略英文字母大小写。两者一致即可导入。

### 2.3. 导入镜像

在服务器的 Docker 管理界面中:

1. 打开镜像 (Images) 页面。
2. 找到导入镜像、从文件导入或加载镜像的按钮。
3. 选择刚下载的 mcsmanager-v10.22.2-skyski-all-in-one-linux-amd64-docker.tar.gz。
4. 确认并等待导入完成。
5. 在镜像列表找到 skyskitown/mcsmanager, 标签为 v10.22.2-skyski。

如果管理界面只接受 .tar 文件, 只需解开 .gz 外层, 得到 .tar 文件后导入。不要将 .tar 内的文件继续拆散, 也不需要重新压缩或构建镜像。

没有图形管理界面时, 将下载文件复制到 Debian 服务器, 在文件所在目录打开终端, 输入:

```bash
docker load -i mcsmanager-v10.22.2-skyski-all-in-one-linux-amd64-docker.tar.gz
docker image inspect --format '{{.Id}}' skyskitown/mcsmanager:v10.22.2-skyski | diff - ALL-IN-ONE-IMAGE-ID.txt
```

第一条命令成功时会显示 Loaded image。第二条命令没有输出且成功结束, 表示镜像 ID 一致。

这是离线镜像, 不需要通过 Docker Hub 搜索、拉取或重新构建。

## 第 3 步: 创建容器

### 3.1. 在 Docker 图形界面填写设置

找到刚才导入的镜像, 点击创建容器或运行, 按下表填写。不需要填写的项目保持默认。

| 界面中的项目 | 填写内容 |
| --- | --- |
| 镜像 | skyskitown/mcsmanager:v10.22.2-skyski |
| 容器名称 | MCSManager |
| 网络模式 | Bridge (桥接) |
| 宿主机端口 / 外部端口 | 23333 |
| 容器端口 / 内部端口 | 23333 |
| 协议 | TCP |
| 端口绑定地址 (如果有) | 你的服务器局域网 IP, 例如 192.168.1.100 |
| 存储卷 / Volume | 新建命名卷 mcsm-data |
| 容器内挂载路径 | /data |
| 读写权限 | 读写 |
| 自动重启 | 开启, 或选择 unless-stopped |
| 停止超时 (如果有) | 30 秒 |
| 启动命令 / Entrypoint | 保持默认, 不填写 |
| 环境变量 | 默认即可, 不填写 |
| 特权模式 | 关闭 |
| Docker Socket | 不挂载 |

端口映射的意思是: 当浏览器访问服务器的 23333 端口时, Docker 会将请求转交给容器内的 23333 端口。只需要映射这个管理端口, 不需要映射内部节点端口 24444。

存储卷的意思是: 将账户、配置、游戏文件和以后安装的 Java 保存在容器之外。这样即使更换或重新创建容器, 只要继续使用同一个卷, 数据仍然保留。

优先使用命名卷 mcsm-data。若界面只允许选取服务器文件夹, 请创建一个专用空文件夹, 挂载至 /data, 确保 UID/GID 1000 有读写权限。例如在 Debian 终端由管理员执行:

```bash
sudo install -d -m 0700 -o 1000 -g 1000 /opt/mcsm-data
```

随后在界面将 /opt/mcsm-data (服务器路径) 对应到 /data (容器路径)。不要用 chmod 777, 也不要把其他服务的数据目录挂载进去。

**网络安全:** 本例适用于没有将管理端口对公网开放的可信家庭局域网。如果界面没有端口绑定地址选项, 默认映射可能监听所有网卡。请确保服务器的 Docker 防火墙规则、路由器和云安全组均未将 23333 开放到互联网。仅允许可信管理电脑访问。不要单靠 UFW 的普通入站规则判断 Docker 端口已被阻止。如果是公网服务器或不可信网络, 使用后面的可选 SSH 访问方式。

检查设置无误后, 点击创建并启动。无需手动配置 Web、Daemon 或节点密钥。

### 3.2. 没有图形界面时的等价命令 (可选)

以下两种创建方式任选一种, 不要在图形界面创建后又执行此命令。

在 Debian 服务器终端输入以下命令。先将 192.168.1.100 改成你自己的服务器局域网 IP。

```bash
docker run -d --name MCSManager \
  -p 192.168.1.100:23333:23333 \
  -v mcsm-data:/data \
  --restart unless-stopped --stop-timeout 30 \
  skyskitown/mcsmanager:v10.22.2-skyski
```

成功时会显示一串容器 ID。执行 docker ps, 应能看到 MCSManager 处于运行状态。

如果需要使用 SSH 隧道, 则在创建容器时将上述命令的 192.168.1.100 改成 127.0.0.1, 不要同时映射两种地址。

## 第 4 步: 打开 MCSManager 并创建管理员

容器启动后, 在 Docker 管理界面确认状态为运行中。首次启动会自动生成配置、节点密钥并建立 Web 与 Daemon 的连接。

在自己的电脑或手机上打开浏览器, 在地址栏输入:

```text
http://192.168.1.100:23333/
```

把 192.168.1.100 换成服务器实际 IP。注意是 http, 不是 https。仅在可信局域网内进行首次初始化。

第一次打开会进入管理员初始化页面:

1. 设置自己的管理员用户名。
2. 设置密码, 满足页面提示的原生密码规则 (9 至 36 位)。
3. 完成初始化并登录。
4. 在节点管理中确认 Local Docker Daemon 节点已连接。

没有默认管理员账号或密码, 也不需要自己添加节点。不要将管理员密码告诉他人。

到这里, MCSManager 已经部署完成。如果只是安装和打开管理面板, 不需要继续安装 Java, 也不需要执行 SSH 或 Console 配置。

如果打不开网页, 先看第 8 步故障排查。

## 第 5 步: 手动安装 Java (需要运行 Java 游戏时)

MCSManager 不预装任何 Java 版本。Java 是运行 Minecraft / Spigot 等 Java 服务端所需的程序, 而不是管理面板的依赖。

不同游戏版本需要的 Java 版本可能不同, 例如此次实测的 Minecraft 1.21.1 使用 Java 21。下面以安装 Java 17 为例, 你可以按需要安装其他兼容版本。不要把示例版本当成所有游戏的要求。

### 5.1. 下载 Java

1. 打开 [Eclipse Adoptium 下载页面](https://adoptium.net/temurin/releases/)。
2. 选择 Java 版本, 例如 17 或 21。
3. 操作系统选择 Linux, 架构选择 x64。
4. 类型可选择 JDK (本教程采用 JDK)。
5. 下载 .tar.gz 格式的压缩包, 并记录同一文件的官方 SHA-256 校验值。

Windows 版 .msi、.exe 或 ARM/aarch64 版不能用于这个 Linux x86-64 容器。

### 5.2. 进入容器并安装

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

### 5.3. 安装多个 Java 版本 (可选)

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

## 第 6 步: 创建 Minecraft / Spigot 实例 (可选)

先根据所用服务端的版本选择并安装合适的 Java。

1. 登录 MCSManager, 进入实例管理, 创建普通进程实例。
2. 选择自动生成的本地节点, 设置实例名称, 例如 Minecraft。
3. 在实例的文件管理中上传你的服务端文件, 例如 server.jar。
4. 在实例设置的启动命令中填写:

```bash
/data/java/jdk-21/bin/java -Xms512M -Xmx2G -jar server.jar nogui
```

这条命令以 Java 21 为例。若游戏要求其他 Java 版本, 将 Java 路径改成已安装的实际路径; server.jar 改成你的实际服务端文件名。2G 是示例最大堆内存, 请根据服务器可用内存调整。停止命令填写 stop。

按照游戏服务端的许可和 EULA 要求完成首次初始化。点击启动, 在终端中查看服务端是否正常完成启动。

如果希望其他玩家连接游戏, 在 Docker 管理界面为容器额外映射游戏使用的端口, 例如 TCP 25565 -> 25565, 游戏的 server-ip 通常留空以监听容器网卡。如果管理界面要求重建容器才能增加端口, 请先正常停止游戏, 保留并重新挂载原来的 /data 卷。不要删除存储卷。

玩家连接地址使用服务器 IP 和实际游戏端口, 而不是管理页面的 23333 端口。只开放实际需要的游戏端口, 不对外开放管理端口。公网访问另需考虑防火墙、路由及安全设置。

## 第 7 步: 日常使用与备份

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

### 7.1. 备份 (建议)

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

备份完成后再启动容器。恢复时应先在新卷中解包检查, 保留原卷以便回退, 不在容器运行中覆盖数据。接入 Console 后还需备份其自身数据及配置。

## 第 8 步: 常见问题

| 遇到的问题 | 怎么处理 |
| --- | --- |
| 镜像列表里没有 MCSManager | 确认导入的是 all-in-one 镜像文件, 不是源码压缩包 |
| 容器启动后立即停止 | 打开容器日志, 检查 /data 是否有读写权限; 不修改默认启动命令 |
| 网页打不开 | 确认容器运行中、IP 正确、TCP 23333 已映射、电脑能连接该服务器; 本机绑定时使用后面的 SSH 隧道 |
| 管理员初始化失败 | 按页面密码规则设置密码, 重新查看错误提示 |
| 节点未连接 | 查看容器日志, 不对外映射 24444, 不随意重置节点密钥 |
| java: not found | 本镜像没有预装 Java; 按第 5 步安装, 使用绝对路径或设置默认版本 |
| 游戏启动失败 | 核对 Java 版本、启动命令、实际 jar 文件名和内存 |
| 玩家连不上游戏 | 检查游戏是否启动、游戏端口是否映射及防火墙设置 |
| 重建容器后要求重新初始化 | 可能选错了存储卷; 停止容器, 找回原卷, 不要删除旧数据 |

## 可选 A: SSH 远程安全访问 (局域网正常使用可跳过)

SSH 隧道用于安全访问仅绑定在服务器本机的管理页面。如果在不可信网络或公网服务器上部署, 创建容器时将管理端口绑定到 127.0.0.1, 而不是直接对外开放。

前提: Debian 服务器已经启用 SSH 服务, 你的电脑能够连接该 SSH 服务, 并且你有服务器登录账户。SSH 登录用户名不是 MCSManager 管理员用户名。

例如服务器地址为 192.168.1.100, Debian 登录用户名为 kevin。在你自己的 Windows 电脑上打开 PowerShell 或终端, 输入:

```bash
ssh -N -L 23333:127.0.0.1:23333 kevin@192.168.1.100
```

把 kevin 换成自己的 Debian 登录用户名, 把 192.168.1.100 换成实际服务器地址。首次连接应核对服务器 SSH 主机指纹, 再确认连接, 按要求输入登录密码或使用 SSH 密钥。若 SSH 使用其他端口, 按实际情况增加 -p 参数。

这条命令的意思是: 让你的电脑把本机 23333 端口的浏览器请求, 通过加密 SSH 连接转交给服务器本机的 23333 端口。-N 表示不打开远程命令窗口, -L 表示本地端口转发。

建立连接后, 终端可能没有任何输出, 这是正常的。保持终端窗口打开, 在自己电脑的浏览器访问 http://127.0.0.1:23333/ 。关闭终端或按 Ctrl+C 即结束隧道。

如果自己电脑的 23333 端口被占用, 可以把 -L 后面第一个 23333 改为 23334, 然后浏览器访问 http://127.0.0.1:23334/ 。后面的服务器端口保持 23333。

仅需要家庭局域网直接访问时, 不必执行本节。

## 可选 B: 接入 Skyski Console (已有 Console 的用户)

独立使用 MCSManager 的用户跳过本节。Console 接入需要已有的统一鉴权服务、真实管理域名、OIDC 客户端、账户绑定和 Nginx 代理配置, 不能在首次启动时自动推断。

1. 按前文完成管理员初始化, 备份 /data, 正常停止游戏和容器。
2. 按 [Skyski-Console 私密仓库](https://github.com/SkyskiTown/Skyski-Console) 的部署文档注册实际管理域名、OIDC 客户端、服务授权与代理。需要仓库访问权限。
3. 按 Console 文档将本地账户与永久 subject 预绑定, 确保至少有一个正确绑定的管理员。用户配置位于 /data/web/data/User/。
4. 修改 /data/web/data/SystemConfig/config.json, 保留原有字段, 将 httpIp 设为 127.0.0.1, httpPort 保持 23333, dataPlane 保持 proxy, 合并实际 OIDC、SSO-only、自动跳转和反向代理设置。保留 /data/daemon/data/Config/global.json 的原节点密钥。
5. 重建同一容器, 网络改为 Host, 不配置端口映射, 挂载原 /data 卷。填写与 Console 代理匹配的环境变量:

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

以上示例值要按实际部署替换, 网关和分片密钥分别生成, 不公开。Console 与 Nginx 必须启用对应功能。确认 Nginx 配置校验通过再重载, 使用实际 HTTPS Console 完成二步验证, 检查管理员、普通账户、终端和文件操作。管理端口不得直接对外开放。

## 项目信息

- [正式 Release](https://github.com/SkyskiTown/MCSManager/releases)
- [官方上游项目](https://github.com/MCSManager/MCSManager)
- [许可证](LICENSE)

一体化镜像已通过 Linux CI 的实际启动、账户与节点初始化、手动 Java 17/21 安装及生命周期、Console 联合和 Minecraft 1.21.1 验收。Debian 实机、特定 Docker 图形界面以及本教程的每条操作命令未逐项实机验证。其他 Java 或游戏版本请按实际兼容性选择。本项目为 Skyski 适配版, 并非 MCSManager 官方发布。

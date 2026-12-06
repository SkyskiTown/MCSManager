# 单镜像部署（验收通过）

镜像: skyskitown/mcsmanager:v10.22.2-skyski (Linux amd64)。

在 Docker 图形管理界面导入镜像, 创建容器时选择默认 bridge 网络, 保留默认启动命令, 映射 Web TCP 23333 (建议只绑定本机或可信管理网络), 将持久化存储挂载至 /data, 启动即可。首次访问由使用者在原生初始化页面设置管理员, 不内置密码。Daemon 自动初始化随机密钥及内部节点, 不需要映射 24444。不预装 Java, 也不会自动下载。Web 和 Daemon 运行无需 Java。容器以 UID/GID 1000 运行, 默认 Docker volume 自动初始化; 使用宿主机目录时必须预先允许 1000 写入, 不使用 chmod 777。删除匿名卷会丢失数据, 建议明确选择持久化卷。

CLI 等价: docker run -d --name mcsm -p 127.0.0.1:23333:23333 -v mcsm-data:/data --restart unless-stopped skyskitown/mcsmanager:v10.22.2-skyski

本项目正式部署必须接入 Skyski Console, 前述 Bridge 模式仅用于首次初始化。Console 联动模式必须明确选择 Linux host 网络、设置 MCSM_SKYSKI_NETWORK=host, 停止容器后将持久化 Web 配置 httpIp 改为 127.0.0.1, 并按既有 Console OIDC/网关、账户预绑定文档配置。不能自动推断生产域名、身份及密钥。本镜像已通过真实 Console 联合及 Minecraft 1.21.1 验收, 正式发布仅提供一体化部署镜像。Console 必做接入步骤及 Java 安装完整教程见仓库首页 README, 附件是否已上传以 Release 页面为准。

## 手动安装和切换 Java

在 /data 持久化目录中, Java 统一放在 /data/java/ 下。自行从可信来源下载 Linux x86-64 JDK/JRE 的 tar.gz 压缩包, 核对官方校验值。不要下载 Windows 版本。

通过 Docker 管理界面的终端 (默认非 root 用户) 或 docker exec 进入容器, 将压缩包传入 /data/java/。例如已上传 /data/java/your-jdk.tar.gz, 可执行:

    mkdir -p /data/java/jdk-17
    tar --no-same-owner -xzf /data/java/your-jdk.tar.gz -C /data/java/jdk-17 --strip-components=1
    /data/java/jdk-17/bin/java -version

目录名称和压缩包的内部目录结构须按实际版本调整; 若压缩包没有顶层目录, 不使用 --strip-components=1。Java 8 等较早版本使用 -version 检查。

各实例可在启动命令填写独立的 Java 路径, 例如:

    /data/java/jdk-17/bin/java -Xms512M -Xmx2G -jar server.jar nogui

如果希望使用普通 java 命令, 手动指定默认版本:

    ln -sfn jdk-17 /data/java/default
    java -version

可以并存多个版本, 不要求选择默认版本。所有手动安装的 Java 都保存在 /data 卷, 容器重建后仍可使用。普通进程实例不需要宿主机安装 Java; 不建议通过 apt 在容器可写层安装 Java, 因为重建容器会丢失这类安装。验收仅使用真实 Java 17/21 作为手动安装实例, 其他版本需选择适用于 Debian 基础镜像的发行包。

# 单镜像部署候选版（验收中）

镜像: skyskitown/mcsmanager:v10.22.2-skyski (Linux amd64)。

在 Docker 图形管理界面导入镜像, 创建容器时选择默认 bridge 网络, 保留默认启动命令, 映射 Web TCP 23333 (建议只绑定本机或可信管理网络), 将持久化存储挂载至 /data, 启动即可。首次访问由使用者在原生初始化页面设置管理员, 不内置密码。Daemon 自动初始化随机密钥及内部节点, 不需要映射 24444。Java 21 已内置。容器以 UID/GID 1000 运行, 默认 Docker volume 自动初始化; 使用宿主机目录时必须预先允许 1000 写入, 不使用 chmod 777。删除匿名卷会丢失数据, 建议明确选择持久化卷。

CLI 等价: docker run -d --name mcsm -p 127.0.0.1:23333:23333 -v mcsm-data:/data --restart unless-stopped skyskitown/mcsmanager:v10.22.2-skyski

Console 联动模式必须明确选择 Linux host 网络、设置 MCSM_SKYSKI_NETWORK=host, 停止容器后将持久化 Web 配置 httpIp 改为 127.0.0.1, 并按既有 Console OIDC/网关、账户预绑定文档配置。不能自动推断生产域名、身份及密钥。本候选版本仍需独立与 Console 验收, 不替换已发布的双镜像发行包。

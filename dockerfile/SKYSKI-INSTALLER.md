# 交互式一键部署

适用于同一台 Debian x86-64 服务器上已经正常运行的 Skyski Console (标准 Compose)、Nginx、已有 HTTPS 证书和 Docker。仅支持 MCSManager 全新部署, 不迁移或覆盖已有实例。

脚本已通过真实 Docker、Console SSO、现有服务/OIDC 客户端保留及拒绝重复部署验收 (Linux CI)。正式附件发布后, 在 Debian 服务器终端下载并核对发行版脚本, 使用 sudo python3 deploy-skyski.py 启动。根据提示输入 Console 项目目录、MCSManager 域名、管理员账户、密码、动态验证码。域名 DNS 与 HTTPS 证书仍需事先准备; 不自动修改 DNS 或申请证书。

脚本自动下载或校验一体化镜像, 创建临时回环容器、初始化本地管理员、生成三个独立密钥、绑定实际 Console 管理员、重新创建正式 Host 容器、更新已有 Console OIDC 配置、生成 Nginx 配置并注册服务。若发现已有容器/数据卷或非标准代理配置, 会拒绝覆盖。保留配置备份, 发生错误尽力恢复原设置, 保留新数据卷供检查。安装器会验证实际 SSO 管理员登录; 最终仍需用户在浏览器确认实际部署环境。Java 由用户手动安装。

可用 --help 查看参数, --ca-cert 指定私有 PKI 的可信 CA 证书, --bundle 指定已下载的四个正式发行文件所在目录。已有 Console 的自定义配置、非标准网络及旧数据迁移不在当前脚本支持范围。

验收仅覆盖标准 Compose 与生成式 Nginx 的隔离 Linux CI 环境; 不保证所有 Debian 实机和异常回退场景。请先备份。正式附件是否已上传以 Release 页面为准。

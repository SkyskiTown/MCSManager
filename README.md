# MCSManager - Skyski 适配版

## Debian Docker 一体化安装教程 (新手版)

当前版本: v10.22.2-skyski (Web 10.22.2 / Daemon 4.19.4)  
适用环境: 同一台 Debian/Linux x86-64 服务器, 已安装 Docker, 运行 Skyski Console 和 Nginx。  
安装方式: 导入一体化镜像, 初始化管理员, 接入 Skyski Console 统一鉴权, 最后通过 Console 进入 MCSManager。MCSManager 本身无需 Compose, 无需在 Debian 安装 Node.js 或 Java, 无需手动建立节点。镜像不预装 Java, 需要运行 Java 游戏时再自行安装。

### 先看这里

交互式一键部署脚本正在开发验收: [deploy-skyski.py](dockerfile/deploy-skyski.py) / [使用范围及说明](dockerfile/SKYSKI-INSTALLER.md)。正式发布前请勿直接用于生产; 下文为已验收镜像的手动部署参考。

本项目专为 Skyski Console 统一管理而设计, Console 联动是正式部署的必要步骤, 不是可选功能。

**必须按顺序完成第 1 至第 5 步。** 第 3、4 步的直接访问仅用于首次初始化和本地账户准备; 第 5 步完成后才算安装完成。之后统一从 Console 登录, 不再直接使用服务器 IP 及 23333 端口管理。第 6 步安装 Java、第 7 步创建游戏实例属于实际使用教程, 不影响 Console 联动本身。

本文以服务器局域网 IP 地址 192.168.1.100 为例。请把它换成你自己的服务器地址, 不要照抄示例 IP。不同 Docker 管理界面的按钮名称可能不同, 但填写的内容相同。

## 第 1 步: 准备 Docker 和 Skyski Console

服务器是实际运行 Debian 和 MCSManager 的电脑; 你日常使用的 Windows 电脑或手机只是用浏览器打开管理页面。

如果服务器已经有 Docker 管理界面, 能看到镜像、容器和存储卷等栏目, 无需重复安装 Docker, 继续确认下面的 Console 准备条件。

如果使用的是纯 Debian, 可以打开 Debian 终端, 输入:

```bash
docker --version
```

若显示 Docker 的版本号, 说明已经安装。若提示 command not found, 请先按照 [Docker 官方 Debian 安装教程](https://docs.docker.com/engine/install/debian/) 安装 Docker Engine。纯 Debian 不会自动附带 Docker 图形界面; 没有图形界面时, 使用本教程每一步附带的终端命令即可。

在 Debian 终端运行 hostname -I 可查看服务器 IP 地址。通常使用与你电脑在同一局域网的 IP, 而不是 Docker 自己创建的网段。也可以在路由器的设备列表里查看。

本文的 Debian 终端命令需要有 Docker 操作权限。如果出现 permission denied, 使用有权限的管理员账户, 或在 Docker 命令前加 sudo。不要为了访问 Docker 而随意给其他人管理员权限。

### 确认 Console 已就绪 (必须)

如果尚未部署 Console, 先打开 [Skyski-Console 私密仓库](https://github.com/SkyskiTown/Skyski-Console), 按其部署教程完成 Console 安装, 使用支持 MCSManager 联动的版本。已有 Console 时不要重新初始化数据库或管理员。

确认自己的 Console HTTPS 网址可以打开, 管理员可以登录并通过二步验证, 同一台服务器上的 Nginx 可以正常提供 HTTPS。若上述条件未满足, 先完成 Console 部署, 再继续第 2 步。第 5 步将说明如何注册服务、配置单点登录和代理, 不必现在提前填写。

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

## 第 3 步: 创建初始化用容器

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

**网络安全:** 本步骤仅用于临时初始化管理员, 并非正式网络配置。本例适用于没有将管理端口对公网开放的可信家庭局域网。如果界面没有端口绑定地址选项, 默认映射可能监听所有网卡。请确保服务器的 Docker 防火墙规则、路由器和云安全组均未将 23333 开放到互联网。仅允许可信管理电脑访问。不要单靠 UFW 的普通入站规则判断 Docker 端口已被阻止。如果是公网服务器或不可信网络, 使用文末故障排查中的临时 SSH 隧道访问方式。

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

注意: 第 5 步将保留原数据卷并重新创建正式容器, 使用 Host 网络和 Console 鉴权。初始化完成后不要长期保留直接对局域网开放的管理端口。

## 第 4 步: 首次初始化 MCSManager 管理员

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

到这里仅完成了首次初始化, 还没有完成正式部署。请立即继续第 5 步, 将这个本地管理员绑定到 Console 管理员, 启用统一鉴权。需要普通用户时, 可在此时创建对应的本地账户并分配实例权限。

如果打不开网页, 先看第 9 步故障排查。

## 第 5 步: 接入 Skyski Console (必须)

这是正式安装的必要步骤。完成前面首次初始化后, 必须完成本节才能将 MCSManager 正式接入 Skyski Console。如果尚未安装 Console, 请返回第 1 步完成准备工作。

完成本节后, 访问 Console, 输入 Console 账号密码和二步验证码, 点击 MCSManager 卡片, 即可进入已绑定的 MCSManager 账户。普通用户仍只能使用管理员分配的实例, 不会因为拥有 Console 账户而自动获得 MCSManager 管理权限。

### 5.1. 准备工作: 先确认这几件事

本教程以 Console 和 MCSManager 都部署在同一台 Debian 服务器, Console 使用 Skyski-Console 仓库的 Docker Compose 部署, Nginx 运行在宿主机为例。已有其他部署方式时, 请使用实际的服务管理方式, 不要重新安装 Console 或替换现有数据。

| 项目 | 本教程示例 |
| --- | --- |
| Console 网址 | https://console.skyski.top |
| MCSManager 网址 | https://mcsm.skyski.top |
| Console 内部端口 | 8090 |
| MCSManager 内部端口 | 23333 |
| MCSManager 容器名 | MCSManager |
| MCSManager 存储卷 | mcsm-data |
| Console 项目目录 | /opt/Skyski-Console (按实际位置替换) |

以上域名、目录均须按你自己的实际情况填写。mcsm.skyski.top 是本节采用的管理子域名示例。后文命令假设使用上述容器名和命名卷; 如果你之前选择的是其他卷名或文件夹挂载, 务必替换为原来的存储位置, 不要创建新的空数据卷。

开始前:

1. 先按正文第 1 至第 4 步完成 MCSManager 临时初始化, 可以正常登录管理员并看到本地节点。
2. 确认 Console 已可正常登录、完成二步验证, 并可以通过 HTTPS 访问。
3. 确认 Console 已更新到支持 MCSManager 联动的源码版本, 而不是最初的仅代理鉴权版本。参阅 [Skyski-Console 私密仓库](https://github.com/SkyskiTown/Skyski-Console), 需要仓库访问权限。
4. 在域名 DNS 管理页面为 MCSManager 添加指向服务器的记录, 并确认 Nginx 使用的可信 HTTPS 证书覆盖 Console 和 MCSManager 两个域名。已有通配符证书时也要检查实际覆盖范围。不要为了完成这一步关闭证书检查。
5. 先停止全部游戏实例, 按正文第 8 步备份 MCSManager 的 /data 卷。同时备份 Console 的数据卷、.env、服务域名配置和 Nginx 配置; 不要重新生成 Console 主密钥。

本节涉及服务器配置, 建议在维护时段操作。过程中不要将未完成鉴权的 MCSManager 管理端口开放到公网。

### 5.2. 在 Console 网页添加 MCSManager 服务

在自己的电脑浏览器操作:

1. 打开 https://console.skyski.top (换成你的 Console 网址), 登录管理员并通过二步验证。
2. 找到“服务与访问权限”中的“服务目录”, 点击“添加服务”。
3. 按下表填写:

| 字段 | 填写内容 |
| --- | --- |
| 完整子域名 | mcsm.skyski.top (你的实际管理域名, 不带 https:// 和末尾斜杠) |
| 服务名称 | MCSManager |
| 服务描述 | Minecraft 服务器管理 |
| 排序 | 0 (也可以按自己的需要填写) |
| 启用服务 | 勾选 |

4. 点击保存。如果已经有该域名的服务, 编辑原条目, 不要重复添加。
5. 若有普通用户需要管理游戏, 在“用户访问授权”中为对应用户勾选 MCSManager。管理员默认可访问已启用服务。

此时工作台可能已经出现 MCSManager 卡片, 但先不要点击它。添加卡片并不会自动配置 DNS、Nginx 或单点登录。

### 5.3. 创建三个独立的密钥

在 Debian 服务器终端执行以下命令, 每一行会显示一个随机字符串:

```bash
openssl rand -hex 32
openssl rand -hex 32
openssl rand -hex 32
```

分别记录为:

| 名称 | 用途 |
| --- | --- |
| OIDC 客户端密钥 | Console 与 MCSManager 单点登录 |
| MCSManager 网关密钥 | Console、Nginx 与 MCSManager 之间的身份验证 |
| 分片传输密钥 | MCSManager 内部文件分片传输 |

三个值必须不同, 也不能与 Console 原有 CONSOLE_PROXY_KEY 或其他服务的密钥相同。请将它们保存在自己可访问的安全位置, 不要截图发给他人, 不要上传 GitHub。后面每次看到对应名称时, 填入这一次生成的同一个值, 不要重新生成。

### 5.4. 配置 Console 的单点登录

在 Debian 服务器上进入已经部署的 Console 项目目录。以下路径是示例, 换成实际包含 compose.yaml、.env 和 deploy 目录的位置:

```bash
cd /opt/Skyski-Console
ls -a
```

确认列表中有 .env 和 compose.yaml。不要在陌生目录新建一套 Console。先备份配置:

```bash
cp -p .env ".env.backup-$(date +%Y%m%d-%H%M%S)"
chmod 600 .env
nano .env
```

如果 nano 未安装, 使用你熟悉的本地文本编辑器或由管理员安装 nano。不要用在线 JSON 编辑器处理密钥。

保留原有配置, 增加以下内容。每个环境变量只出现一次, 已存在时修改原行。替换中文占位符和示例域名。

```dotenv
SKYSKI_MCSM_GATEWAY_HOST=mcsm.skyski.top
SKYSKI_MCSM_GATEWAY_KEY=你的网关密钥
SKYSKI_MCSM_SOCKET_ENABLED=1
SKYSKI_MCSM_FILES_ENABLED=1
CONSOLE_OIDC_CLIENTS='{"mcsm":{"host":"mcsm.skyski.top","redirect_uri":"https://mcsm.skyski.top/api/auth/sso/callback","secret":"你的OIDC客户端密钥","require_pkce":true}}'
```

最后一行是一个 JSON 对象, 供 Console 读取单点登录客户端。外层单引号属于 .env 文件格式, 不要删除内部双引号。

**如果 CONSOLE_OIDC_CLIENTS 已经配置了其他应用**, 只在原有 JSON 对象内增加 mcsm 成员, 保留其他所有客户端; 不要用上面整行覆盖它们。已有 mcsm 客户端时编辑原成员, 不要重复定义。检查 host 与 redirect_uri 都使用同一实际 MCSManager 域名。保持原有 CONSOLE_DOMAIN、CONSOLE_PROXY_KEY 和 CONSOLE_DATA_DIR 不变。

使用 nano 时, 按 Ctrl+O、回车保存, 再按 Ctrl+X 退出。

在 Console 项目目录执行:

```bash
docker compose config --quiet
docker compose up -d --force-recreate --no-deps console
docker compose ps
```

若当前 Console 镜像还未包含联动代码, 先按 Console 仓库的实际升级说明构建和验收, 再重建容器。上述命令使用原来的 Console 数据卷, 不要执行 docker compose down -v。Console 重建可能暂时中断已有管理会话。重新打开 Console 网页, 确认仍能登录, 并访问 https://console.skyski.top/.well-known/openid-configuration (换成实际域名); 正常情况下会显示一份包含 issuer 等字段的 JSON。该地址的 issuer 应与实际 Console HTTPS 网址一致。

### 5.5. 找到需要绑定的账户

这里的“绑定”是把已经存在的 Console 用户和已经存在的 MCSManager 用户明确对应起来, 不需要两边用户名相同, 不会共享密码。

在 Console 管理员网页:

1. 找到“用户管理”下方的“用户访问授权”。
2. 展开“管理员服务绑定身份标识”, 复制显示的完整身份标识。
3. 若要绑定普通用户, 展开该用户下面的“服务绑定身份标识”, 分别复制。
4. 记录每个身份标识对应的实际 MCSManager 用户名。不要复制用户名、显示名称或验证码来代替身份标识。

例如, Console 管理员对应 MCSManager 的 admin, 某个 Console 普通用户对应 MCSManager 的 playeradmin。这里只是举例, 不要照抄不存在的用户。

如需普通用户, 先在第 4 步的临时初始化模式下创建实际账户, 为其分配所需实例权限, 并在 Console 中授予该用户 MCSManager 服务访问权。每个 Console 身份只能绑定一个 MCSManager 账户。至少要正确绑定一个 MCSManager 管理员, 普通用户不应绑定管理员账户。

### 5.6. 修改 MCSManager 的配置 (不用手工编辑 JSON)

接下来会停止原容器并修改持久化数据, 不会删除原来的账户、实例、Java 或节点密钥。请确认已完成 5.1 的备份, 且没有游戏正在运行。

在 Debian 服务器终端执行:

```bash
docker stop -t 30 MCSManager
docker volume inspect mcsm-data --format '{{.Name}}'
```

第二行应显示 mcsm-data。若显示不存在, 停止操作, 先检查原容器的存储卷名称或文件夹挂载位置。可运行 docker inspect MCSManager --format '{{json .Mounts}}' 查看原来的挂载; 不要把新的空卷当成原卷。

下方是一段配置辅助命令。它会询问你的 Console 网址、管理域名、OIDC 密钥、管理员绑定资料, 然后修改原数据卷中的对应 JSON。请整段复制至 Debian 终端, 从 python3 开头一直到最后一行 PY, 再按回车。需要有 Docker 操作权限; 如需 sudo, 将第一行改为 sudo python3 - <<'PY'。密钥输入不回显是正常的。

```bash
python3 - <<'PY'
import getpass
import json
import re
import subprocess
from urllib.parse import urlsplit

with open("/dev/tty", "r") as tty:
    def ask(label):
        print(label, end="", flush=True)
        return tty.readline().strip()

    issuer = ask("Console HTTPS 网址 (例如 https://console.skyski.top): ").rstrip("/")
    host = ask("MCSManager 管理域名 (不带 https://): ")
    secret = getpass.getpass("OIDC 客户端密钥: ")
    u = urlsplit(issuer)
    if (u.scheme != "https" or not u.hostname or u.netloc != u.hostname
            or u.path or u.query or u.fragment
            or not u.hostname.startswith("console.")
            or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\." + re.escape(u.hostname[8:]), host)
            or host == u.hostname
            or host == "email." + u.hostname[8:]
            or not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", secret)):
        raise SystemExit("网址、域名或密钥格式不正确, 未修改配置。")

    bindings = []
    while True:
        name = ask("MCSManager 本地用户名 (第一个必须是管理员, 完成后留空): ")
        if not name:
            break
        subject = ask("对应的 Console 服务绑定身份标识: ")
        if not subject:
            raise SystemExit("身份标识不能为空, 未修改配置。")
        bindings.append({"name": name, "subject": subject})
    if not bindings:
        raise SystemExit("至少需要绑定管理员, 未修改配置。")
    if ask("已备份数据且确认上述对应关系正确? 输入 YES 继续: ") != "YES":
        raise SystemExit("已取消, 未修改配置。")

    code = r"""
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const input = JSON.parse(fs.readFileSync(0,"utf8"));
const read = p => JSON.parse(fs.readFileSync(p,"utf8"));
const configPath = "/data/web/data/SystemConfig/config.json";
const userDir = "/data/web/data/User";
const cfg = read(configPath);
const users = fs.readdirSync(userDir).filter(n=>n.endsWith(".json"))
  .map(n=>({file:path.join(userDir,n), data:read(path.join(userDir,n))}));
const selected = new Set(), subjects = new Set(), changes = [];
for (const binding of input.bindings) {
  const matches = users.filter(u=>u.data.userName===binding.name);
  if(matches.length!==1 || selected.has(matches[0]?.file) ||
     subjects.has(binding.subject)) throw Error("账户不存在或重复绑定");
  const user = matches[0];
  if(changes.length===0 && user.data.permission!==10)
    throw Error("第一个账户必须是 MCSManager 管理员");
  if(changes.length>0 && user.data.permission!==1)
    throw Error("后续账户必须是普通用户");
  if(user.data.ssoBound && user.data.ssoSub!==binding.subject)
    throw Error("账户已绑定其他身份, 请先人工检查");
  if(users.some(u=>u.file!==user.file && u.data.ssoSub===binding.subject))
    throw Error("该身份已存在其他账户绑定");
  selected.add(user.file);
  subjects.add(binding.subject);
  changes.push([user.file,{...user.data,ssoBound:true,ssoSub:binding.subject}]);
}
Object.assign(cfg,{
  httpIp:"127.0.0.1",httpPort:23333,ssl:false,prefix:"",
  reverseProxyMode:true,reverseProxyHeader:"X-Real-IP",
  loginCheckIp:false,enableApiKey:false,dataPlane:"proxy",
  ssoEnabled:true,ssoType:"oidc",ssoOnlyMode:true,ssoAutoRedirect:true,
  ssoProviderName:"Skyski Console",ssoIssuer:input.issuer,
  ssoScopes:"openid profile",ssoClientId:"mcsm",ssoClientSecret:input.secret,
  ssoCallbackUrl:"https://"+input.host+"/api/auth/sso/callback",
  ssoUserIdField:"sub",ssoTokenAuthMethod:"client_secret_basic"
});
function save(file,data) {
  const tmp=file+"."+crypto.randomUUID()+".tmp";
  fs.writeFileSync(tmp,JSON.stringify(data,null,2)+"\n",{flag:"wx",mode:0o600});
  fs.renameSync(tmp,file);
}
for(const [file,user] of changes)save(file,user);
save(configPath,cfg);
console.log("配置成功: 已绑定 "+changes.length+" 个账户。");
"""
    subprocess.run(["docker","volume","inspect","mcsm-data"],
                   stdout=subprocess.DEVNULL,check=True)
    stopped = subprocess.check_output(
        ["docker","inspect","--format","{{.State.Running}}","MCSManager"],
        text=True).strip()
    if stopped != "false":
        raise SystemExit("请先停止原容器。")
    mounts = json.loads(subprocess.check_output(
        ["docker","inspect","--format","{{json .Mounts}}","MCSManager"],text=True))
    if not any(m["Destination"]=="/data" and m.get("Name")=="mcsm-data"
               for m in mounts):
        raise SystemExit("原容器没有使用 mcsm-data, 请先核对存储位置。")
    subprocess.run(
        ["docker","run","--rm","-i","--network","none",
         "--entrypoint","node","-v","mcsm-data:/data",
         "skyskitown/mcsmanager:v10.22.2-skyski","-e",code],
        input=json.dumps({"issuer":issuer,"host":host,"secret":secret,
                          "bindings":bindings}),text=True,check=True)
PY
```

看到“配置成功”才继续。辅助命令使用镜像默认非 root 账户, 不连接外部网络, 保留原账户密码哈希、实例授权和其他配置字段。它不会修改 Daemon 节点密钥。如果报告错误, 不要重新初始化空卷或强行修改身份标识; 检查账户对应关系及备份。若磁盘写入中途失败, 使用原备份恢复再重试。

上述命令专门适用于正文默认的 mcsm-data 命名卷。使用文件夹挂载时, 需将卷检查和挂载参数调整到原来的真实目录, 不可直接照抄。辅助命令是依据已验收的配置结构编写的部署辅助工具, 尚未在实际 Debian 服务器上逐条实测。

### 5.7. 重新创建 MCSManager 容器

之前临时初始化时使用 Bridge 网络, Console 联动需要 Host 网络, 让 Nginx 与 Console 能够在同一台服务器上访问 MCSManager 的本地管理端口。

在 Docker 图形管理界面先确认原容器已经停止、原数据卷仍存在, 再删除旧容器 (不要勾选删除卷/数据), 使用同一张镜像重新创建:

| 设置项 | 填写内容 |
| --- | --- |
| 镜像 | skyskitown/mcsmanager:v10.22.2-skyski |
| 容器名称 | MCSManager |
| 网络模式 | Host (主机网络) |
| 端口映射 | 不填写 |
| 存储卷 | 原有 mcsm-data -> /data |
| 启动命令 | 保持默认 |
| 自动重启 | unless-stopped |
| 停止超时 | 30 秒 |
| 特权模式 | 关闭 |

在“环境变量”栏目逐项添加, 每行的名称和值分别填写:

| 名称 | 值 |
| --- | --- |
| MCSM_SKYSKI_NETWORK | host |
| SKYSKI_MCSM_GATEWAY_HOST | mcsm.skyski.top (实际域名) |
| SKYSKI_MCSM_GATEWAY_KEY | 5.3 生成的网关密钥 |
| SKYSKI_MCSM_CONSOLE_PORT | 8090 (实际 Console 内部端口) |
| SKYSKI_MCSM_SOCKET_ENABLED | 1 |
| SKYSKI_MCSM_FILES_ENABLED | 1 |
| SKYSKI_MCSM_CHUNKS_ENABLED | 1 |
| SKYSKI_MCSM_CHUNK_KEY | 5.3 生成的分片传输密钥 |

不要把 OIDC 客户端密钥填进网关或分片密钥位置。OIDC 密钥已在 5.6 写入 Web 配置。上述开关允许通过 Console 管理实例终端和文件, Nginx 也需要启用对应代理。

点击创建并启动, 确认容器正在运行。此时网页不应再通过服务器局域网 IP 直接打开, 这是正常的安全设计。管理端口只允许本机代理访问, 无需映射 23333 或 24444。

如果使用纯 Debian 终端, 可用环境变量文件和 docker run 实现相同配置; 本节以图形界面为主。不要将真实密钥作为 docker run 命令行参数保存在终端历史中。

### 5.8. 配置 Nginx 反向代理

Nginx 负责接收实际 HTTPS 域名的访问请求, 先让 Console 核验身份, 再转交给本机 MCSManager。不要用一个不带鉴权的普通反向代理规则代替它。

以下步骤适用于已有 Console 的 Nginx 配置由 Console 仓库 deploy/render_nginx.py 生成的情况。如果你原来使用 Nginx Proxy Manager、其他反向代理或特殊的自定义配置, 不应直接覆盖; 需要按相同鉴权规则适配, 并重新验收。

在 Debian 服务器的 Console 项目目录操作。先查看现有服务域名文件 (通常是 deploy/services.local.json), 使用编辑器打开:

```bash
nano deploy/services.local.json
```

在已有 JSON 对象中增加以下一项, 保留其他服务。若已有该域名则修改原项:

```json
"mcsm.skyski.top": "127.0.0.1:23333"
```

例如已有邮件服务时, 完整文件的结构可能如下 (仅为格式示例, 不要替换原来其他服务的实际地址):

```json
{
  "email.skyski.top": "127.0.0.1:8080",
  "mcsm.skyski.top": "127.0.0.1:23333"
}
```

保存后检查 JSON 格式:

```bash
python3 -m json.tool deploy/services.local.json >/dev/null
```

没有报错才继续。若该文件不存在, 先找出原来生成 Console/Nginx 配置时使用的真实服务列表, 不要以示例文件覆盖现有配置。

生成 Nginx 配置时, 必须保留所有已有服务的代理密钥和设置。以下命令从已经重建的 Console 容器读取实际配置所需的环境变量, 不会把密钥打印到终端, 再调用 Console 自带生成器。

先确认实际 HTTPS 证书路径和原 Nginx 配置文件位置。下面使用 /etc/letsencrypt/live/skyski.top/ 下的证书和 /etc/nginx/conf.d/skyski-console.conf 作为示例。请先检查实际路径, 确认证书覆盖全部服务域名。证书路径不同必须修改, 不要照抄不存在的文件。

在 Console 项目目录执行以下整段命令。若已有 Email/Foxel 等独立网关密钥未保存在 Console 容器环境中, 请先按原部署方式保留它们, 不要继续生成缺少这些密钥的配置。

```bash
umask 077
python3 - <<'PY'
import json
import os
import subprocess
import sys
from pathlib import Path

keys = [
    "CONSOLE_DOMAIN","CONSOLE_PROXY_KEY",
    "SKYSKI_EMAIL_GATEWAY_KEY",
    "SKYSKI_FOXEL_GATEWAY_KEY","SKYSKI_FOXEL_GATEWAY_HOST",
    "SKYSKI_MCSM_GATEWAY_KEY","SKYSKI_MCSM_GATEWAY_HOST",
    "SKYSKI_MCSM_SOCKET_ENABLED","SKYSKI_MCSM_FILES_ENABLED"
]
code = "import os,json; print(json.dumps({k:os.getenv(k,'') for k in "+repr(keys)+"}))"
values = json.loads(subprocess.check_output(
    ["docker","compose","exec","-T","console","python","-c",code],text=True))
if not all(values[k] for k in ("CONSOLE_DOMAIN","CONSOLE_PROXY_KEY",
          "SKYSKI_MCSM_GATEWAY_KEY","SKYSKI_MCSM_GATEWAY_HOST")):
    raise SystemExit("Console 缺少必要配置, 请检查 5.4。")
if values["SKYSKI_MCSM_SOCKET_ENABLED"]!="1" or values["SKYSKI_MCSM_FILES_ENABLED"]!="1":
    raise SystemExit("终端或文件代理开关尚未启用。")
env = {**os.environ,**values}
out = "skyski-console-candidate.conf"
if Path(out).exists():
    raise SystemExit("候选配置文件已存在, 请先安全移走旧候选文件。")
subprocess.run([
    sys.executable,"deploy/render_nginx.py",
    "--services","deploy/services.local.json",
    "--cert","/etc/letsencrypt/live/skyski.top/fullchain.pem",
    "--cert-key","/etc/letsencrypt/live/skyski.top/privkey.pem",
    "--console-port","8090","--output",out
],env=env,check=True)
PY
```

成功后会生成 skyski-console-candidate.conf。它含有私密密钥, 不要上传或分享。上述证书路径与端口必须按实际部署调整。

由服务器管理员检查候选配置是否保留其他已接入服务的 HTTPS、OAuth 回调、WebSocket、上传设置及独立代理密钥。确认候选文件将替换的是原 Console 生成的配置, 不是其他项目的虚拟主机。不要让新旧两个配置同时声明相同域名。

若原配置确实位于 /etc/nginx/conf.d/skyski-console.conf, 在 Debian 终端执行:

```bash
sudo cp -p /etc/nginx/conf.d/skyski-console.conf /etc/nginx/conf.d/skyski-console.conf.backup
sudo install -m 600 skyski-console-candidate.conf /etc/nginx/conf.d/skyski-console.conf
sudo nginx -t
```

看到 syntax is ok 和 test is successful 后才执行:

```bash
sudo systemctl reload nginx
```

如果 nginx -t 失败, 不要重载, 执行以下恢复命令:

```bash
sudo cp -p /etc/nginx/conf.d/skyski-console.conf.backup /etc/nginx/conf.d/skyski-console.conf
sudo nginx -t
```

恢复校验通过后再排查候选配置。若原来不是上述配置路径或使用了其他代理方式, 请按实际情况备份和修改, 不要执行这些示例覆盖命令。确保备份文件不会被 Nginx 的 include 规则加载。

### 5.9. 打开 Console 检查联动是否完成

在自己的电脑浏览器执行以下检查:

1. 打开实际 Console HTTPS 网址, 输入账号密码及二步验证码。
2. 点击工作台上的 MCSManager 卡片。
3. 正常情况下会自动跳转到 MCSManager, 无须再输入本地 MCSManager 密码。
4. 确认管理员能管理节点和实例, 原有游戏、文件和 Java 都仍在。
5. 如果已绑定普通用户, 用该用户单独登录检查: 只能操作已分配的实例; 没有服务访问权的账户不能进入。
6. 在测试实例中确认终端输入输出、文件上传和下载正常。退出 Console 后, 旧的管理会话和终端连接应失效。
7. 在另一浏览器的未登录窗口访问实际 MCSManager 域名, 应跳转至 Console 登录。直接访问服务器管理端口不应绕过鉴权。

**至此 MCSManager 与 Skyski Console 正式部署完成。** 以后通过 Console 的 HTTPS 网址统一进入 MCSManager, 不再通过服务器 IP 及管理端口直接登录。接下来如需运行 Java 游戏, 继续第 6、7 步。

如果出现以下情况:

| 问题 | 检查 |
| --- | --- |
| 卡片打不开或 502 | 查看 MCSManager 容器日志, 检查 Host 网络及本地 23333 端口 |
| 一直跳转到登录页 | 核对 HTTPS 证书、DNS、Console 实际 issuer、回调地址及客户端密钥 |
| 显示未绑定或无权限 | 核对 Console 服务授权和本地账户的完整 subject, 不使用同名自动绑定 |
| 显示 403 | 核对网关域名和密钥在 Console、Nginx、MCSManager 三处一致 |
| 终端或上传失败 | 核对三个功能开关、分片密钥及 Nginx 生成的对应代理 |
| 原有账号或实例不见了 | 检查是否挂载了原 /data 卷; 停止容器, 不要重置或删除旧卷 |

如果接入失败需要暂时回退至初始化状态, 先正常停止游戏与容器, 恢复 5.1 的 MCSManager 配置/数据备份及原网络和端口设置, 恢复相应的 Console/Nginx 配置。不要只清空网关密钥后直接启动 SSO-only 配置, 也不要公开原管理端口作为临时解决方案。

本节按已验收的一体化镜像、Console 现有配置字段和 Nginx 生成器编写, 真实 Console SSO、浏览器、文件、终端和权限隔离已通过 CI 验收。具体 Debian 生产环境、域名、证书及本节辅助命令尚未逐项实机验证; 接入生产前先检查并备份。

## 第 6 步: 手动安装 Java (需要运行 Java 游戏时)

完成第 5 步 Console 正式接入后, 就可以按需要安装 Java。MCSManager 不预装任何 Java 版本。Java 是运行 Minecraft / Spigot 等 Java 服务端所需的程序, 而不是管理面板的依赖。

不同游戏版本需要的 Java 版本可能不同, 例如此次实测的 Minecraft 1.21.1 使用 Java 21。下面以安装 Java 17 为例, 你可以按需要安装其他兼容版本。不要把示例版本当成所有游戏的要求。

### 6.1. 下载 Java

1. 打开 [Eclipse Adoptium 下载页面](https://adoptium.net/temurin/releases/)。
2. 选择 Java 版本, 例如 17 或 21。
3. 操作系统选择 Linux, 架构选择 x64。
4. 类型可选择 JDK (本教程采用 JDK)。
5. 下载 .tar.gz 格式的压缩包, 并记录同一文件的官方 SHA-256 校验值。

Windows 版 .msi、.exe 或 ARM/aarch64 版不能用于这个 Linux x86-64 容器。

### 6.2. 进入容器并安装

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

### 6.3. 安装多个 Java 版本 (可选)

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

## 第 7 步: 创建 Minecraft / Spigot 实例 (按需)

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

## 第 8 步: 日常使用与备份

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

### 8.1. 备份 (建议)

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

## 第 9 步: 常见问题

| 遇到的问题 | 怎么处理 |
| --- | --- |
| 镜像列表里没有 MCSManager | 确认导入的是 all-in-one 镜像文件, 不是源码压缩包 |
| 容器启动后立即停止 | 打开容器日志, 检查 /data 是否有读写权限; 不修改默认启动命令 |
| 网页打不开 | 正式部署应从 Console HTTPS 网址进入, 检查第 5 步的域名、Nginx、容器状态和鉴权; 仅初始化时检查临时 IP 或 SSH 隧道 |
| 管理员初始化失败 | 按页面密码规则设置密码, 重新查看错误提示 |
| 节点未连接 | 查看容器日志, 不对外映射 24444, 不随意重置节点密钥 |
| java: not found | 本镜像没有预装 Java; 按第 6 步安装, 使用绝对路径或设置默认版本 |
| 游戏启动失败 | 核对 Java 版本、启动命令、实际 jar 文件名和内存 |
| 玩家连不上游戏 | 检查游戏是否启动、实际 Host 网络监听端口及防火墙设置 |
| 重建容器后要求重新初始化 | 可能选错了存储卷; 停止容器, 找回原卷, 不要删除旧数据 |

### 9.1. 首次初始化时的临时 SSH 隧道 (仅必要时)

仅在第 3、4 步需要访问绑定在服务器本机的临时初始化页面, 而自己的电脑无法直接访问时使用。若服务器位于公网或不可信网络, 初始化时将管理端口绑定到 127.0.0.1, 而不是直接对外开放。正式接入 Console 后, SSH 隧道不是登录方式, 不得用于绕过 Console 鉴权。

前提: Debian 服务器已经启用 SSH 服务, 你的电脑能够连接该 SSH 服务, 并且你有服务器登录账户。SSH 登录用户名不是 MCSManager 管理员用户名。

例如服务器地址为 192.168.1.100, Debian 登录用户名为 kevin。在你自己的 Windows 电脑上打开 PowerShell 或终端, 输入:

```bash
ssh -N -L 23333:127.0.0.1:23333 kevin@192.168.1.100
```

把 kevin 换成自己的 Debian 登录用户名, 把 192.168.1.100 换成实际服务器地址。首次连接应核对服务器 SSH 主机指纹, 再确认连接, 按要求输入登录密码或使用 SSH 密钥。若 SSH 使用其他端口, 按实际情况增加 -p 参数。

这条命令的意思是: 让你的电脑把本机 23333 端口的浏览器请求, 通过加密 SSH 连接转交给服务器本机的 23333 端口。-N 表示不打开远程命令窗口, -L 表示本地端口转发。

建立连接后, 终端可能没有任何输出, 这是正常的。保持终端窗口打开, 在自己电脑的浏览器访问 http://127.0.0.1:23333/ 。关闭终端或按 Ctrl+C 即结束隧道。

如果自己电脑的 23333 端口被占用, 可以把 -L 后面第一个 23333 改为 23334, 然后浏览器访问 http://127.0.0.1:23334/ 。后面的服务器端口保持 23333。

可信局域网内的临时初始化可跳过本节。完成第 5 步后, 关闭 SSH 隧道, 今后统一使用 Console 登录。

## 项目信息

- [正式 Release](https://github.com/SkyskiTown/MCSManager/releases)
- [官方上游项目](https://github.com/MCSManager/MCSManager)
- [许可证](LICENSE)

一体化镜像已通过 Linux CI 的实际启动、账户与节点初始化、手动 Java 17/21 安装及生命周期、Console 联合和 Minecraft 1.21.1 验收。Debian 实机、特定 Docker 图形界面以及本教程的每条操作命令未逐项实机验证。其他 Java 或游戏版本请按实际兼容性选择。本项目为 Skyski 适配版, 并非 MCSManager 官方发布。

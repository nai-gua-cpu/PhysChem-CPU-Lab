# 邮箱验证网页版

在仓库根目录运行 python android/assets.py build/assets 和 python desktop_offline.py build/assets dist，再把 dist/PhysChem-CPU-Lab-v0.7.0-Offline.html 复制为 web/site.html。交付的演示包已包含此文件。进入 web 目录运行 python server.py，然后打开 http://127.0.0.1:8899/ 。仅接受 student@example.test，模拟验证码显示在本机页面。测试账号在进程退出后清空。不要对外转发演示端口。运行 python test_portal.py 检查认证。

## 正式配置

在仅管理员可访问的服务器环境中配置以下环境变量，勿写入仓库或客户端。生产入口为 server:create，需安装 waitress。不要将 web 目录或 site.html 作为公开静态文件托管。

- LAB_ORIGIN 填 HTTPS 站点根地址，不带结尾斜杠。
- LAB_SECRET 填 32 字节以上的独立随机密钥，使用十六进制表示。可使用 python -c "import secrets;print(secrets.token_hex(32))" 生成并妥善备份。变更密钥会改变账号标识。
- LAB_DB 填站点目录之外的 SQLite 文件绝对路径，仅服务账号可访问。
- LAB_SMTP_HOST、LAB_SMTP_PORT（默认 465，隐式 TLS）、LAB_SMTP_USER、LAB_SMTP_PASSWORD、LAB_SMTP_FROM 由发信服务商提供，使用专用发信账号。

在 web 目录运行以下命令，使用单进程，前置 HTTPS 反向代理保留原始 Host 和 Origin。只代理此服务。离线程序的本机 API 和 Origin 服务不对外开放。

    waitress-serve --listen=127.0.0.1:8898 --max-request-body-size=2048 --call server:create

反向代理需限制每个来源 IP 的发信和验证频率以及并发连接，关闭认证请求正文、查询参数和 Cookie 日志。上线前核查代理和邮件服务商的日志保留配置，并实测投递。验证码认证只验证邮箱控制权，不能阻止批量注册或流量攻击。

## 数据范围

首次验证建立一个带密钥的邮箱标识，重复验证直接登录。SQLite 不保存原始邮箱。服务进程短暂处理收件地址，邮件服务商会收到地址和验证码。验证码 5 分钟有效，最多试 5 次，单邮箱每分钟 1 次、每小时 5 次，全站每小时 100 次。验证码摘要、频率计数和登录会话只在内存中，过期后在后续请求清理，重启清空。账号标识保留至注销。会话有效期 8 小时。注销会删除账号并撤销其全部会话。已载入的离线页面不会远程锁定。实验数据在本机浏览器计算，不随账号同步。

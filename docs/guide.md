# UZ801 eSIM 管理 0.2.3 测试版

面向已测试过手动 QMI 切卡的 ImmortalWrt UZ801。设备需有 LuCI、rpcd、jsonfilter、BusyBox awk、qmicli（含 UIM APDU 功能）。使用 /dev/wwan0qmi0、卡槽 1。仅适用于支持标准 ISD-R 的实体 eUICC。无需 lpac。

## 0.2.3 更新

右上角「显示隐藏信息」同时控制 EID 和 ICCID。刷新网页恢复遮罩。当前套餐的切换和删除按钮置灰，改昵称仍可用。列表按卡片返回的原始顺序显示。支持 SGP.22 可选字段 9F25 时，ICCID 右侧显示卡片估算的占用量（KiB），部分缺失用「—」标记，全部缺失则隐藏该列。扩展查询失败后回退到旧版的只读查询。

## 0.2.2 更新

切换只核对 ICCID，不检测网络。顶部只显示剩余容量与 EID 前 12 位。剩余空间来自 EUICCInfo2，切换时保留启用前读数。刷新套餐可重新读取剩余容量。

## 0.2.1 更新

保留原始顺序。仅停用套餐可删除。核对套餐名称后输入 ICCID 末四位确认。删除会从实体卡移除套餐，原激活码可能无法复用。不会自动切卡或向运营商申请退订，也未实现删除通知上传。如需重新下载，先向运营商确认。仅在卡片确认成功且读回列表核对通过后提示成功。结果不明时请刷新，勿重复提交。

## 0.2.0 更新

仅适配 aarch64_generic 的 opkg 设备。内置静态 ARM64 下载程序和本地二维码识别组件，无需另外安装 lpac、Go 或在线脚本。原有读卡、切换、改名保留。修复 EID 误带长度字节的问题。卡片信息从 EUICCInfo2 读取，剩余容量以 KiB 展示。

### 网页升级

在系统 → 软件包中上传新版 IPK 覆盖升级。等安装成功后在网页重启设备，或在 SSH 执行 /etc/init.d/rpcd restart。需要重新登录，按 Ctrl + F5 刷新网页。先检查已有套餐、EID 位数和剩余空间。

### 下载

1. 保持棒子本身能联网、系统时间正确。建议使用可信本地 USB 网络和 HTTPS 管理页。HTTP 管理页中的凭据可能在局域网内被读取。
2. 点「下载 eSIM」，选择一种方式。图片用本地 jsQR 识别，支持 PNG、JPEG、WebP、GIF 等浏览器可解码的图片，最大 12 MB，建议只保留一个清晰二维码。可使用 tests/example.gif 测试识别，到核对页面后取消，示例无下载能力。
3. 完整码可输入 LPA:1$域名$匹配码 或 1$域名$匹配码，支持附加 OID 和 $$1 确认码标志。分段输入填写 SM-DP+ 域名、匹配码、可选 OID。运营商另给的确认码填在独立输入框。仅支持标准域名及常见激活码，非标准链接不支持。
4. 确认服务器、匹配码和 EID，再提交。图片不会上传。激活信息将经 LuCI 传给棒子，在棒子上访问运营商服务器。下载程序读取本机 IMEI 参与认证。程序不把激活码存入配置或状态文件。不要分享带凭据的抓包、进程参数或调试记录。
5. 使用现有网络下载，回传本次安装通知并重读列表。默认不发送启用命令。保持通电，勿并发操作。遇到未确认或回执待处理，先刷新列表检查，勿重复使用一次性激活码。回执失败没有自动重试。建议先用可补发的测试套餐。

### 测试与依赖

下载程序基于 github.com/damonto/euicc-go v1.2.0 与 wwan-go v0.0.1，二维码组件 jsQR 1.4.0。依赖源码见 helper/vendor，二维码源码随 root/www 分发，许可见 root/usr/share/esim801/licenses。下载使用随包的生产 CI 根证书及 HTTPS 校验，禁止重定向和内网目标。证书不兼容、设备时间错误、DNS 故障或代理返回的保留地址可能导致连接失败。没有关闭证书检查的选项。

在 helper 下运行 go test -buildvcs=false .。用 CHROME 指向 Chromium 可执行文件后运行 python3 tests/ui.py 可测试三种入口。浏览器测试使用模拟 LuCI、模拟卡数据和测试二维码，无真实下载。tests/test.py 用模拟下载程序验证异步传参与列表复核。开发测试不需要真实激活码。

## 0.1.1 更新

修复 19 位 ICCID 的原始填充位置检查。用 569 字节模拟响应覆盖混合卡号，执行 python3 tests/mixed.py 可验证。升级可在 LuCI 软件包页面直接上传新版 ipk，再重启 rpcd 或设备并重新登录。首次刷新核对当前套餐。无需先卸载。

## 安装与首次检查

用 USB 或本地 Wi-Fi 登录。将 ipk 用 WinSCP 的 SCP 模式放在 /tmp/，然后在 SSH 执行

```sh
opkg install /tmp/luci-app-esim_0.2.3-1_aarch64_generic.ipk && /etc/init.d/rpcd restart
ubus -v list esim801
```

重启 rpcd 会中断现有网页会话。重新登录 LuCI，强制刷新，打开「网络 → eSIM 管理」。初次打开只读。核对套餐数量、当前套餐、ICCID 尾号。若与预期不符，先排查，不要切换。网页默认遮罩号码，读权限用户仍可查看完整号码。只给可信管理员授权。

## 使用

- 点击「切换」后核对目标昵称和卡号尾号，再确认。蜂窝网络会中断，保持设备通电。插件读取完整列表后按原始 ICCID 匹配，只发送一次启用请求。收到超时或通道失效后同样核对当前 ICCID。由原有 ModemManager 和 netifd 自动重连。不会更改 APN、重置基带、自动回切或重启设备。
- 核对 ICCID 成功后立即结束。未匹配时每 2 秒重读，窗口约 30 秒，QMI 本身等待时间另计。使用目标卡可能触发套餐计时或计费。
- 「改昵称」会写入实体卡。仅支持 1–64 个 UTF-8 字节，部分卡可能拒绝。此功能仅做过模拟测试。写入后重新读取确认。
- 不要同时手工发送 APDU。刷新只读取卡片。运行状态含卡号和昵称，存放于 /var/run/esim801，默认仅 root 可读，不上传。源码和测试不含真实卡号。

## 故障排查

若菜单未出现，检查上面 ubus 输出是否有 status、refresh、enable、rename、delete、download。若界面读卡失败，可以在没有其他任务时执行下列只读测试。第二行等待几秒再运行。

```sh
ubus call esim801 refresh '{}'
ubus call esim801 status '{}' | jsonfilter -e '@.phase'
```

ready 表示列表已读出。channel 表示打开通道失败，list_error 表示卡片列表读取或解析失败。请反馈阶段名和报错，勿公开完整 status、卡号或带参数的进程记录。若设备异常终止任务且长期停留在读取中，先用 ps 检查 worker 是否存在，确认没有任务后才可运行 rmdir /var/run/esim801/lock 并刷新。

## 卸载

等当前操作结束后执行。卸载不会改变卡内套餐。

```sh
opkg remove luci-app-esim && /etc/init.d/rpcd restart
```

## 开发

在 Linux 源码目录执行 python3 tests/test.py 和 node tests/ui.js。前者模拟 qmicli（包括 10 条记录、分段返回、超时、拒绝和改名），后者使用模拟 DOM 及 RPC 测试前端交互。可选的 tests/ui.py 需要 Playwright 与 Chromium，仍使用模拟 LuCI。运行 sh build.sh 以 Go 1.26.3、GNU tar 和 gzip 生成 opkg 安装包。不要把 ipk 当作 apk 使用。

协议参考 [GSMA SGP.22 v2.2.1](https://www.gsma.com/newsroom/wp-content/uploads/SGP.22-v2.2.1-2.pdf)，主要使用 GetProfilesInfo、EnableProfile、GetEID 与 SetNickname。

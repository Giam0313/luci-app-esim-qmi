# luci-app-esim-qmi

在 UZ801 的 LuCI 页面管理实体 eUICC。通过 `qmicli` 访问卡槽 1 的 `/dev/wwan0qmi0`，无需安装 lpac。适用于使用 opkg 的 ImmortalWrt（aarch64_generic）。

**v0.2.3** · [下载 IPK](dist/luci-app-esim_0.2.3-1_aarch64_generic.ipk?raw=true) · [SHA-256](dist/SHA256SUMS) · [使用说明](docs/guide.md)

## 安装

确认已安装 LuCI、rpcd、jsonfilter、BusyBox awk，以及支持 UIM APDU 的 qmicli。安装包仍使用 `luci-app-esim` 名称，可覆盖本项目旧版本。不要混装其他同名插件。

1. 在 LuCI 的「系统 → 软件包」上传 IPK，或将其复制到设备的 /tmp 后运行下方命令。
2. 重启 rpcd，重新登录 LuCI，按 Ctrl + F5 刷新。
3. 打开「网络 → eSIM 管理」，核对卡号及套餐列表。

```sh
opkg install /tmp/luci-app-esim_0.2.3-1_aarch64_generic.ipk && /etc/init.d/rpcd restart
```

## 套餐管理

- 查看剩余容量、EID 和 ICCID。号码默认打码，列表沿用卡片原始顺序。支持 9F25 的卡片还可显示套餐估算占用。
- 通过二维码图片、激活码或分段输入下载套餐。下载后需手动切换。
- 修改昵称、切换套餐、删除停用套餐。删除需要输入 ICCID 末四位，原激活码可能无法复用。当前版本不上传删除通知。
- 切换成功表示已核对目标 ICCID。网络注册和拨号由 ModemManager 与 netifd 处理。建议通过 USB 或本地 Wi-Fi 操作。

## 实测范围

UZ801 V2.1（MSM8916）已验证切卡、搜网时再次切卡、重启后自动联网。未验证所有卡片对套餐大小的支持，也未验证拨号失败后的每种重试场景。提交问题前请遮盖设备标识、卡号、激活码和二维码。

## 构建与测试

在 Linux 下使用 Go 1.26.3、GNU tar 和 gzip 构建。脚本使用随仓库提供的依赖，生成的 IPK 位于项目根目录。测试使用模拟卡片。

```sh
python3 tests/mixed.py
python3 tests/test.py
node tests/ui.js
(cd helper && go test -mod=vendor ./...)
sh build.sh
```

第三方组件包括 euicc-go、wwan-go 和 jsQR，详见[许可文件](root/usr/share/esim801/licenses)。

## License

Original project code and documentation are licensed under the [MIT License](LICENSE). Third-party components retain their respective licenses; see [bundled license notices](root/usr/share/esim801/licenses) and the vendored dependency license files. This license does not replace third-party terms.

# xykbms-web 中文增强版

把 ThinkPad 经典键盘（通过 XY `xy_3dg12` 控制板，USB VID `0x5859`）改成 USB 键盘的**浏览器配置工具**。

[English](README.en.md) · [한국어](README.ko.md) · [改动记录](CHANGES.md)

这是一个用 Python 写的本地小服务器：通过 HID 与键盘板通信，在浏览器里编辑配置。它是 Windows 独占的 `XYKBMS_SwUpdate.exe` 的替代实现，覆盖日常设置，刻意不实现固件升级和引脚映射改动。

![键位编辑器](screenshot.png)

> 本 fork 的界面、错误提示和键位图例已全面中文化，并针对 macOS 做了功能扩展。原版界面为韩文。

## 功能

- **键位编辑器**：点击 ThinkPad X220 键盘图片上的键即可指定新功能，基础层与 Fn 层（板上 18 个槽位）都支持。配置存在板子里，换电脑依然生效。
- 媒体键、鼠标模拟键、F13–F24 和 macOS 功能（亮度、Mission Control、Spotlight、听写等），并提供**一键套用 MacBook / ThinkPad 两套 Fn 排**。
- **宏**：5 个可编程键，每个是一组快捷键组合（如 `⌘⇧4`），可绑定到 ThinkVantage、麦克风静音键或任意 Fn 组合，由键盘自己执行。
- Mac 布局选项：Alt ↔ Win 交换、右 Alt → Command、Fn ↔ 左 Ctrl 交换、禁用 Win 键。
- TrackPoint 速度、滚动速度、中键行为；无线板的电源与射频设置。
- 从配置读取板子信息（矩阵大小、LED 引脚、Fn 引脚、Fn 层、宏）。
- 每次写入前自动备份，并可列出、载入备份。

### 相对上游的增强

中文版不只是翻译，还做了这些实质扩展（详见 [CHANGES.md](CHANGES.md)）：

- 两套完整 Fn 排预设，切换时先清空全部槽位，不会因"18 槽已满"失败。
- 放宽键值白名单，覆盖 macOS SDK 的键盘页 `0x74–0x86`、`0x9A–0xA4` 和 consumer 页 `0x01–0x2FF`，让更多真实 macOS 键码可写入。
- 允许编辑 LED 引脚（`0x34/0x35/0x36`）和三个板内功能槽（`0x258/0x25A/0x25C`，如 Fn+F8 的 TrackPoint 开关），并做值域校验。
- 补上 ThinkPad 印刷键帽图标（🔋 电池 / 💾 休眠 / 📶 无线 / 📷 摄像头 / TP 小红点）和麦克风静音键、ThinkVantage 按钮的显示名。
- 基础层不再显示 Fn 标识和 Fn 锁定图标，更贴近实体键帽。

## 安装

需要 Python 3.10 或更新版本。

```sh
git clone https://github.com/lxx19970628a/xykbms-zh.git
cd xykbms-zh
python3 -m venv .venv
.venv/bin/pip install .
```

## 使用

```sh
.venv/bin/xykbms-web              # 打开 http://127.0.0.1:8765
.venv/bin/xykbms-web --mock       # 无键盘时试用（模拟板子）
```

| 选项 | 说明 |
|---|---|
| `--port N` | 换端口（默认 8765） |
| `--mock [CONFIG.bin]` | 用模拟板子，可载入已存配置 |
| `--no-browser` | 不自动打开浏览器 |

设 `XYKBMS_VERBOSE=1` 打印每个 HID 包，`XYKBMS_BACKUP_DIR` 换备份目录。

改动停留在界面上，直到点**应用**。应用时依次：

1. 从板子重新读取配置，
2. 存为备份，
3. 检查只有可编辑区域被改，
4. 写入，
5. 等待板子重启并重新连接，
6. 回读并逐字节比对。

## 权限

**macOS**：在系统设置 → 隐私与安全性 → 输入监控 中，允许你的终端（或 Python）。

**Linux**（未测试）：配置接口是 hidraw 设备，默认需要 root。

```sh
echo 'KERNEL=="hidraw*", ATTRS{idVendor}=="5859", TAG+="uaccess"' | sudo tee /etc/udev/rules.d/70-xykbms.rules
sudo udevadm control --reload
```

然后重新插拔键盘。

## 安全

- 只有当改动仅限可编辑字段时才写入：头部设置、矩阵键位表（扫描索引 `0x00`–`0x7F`）、Fn 层、宏、LED 引脚、功能槽。每个改动的键必须是已知值。板子类型、版本、引脚映射、Pn 区和未知字节必须逐字节不变，否则写入前就被拒绝。
- 每次写入前当前配置存到备份目录，命名 `xykbms_config-<日期>-<时间>-<备注>.bin`：

  | 系统 | 目录 |
  |---|---|
  | macOS | `~/Library/Application Support/XYKBMS/backups` |
  | Linux | `~/.local/share/xykbms/backups` |
  | Windows | `%APPDATA%\XYKBMS\backups` |

- 板子以非独占方式打开，连接期间媒体键照常工作。
- 服务器只监听 `127.0.0.1`，拒绝其他 Host / Origin 的请求和非 JSON 的 POST。
- 刻意不实现：BOOT 模式、固件上传、引脚映射和层写入。这些可能让板子变砖。

## 兼容性

- 板子：xy_3dg12（VID `0x5859`）。设置页按配置里存的板子类型自适应。
- 只有当板子引脚映射匹配 X220 原厂布局时才启用键位编辑器，避免把值写错到别的键。其他键盘仍可用设置、宏和备份页。
- 平台：在 macOS 上编写和测试。Linux / Windows 通过 hidapi 应该可用，但未测试。

## 状态

在 ThinkPad X220 经典键盘 + 有线 USB 板（固件 `Dec 12 2025`）、macOS 上测试：读配置、写配置、板子重启后重连、回读都正常，结果逐字节一致。中文版额外在 X220 无线板（固件 `Jun 15 2023`）上实测了 Fn 层预设、宏、功能槽与 LED 引脚编辑。

单元测试覆盖协议、写入安全检查、完整应用流程，以及中文版新增的白名单与功能槽校验：

```sh
python3 -m unittest discover -s tests
```

这是年轻的工具。先看板子信息页，并保留自动备份。

## 硬件说明

- 写入配置后板子会自行复位并在 USB 上重新枚举，工具会自动重连。
- 麦克风静音键（扫描 `0x67`）和 ThinkVantage 按钮（扫描 `0x07`）在原厂键位表里是空的。它们的扫描索引遵循 X220 矩阵，编辑器把它们作为额外键提供。
- 连续按 Insert 六次会进入板子内置的设置模式，容易误触。
- 背光命令可用，但只有键盘带背光 LED 时才看得到效果。

关于 HID 协议和配置布局，见 [PROTOCOL.md](PROTOCOL.md)。

## 来源与许可

- 上游：[jwgo/xykbms-web](https://github.com/jwgo/xykbms-web)，LGPL-2.1。本仓库是其**修改版**，中文化并有功能扩展，改动见 [CHANGES.md](CHANGES.md)。
- HID 协议与配置布局来自 [hughsie/xykbms-gtk](https://github.com/hughsie/xykbms-gtk) 的 `PROTOCOL.md`（从 Windows 工具逆向得到）。本实现是独立编写。
- X220 键矩阵（用于定位麦克风静音键与 ThinkVantage 按钮）来自 ZMK 的 X220 键盘定义。

许可：LGPL-2.1-or-later，见 [LICENSE](LICENSE)。

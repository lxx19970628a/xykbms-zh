# 相对上游的改动

上游：[jwgo/xykbms-web](https://github.com/jwgo/xykbms-web)（LGPL-2.1）。
本仓库在其上做了**界面中文化**与**macOS 功能扩展**，共改动 6 个文件。以下按文件列出，便于上游或他人审阅。

## 概览

| 文件 | 改动行数 | 性质 |
|---|---|---|
| `xykbms/server.py` | +156 / −… | 两套 Fn 预设、新操作、板子信息中文化 |
| `xykbms/static/index.html` | +162 / −… | 界面全面中文化、新增按钮、隐藏基础层 Fn 标识 |
| `xykbms/config.py` | +76 / −… | 白名单放宽、功能槽/LED 引脚可编辑、错误中文化 |
| `xykbms/keynames.py` | +72 / −… | 键名/图例中文化、ThinkPad 印刷图标、预设定义 |
| `xykbms/hidtransport.py` | +28 / −… | 错误与提示中文化 |
| `xykbms/device.py` | +20 / −… | 错误与提示中文化 |

## 功能扩展（非翻译）

### 1. 两套 Fn 排预设（`server.py` / `keynames.py`）

- 新增 `MACBOOK_FN_ROW` 和 `THINKPAD_FN_ROW` 两套完整 Fn 排，以及各自的 `*_EXTRA` 补充映射（方向键、空格等）。
- 新增 `set_fn_preset()`：切换前先清空全部 18 个 Fn 槽位，因此切换预设不会因"槽位已满"而部分失败。
- 新增两个操作 `macbook_fn_row` / `thinkpad_fn_row`，界面上对应两个按钮。
- ThinkPad 键帽印刷图标用 F13/F17–F20 等 macOS 可识别的键码承载（🔋 电池 / 💾 休眠 / 📶 无线 / 📷 摄像头 / TP 小红点），显示时直接读印刷图标。

### 2. 键值白名单放宽（`config.py: is_allowed`）

- 键盘页：新增 `0x74–0x86`（Execute…AS400=）和 `0x9A–0xA4`（SysReq…ExSel），这些是 macOS SDK 的键盘用法，板子在 Keyboard collection 上发送。
- Consumer 页：从固定列表放宽到 `0x01–0x2FF`（含 AL 应用启动键、AC GUI 控制），让更多真实 macOS 键码可写入。`0x300` 以上仍保留拒绝。
- cat3 实验项（上一版曾尝试）已移除，`is_allowed` 对 cat3 返回 `False`，避免写入无效值。

### 3. LED 引脚与板内功能槽可编辑（`config.py: is_safe_edit`）

- LED 引脚 `0x34/0x35/0x36`（Num/Caps/Scroll）：值 `0xFF` 表示未启用，否则为 GPIO 引脚号 `0x00–0x1F`。
- 板内功能槽 `0x258/0x25A/0x25C`：每个 2 字节，格式为 `<扫描码> <0xFF 未分配 / 0xFE 需按 Fn / 0xFD 仅 Pn>`。典型用途是 `0x25A` 上绑定 Fn+F8 的 TrackPoint 开关。
- 这些字段只在**被改动时**才做值域校验，未改动的区域原样放行——避免假板子配置或未知字节被误判为不安全。
- 同时把 `same()` 的安全区间从整块切分到这些新字段，确保其余区域仍逐字节不变。

### 4. 键名与图例（`keynames.py`）

- 新增 `EXTRA_BUTTON_NAMES`：麦克风静音键、ThinkVantage 按钮的中文显示名。
- 新增宏、鼠标、Mac 功能等分组的中文标签，以及常用 macOS 快捷键说明（区域截图、Spotlight、听写、Mission Control、强制退出等）。
- 界面上基础层不再显示 Fn 标识和 Fn 锁定图标，更贴近实体键帽。

### 5. 测试同步（`tests/`）

- `test_config.py`：更新因白名单放宽、功能槽可编辑而过时的断言；新增对非法功能槽修饰值、非法 LED 引脚的拒绝测试，以及对合法功能槽的放行测试。
- 全部 32 个测试通过。

## 纯中文化

以下内容只做语言替换，不改变行为：

- `config.py`：板子类型、射频模式、 Flags A/B 说明、各类错误信息（校验和、版本、长度、蓝牙名称等）。
- `hidtransport.py` / `device.py`：连接、超时、IO 等错误与提示。
- `server.py`：板子信息页字段、操作回显。
- `static/index.html`：全部 UI 文本、按钮、提示、分组标题。

## 已知边界（未改变）

- 板子 HID 描述符只有 Keyboard / Mouse / Consumer / Vendor 四类，无法发出 Apple 私有页（`0xFF01`）的 Launchpad / Globe / 显示切换，也没有 Generic Desktop System Control（Focus/勿扰）。这些不是工具问题，是板子能力边界。
- 电源键不走键值表，由固件直接处理，无映射字段。
- 指示灯绑定主机的 Num/Caps/Scroll LED 状态，macOS 不发 Scroll Lock，第三颗灯不会亮。

## 许可

原项目 LGPL-2.1-or-later。本修改版沿用同一许可，保留上游版权与许可声明，改动以本文件明确标注。

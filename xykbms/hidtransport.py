"""hidapi transport for the vendor collection (Usage Page 0xFF00, Report ID 2).

The vendor collection shares its USB interface with the consumer-control collection (report ID 1, the media
keys), so the device must be opened WITHOUT seizing it. hidapi opens devices exclusively on macOS by default;
that is switched off through hid_darwin_set_open_exclusive(0), and nothing is opened if that is not possible.
On Linux the hidraw backend is preferred, because the libusb backend detaches the kernel driver.
"""

from __future__ import annotations

import ctypes
import os
import sys
import time

from .config import XYIOError, XYNotFound, XYPermission, XYTimeout
from .device import PACKET_SIZE, REPORT_ID

VENDOR_ID = 0x5859
USAGE_PAGE = 0xFF00

hid = None
try:  # pip package "hidapi" (cython-hidapi)
    if sys.platform.startswith("linux"):
        try:
            import hidraw as hid
        except ImportError:
            import hid
    else:
        import hid
except ImportError:  # pragma: no cover
    pass

_VERBOSE = bool(os.environ.get("XYKBMS_VERBOSE"))
_exclusive_off = False


def _need_hid():
    if hid is None or not hasattr(hid, "device"):
        raise XYIOError("hidapi 缺少 hidapi 模块，请先执行 `pip install hidapi`")


def _ensure_non_exclusive() -> None:
    global _exclusive_off
    if _exclusive_off or sys.platform != "darwin":
        return
    lib = ctypes.CDLL(hid.__file__)
    try:
        setter, getter = lib.hid_darwin_set_open_exclusive, lib.hid_darwin_get_open_exclusive
    except AttributeError:
        raise XYIOError("此 hidapi 版本不支持非独占打开。为避免屏蔽媒体键，未打开设备（hidapi >= 0.12 ）")
    setter.argtypes, setter.restype = [ctypes.c_int], None
    getter.argtypes, getter.restype = [], ctypes.c_int
    setter(0)
    if getter() != 0:
        raise XYIOError("hidapi 设置非独占打开失败")
    _exclusive_off = True


def find() -> list[dict]:
    """Vendor-collection entries of XY boards (one per board)."""
    _need_hid()
    return [d for d in hid.enumerate(VENDOR_ID, 0) if d.get("usage_page") == USAGE_PAGE]


def is_present() -> bool:
    try:
        return bool(find())
    except Exception:
        return False


def _trace(arrow: str, p: bytes) -> None:
    if _VERBOSE:
        print(arrow, p.hex(" "), file=sys.stderr, flush=True)


class HIDTransport:
    def __init__(self):
        _need_hid()
        _ensure_non_exclusive()
        entries = find()
        if not entries:
            if hid.enumerate(VENDOR_ID, 0):
                raise XYNotFound("XY 能看到键盘，但找不到配置接口（0xFF00）")
            raise XYNotFound("XY 找不到键盘（接收器），请检查 USB 连接")
        self._dev = hid.device()
        try:
            self._dev.open_path(entries[0]["path"])
        except (OSError, IOError) as e:
            if sys.platform == "darwin":
                raise XYPermission("HID 打开失败。请在“系统设置 → 隐私与安全性 → 输入监控”中"
                                   f"允许此终端（或 Python）后重试（{e}）")
            if sys.platform.startswith("linux"):
                raise XYPermission(f"HID 打开失败，请确认已安装 README 中的 udev 规则（{e}）")
            raise XYIOError(f"HID 打开失败：{e}")
        self._open = True

    def send(self, p: bytes) -> None:
        assert len(p) == PACKET_SIZE and p[0] == REPORT_ID
        _trace("→", p)
        try:
            n = self._dev.write(bytes(p))
        except (OSError, IOError, ValueError) as e:
            raise XYIOError(f"写入失败（{e}）")
        if n < 0:
            raise XYIOError("写入失败")

    def receive(self, timeout_ms: int) -> bytes:
        """Waits for one 19-byte report 0x02. hidapi puts the report ID first for numbered reports;
        other report IDs (1 = consumer control) are dropped."""
        deadline = time.monotonic() + timeout_ms / 1000
        while True:
            left = int((deadline - time.monotonic()) * 1000)
            if left <= 0:
                raise XYTimeout()
            try:
                d = self._dev.read(64, left)
            except (OSError, IOError, ValueError) as e:
                raise XYIOError(f"读取失败（{e}）")
            if not d:
                raise XYTimeout()
            if d[0] != REPORT_ID:
                _trace("· (其他报告，已忽略）", bytes(d))
                continue
            p = bytes(d[:PACKET_SIZE]).ljust(PACKET_SIZE, b"\0")
            _trace("←", p)
            return p

    def flush(self) -> None:
        try:
            self._dev.set_nonblocking(1)
            while self._dev.read(64):
                pass
        except (OSError, IOError, ValueError):
            pass
        finally:
            try:
                self._dev.set_nonblocking(0)
            except Exception:
                pass

    def close(self) -> None:
        if self._open:
            self._open = False
            try:
                self._dev.close()
            except Exception:
                pass

    @staticmethod
    def reconnect_after_reset(old: "HIDTransport | None", timeout: float = 12) -> "HIDTransport":
        """After a config write the board resets itself and re-enumerates. Close the dead handle, wait for the
        device to leave and come back, then open a fresh transport. The timings were found on real hardware."""
        if old:
            old.close()
        start = time.monotonic()
        saw_absent = False
        while time.monotonic() - start < timeout:
            if is_present():
                if saw_absent or time.monotonic() - start > 3:
                    break
            else:
                saw_absent = True
            time.sleep(0.2)
        # give the board time to finish booting: a read right after re-enumeration once left key input dead
        time.sleep(2.5)
        last: Exception = XYNotFound("写入后键盘未重新出现，请拔下 USB 后重新插入")
        for _ in range(12):
            try:
                return HIDTransport()
            except Exception as e:
                last = e
                time.sleep(0.5)
        raise last

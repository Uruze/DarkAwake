import ctypes
import ctypes.wintypes
import pythoncom
import win32com.client

kernel32 = ctypes.windll.kernel32
user32 = ctypes.windll.user32

ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001
ES_DISPLAY_REQUIRED = 0x00000002


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.wintypes.UINT), ("dwTime", ctypes.wintypes.DWORD)]


def get_idle_seconds():
    lii = LASTINPUTINFO()
    lii.cbSize = ctypes.sizeof(LASTINPUTINFO)
    if not user32.GetLastInputInfo(ctypes.byref(lii)):
        return 0.0
    now = kernel32.GetTickCount()
    elapsed_ms = (now - lii.dwTime) & 0xFFFFFFFF
    return elapsed_ms / 1000.0


def set_keep_awake(active):
    """Prevent Windows S0 Modern Standby display-off freeze when active, or release cleanly."""
    if active:
        flags = ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED
    else:
        flags = ES_CONTINUOUS
    return bool(kernel32.SetThreadExecutionState(flags))


class BrightnessController:
    """Controls built-in laptop panel backlight via Windows WMI (supports true 0-backlight on capable hardware)."""

    def __init__(self):
        pythoncom.CoInitialize()
        self.wmi = None
        self.supported = False
        self._connect()
        self.supported = self.get() is not None

    def _connect(self):
        try:
            self.wmi = win32com.client.GetObject("winmgmts://./root/wmi")
        except Exception:
            self.wmi = None

    def get(self):
        for _ in range(2):
            try:
                if self.wmi is None:
                    self._connect()
                if self.wmi is None:
                    return None
                for item in self.wmi.InstancesOf("WmiMonitorBrightness"):
                    return int(item.CurrentBrightness)
                return None
            except Exception:
                self._connect()
        return None

    def set(self, level):
        level = max(0, min(100, int(level)))
        for _ in range(2):
            try:
                if self.wmi is None:
                    self._connect()
                if self.wmi is None:
                    return False
                for item in self.wmi.InstancesOf("WmiMonitorBrightnessMethods"):
                    in_p = item.Methods_("WmiSetBrightness").InParameters.SpawnInstance_()
                    in_p.Properties_("Timeout").Value = 0
                    in_p.Properties_("Brightness").Value = level
                    item.ExecMethod_("WmiSetBrightness", in_p)
                    return True
                return False
            except Exception:
                self._connect()
        return False

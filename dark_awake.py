import ctypes
import ctypes.wintypes as wt
import os
import sys
import threading
import time

from core import __version__
from core.audio import get_max_active_render_peak
from core.config import (
    APP_NAME,
    CONFIG_DIR,
    LOG_PATH,
    is_autostart_enabled,
    load_config,
    save_config,
    set_autostart,
)
from core.icon import create_tray_hicon
from core.power import BrightnessController, get_idle_seconds, set_keep_awake

kernel32 = ctypes.windll.kernel32
user32 = ctypes.windll.user32
shell32 = ctypes.windll.shell32
gdi32 = ctypes.windll.gdi32

LRESULT = ctypes.c_ssize_t
WPARAM = ctypes.c_size_t
LPARAM = ctypes.c_ssize_t

WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wt.HWND, wt.UINT, WPARAM, LPARAM)

# Win32 constants
WM_DESTROY = 0x0002
WM_USER = 0x0400
WM_TRAY = WM_USER + 20
WM_APP_OVERLAY = WM_USER + 21
WM_APP_TRAY_UPDATE = WM_USER + 22
WM_LBUTTONUP = 0x0202
WM_RBUTTONUP = 0x0205
WM_CONTEXTMENU = 0x007B
WM_POWERBROADCAST = 0x0218
PBT_APMRESUMEAUTOMATIC = 0x0012

NIM_ADD = 0x00000000
NIM_MODIFY = 0x00000001
NIM_DELETE = 0x00000002
NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004

MF_STRING = 0x00000000
MF_GRAYED = 0x00000001
MF_CHECKED = 0x00000008
MF_POPUP = 0x00000010
MF_SEPARATOR = 0x00000800
TPM_RIGHTBUTTON = 0x0002
TPM_RETURNCMD = 0x0100

WS_POPUP = 0x80000000
WS_EX_TOPMOST = 0x00000008
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
SW_HIDE = 0
SW_SHOWNOACTIVATE = 4
BLACK_BRUSH = 4

SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79
SM_CMONITORS = 80

# Menu command IDs
ID_DIM_NOW = 1001
ID_PAUSE_1H = 1002
ID_PAUSE_FOREVER = 1003
ID_RESUME = 1004
ID_TOGGLE_AUDIO = 1010
ID_TOGGLE_AWAKE = 1011
ID_TOGGLE_OVERLAY = 1012
ID_TOGGLE_AUTOSTART = 1013
ID_LANG_AUTO = 1020
ID_LANG_ZH = 1021
ID_LANG_EN = 1022
ID_EXIT = 1099
IDLE_OPTIONS = [1, 3, 5, 10, 15]
ID_IDLE_BASE = 2000

I18N = {
    "zh": {
        "status_active": "运行中 · 闲置 {m} 分钟熄屏",
        "status_dimmed": "已暗屏 · 晃动鼠标恢复",
        "status_paused": "已暂停",
        "status_paused_until": "已暂停（剩 {m} 分钟）",
        "dim_now": "立即熄屏测试（2秒后）",
        "pause_1h": "暂停 1 小时",
        "pause_forever": "暂停直到手动恢复",
        "resume": "恢复运行",
        "idle_menu": "闲置熄屏时长",
        "min_fmt": "{m} 分钟",
        "audio_guard": "音频播放时阻止熄屏（外放/有线/蓝牙）",
        "keep_awake": "阻止 S0 现代待机冻结（保持在线）",
        "overlay_fallback": "纯黑遮罩辅助（外接屏/微光屏）",
        "autostart": "开机自动启动",
        "lang_menu": "界面语言 / Language",
        "lang_auto": "跟随系统 (Auto)",
        "lang_zh": "简体中文",
        "lang_en": "English",
        "exit": "退出 DarkAwake",
    },
    "en": {
        "status_active": "Active · Dim after {m} min",
        "status_dimmed": "Dimmed · Move mouse to wake",
        "status_paused": "Paused",
        "status_paused_until": "Paused ({m} min left)",
        "dim_now": "Dim Screen Now (2s)",
        "pause_1h": "Pause for 1 Hour",
        "pause_forever": "Pause Indefinitely",
        "resume": "Resume DarkAwake",
        "idle_menu": "Idle Timeout",
        "min_fmt": "{m} min",
        "audio_guard": "Keep Lit During Audio (Speakers / Wired / BT)",
        "keep_awake": "Prevent S0 Modern Standby Freeze",
        "overlay_fallback": "Black Overlay Assist (External / Dim Displays)",
        "autostart": "Launch at Windows Startup",
        "lang_menu": "Language / 界面语言",
        "lang_auto": "Follow System (Auto)",
        "lang_zh": "简体中文",
        "lang_en": "English",
        "exit": "Exit DarkAwake",
    },
}


class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ("style", wt.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wt.HINSTANCE),
        ("hIcon", wt.HICON),
        ("hCursor", wt.HANDLE),
        ("hbrBackground", wt.HBRUSH),
        ("lpszMenuName", wt.LPCWSTR),
        ("lpszClassName", wt.LPCWSTR),
    ]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wt.DWORD),
        ("hWnd", wt.HWND),
        ("uID", wt.UINT),
        ("uFlags", wt.UINT),
        ("uCallbackMessage", wt.UINT),
        ("hIcon", wt.HICON),
        ("szTip", wt.WCHAR * 128),
        ("dwState", wt.DWORD),
        ("dwStateMask", wt.DWORD),
        ("szInfo", wt.WCHAR * 256),
        ("uVersion", wt.UINT),
        ("szInfoTitle", wt.WCHAR * 64),
        ("dwInfoFlags", wt.DWORD),
    ]


user32.DefWindowProcW.argtypes = [wt.HWND, wt.UINT, WPARAM, LPARAM]
user32.DefWindowProcW.restype = LRESULT
user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
user32.RegisterClassW.restype = wt.ATOM
user32.CreateWindowExW.argtypes = [
    wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    wt.HWND, wt.HMENU, wt.HINSTANCE, wt.LPVOID,
]
user32.CreateWindowExW.restype = wt.HWND
user32.RegisterWindowMessageW.argtypes = [wt.LPCWSTR]
user32.RegisterWindowMessageW.restype = wt.UINT
user32.CreatePopupMenu.restype = wt.HMENU
user32.AppendMenuW.argtypes = [wt.HMENU, wt.UINT, ctypes.c_size_t, wt.LPCWSTR]
user32.TrackPopupMenu.argtypes = [wt.HMENU, wt.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.HWND, wt.LPVOID]
user32.TrackPopupMenu.restype = ctypes.c_int
user32.DestroyMenu.argtypes = [wt.HMENU]
user32.SetForegroundWindow.argtypes = [wt.HWND]
user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, WPARAM, LPARAM]
user32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
user32.MoveWindow.argtypes = [wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.BOOL]
user32.DestroyIcon.argtypes = [wt.HICON]
shell32.Shell_NotifyIconW.argtypes = [wt.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
shell32.Shell_NotifyIconW.restype = wt.BOOL
gdi32.GetStockObject.argtypes = [ctypes.c_int]
gdi32.GetStockObject.restype = wt.HBRUSH
kernel32.GetModuleHandleW.argtypes = [wt.LPCWSTR]
kernel32.GetModuleHandleW.restype = wt.HMODULE


def enable_dpi_awareness():
    """Ensure multi-monitor & high-DPI (125%/150%/200%) overlay coordinates match real physical pixels."""
    try:
        user32.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        user32.SetProcessDpiAwarenessContext.restype = wt.BOOL
        if user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
            return
    except Exception:
        pass
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            user32.SetProcessDPIAware()
        except Exception:
            pass


def detect_system_lang():
    try:
        return "zh" if (kernel32.GetUserDefaultUILanguage() & 0xFF) == 0x04 else "en"
    except Exception:
        return "en"


def log(msg):
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(f"[{ts}] {msg}\n")
    except Exception:
        pass


def acquire_single_instance():
    mutex = kernel32.CreateMutexW(None, False, "Local\\DarkAwake_SingleInstance_v1")
    if kernel32.GetLastError() == 183:
        return None
    return mutex


class DarkAwakeApp:
    def __init__(self):
        self.cfg = load_config()
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.dimmed = False
        self.paused = False
        self.pause_until = 0.0
        self.dim_now_at = 0.0
        self.hw_supported = True
        self.saved_brightness = int(self.cfg.get("saved_brightness", 80))

        self.hinst = kernel32.GetModuleHandleW(None)
        self.wm_taskbar_created = user32.RegisterWindowMessageW("TaskbarCreated")
        self.hwnd = None
        self.overlay_hwnd = None
        self.icons = {
            "active": create_tray_hicon("active", 32),
            "dimmed": create_tray_hicon("dimmed", 32),
            "paused": create_tray_hicon("paused", 32),
        }
        self._current_icon_mode = None
        self._wndproc_ref = WNDPROC(self._wndproc)
        self._overlay_proc_ref = WNDPROC(self._overlay_wndproc)

    def _tr(self, key, **kwargs):
        pref = self.cfg.get("language", "auto")
        lang = pref if pref in I18N else detect_system_lang()
        text = I18N[lang][key]
        return text.format(**kwargs) if kwargs else text

    def _create_windows(self):
        wc = WNDCLASSW()
        wc.lpfnWndProc = self._wndproc_ref
        wc.hInstance = self.hinst
        wc.lpszClassName = "DarkAwakeTrayClass"
        user32.RegisterClassW(ctypes.byref(wc))
        self.hwnd = user32.CreateWindowExW(
            0, wc.lpszClassName, APP_NAME, 0, 0, 0, 0, 0, None, None, self.hinst, None
        )

        owc = WNDCLASSW()
        owc.lpfnWndProc = self._overlay_proc_ref
        owc.hInstance = self.hinst
        owc.hbrBackground = gdi32.GetStockObject(BLACK_BRUSH)
        owc.lpszClassName = "DarkAwakeOverlayClass"
        user32.RegisterClassW(ctypes.byref(owc))
        self.overlay_hwnd = user32.CreateWindowExW(
            WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE,
            owc.lpszClassName,
            "DarkAwakeOverlay",
            WS_POPUP,
            0, 0, 100, 100,
            None, None, self.hinst, None,
        )

    def _overlay_wndproc(self, hwnd, msg, wparam, lparam):
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    def _apply_overlay_ui(self, show):
        if not self.overlay_hwnd:
            return
        if show:
            vx = user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
            vy = user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
            vw = user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)
            vh = user32.GetSystemMetrics(SM_CYVIRTUALSCREEN)
            user32.MoveWindow(self.overlay_hwnd, vx, vy, vw, vh, True)
            user32.ShowWindow(self.overlay_hwnd, SW_SHOWNOACTIVATE)
        else:
            user32.ShowWindow(self.overlay_hwnd, SW_HIDE)

    def _post_overlay(self, show):
        if self.hwnd:
            user32.PostMessageW(self.hwnd, WM_APP_OVERLAY, 1 if show else 0, 0)

    def _post_tray_update(self):
        if self.hwnd:
            user32.PostMessageW(self.hwnd, WM_APP_TRAY_UPDATE, 0, 0)

    def _build_nid(self, mode):
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = self.hwnd
        nid.uID = 1
        nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
        nid.uCallbackMessage = WM_TRAY
        nid.hIcon = self.icons.get(mode, self.icons["active"])
        nid.szTip = f"{APP_NAME} v{__version__} - {self._status_text()}"[:127]
        return nid

    def _add_tray(self):
        mode = self._desired_icon_mode()
        nid = self._build_nid(mode)
        shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))
        self._current_icon_mode = mode

    def _update_tray_ui(self):
        if not self.hwnd:
            return
        mode = self._desired_icon_mode()
        nid = self._build_nid(mode)
        shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(nid))
        self._current_icon_mode = mode

    def _remove_tray(self):
        if not self.hwnd:
            return
        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = self.hwnd
        nid.uID = 1
        shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))

    def _desired_icon_mode(self):
        if self.paused:
            return "paused"
        if self.dimmed:
            return "dimmed"
        return "active"

    def _status_text(self):
        if self.paused:
            if self.pause_until > 0:
                rem = max(1, int((self.pause_until - time.time() + 59) // 60))
                return self._tr("status_paused_until", m=rem)
            return self._tr("status_paused")
        if self.dimmed:
            return self._tr("status_dimmed")
        return self._tr("status_active", m=self.cfg["idle_minutes"])

    def _show_menu(self):
        hmenu = user32.CreatePopupMenu()
        user32.AppendMenuW(hmenu, MF_STRING | MF_GRAYED, 0, f"{APP_NAME} v{__version__} · {self._status_text()}")
        user32.AppendMenuW(hmenu, MF_SEPARATOR, 0, None)

        if self.paused:
            user32.AppendMenuW(hmenu, MF_STRING, ID_RESUME, self._tr("resume"))
        else:
            user32.AppendMenuW(hmenu, MF_STRING, ID_DIM_NOW, self._tr("dim_now"))
            user32.AppendMenuW(hmenu, MF_STRING, ID_PAUSE_1H, self._tr("pause_1h"))
            user32.AppendMenuW(hmenu, MF_STRING, ID_PAUSE_FOREVER, self._tr("pause_forever"))

        user32.AppendMenuW(hmenu, MF_SEPARATOR, 0, None)

        sub = user32.CreatePopupMenu()
        cur_m = int(self.cfg.get("idle_minutes", 3))
        for m in IDLE_OPTIONS:
            flags = MF_STRING | (MF_CHECKED if m == cur_m else 0)
            user32.AppendMenuW(sub, flags, ID_IDLE_BASE + m, self._tr("min_fmt", m=m))
        user32.AppendMenuW(hmenu, MF_POPUP, sub, self._tr("idle_menu"))

        user32.AppendMenuW(
            hmenu, MF_STRING | (MF_CHECKED if self.cfg.get("audio_guard", True) else 0),
            ID_TOGGLE_AUDIO, self._tr("audio_guard")
        )
        user32.AppendMenuW(
            hmenu, MF_STRING | (MF_CHECKED if self.cfg.get("keep_awake", True) else 0),
            ID_TOGGLE_AWAKE, self._tr("keep_awake")
        )
        user32.AppendMenuW(
            hmenu, MF_STRING | (MF_CHECKED if self.cfg.get("overlay_fallback", False) else 0),
            ID_TOGGLE_OVERLAY, self._tr("overlay_fallback")
        )
        user32.AppendMenuW(
            hmenu, MF_STRING | (MF_CHECKED if is_autostart_enabled() else 0),
            ID_TOGGLE_AUTOSTART, self._tr("autostart")
        )

        # Language switch submenu
        lang_sub = user32.CreatePopupMenu()
        cur_lang = self.cfg.get("language", "auto")
        user32.AppendMenuW(lang_sub, MF_STRING | (MF_CHECKED if cur_lang == "auto" else 0), ID_LANG_AUTO, self._tr("lang_auto"))
        user32.AppendMenuW(lang_sub, MF_STRING | (MF_CHECKED if cur_lang == "zh" else 0), ID_LANG_ZH, self._tr("lang_zh"))
        user32.AppendMenuW(lang_sub, MF_STRING | (MF_CHECKED if cur_lang == "en" else 0), ID_LANG_EN, self._tr("lang_en"))
        user32.AppendMenuW(hmenu, MF_POPUP, lang_sub, self._tr("lang_menu"))

        user32.AppendMenuW(hmenu, MF_SEPARATOR, 0, None)
        user32.AppendMenuW(hmenu, MF_STRING, ID_EXIT, self._tr("exit"))

        pt = wt.POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        user32.SetForegroundWindow(self.hwnd)
        cmd = user32.TrackPopupMenu(hmenu, TPM_RIGHTBUTTON | TPM_RETURNCMD, pt.x, pt.y, 0, self.hwnd, None)
        user32.DestroyMenu(hmenu)
        if cmd:
            self._handle_command(cmd)

    def _handle_command(self, cmd):
        with self.lock:
            if cmd == ID_DIM_NOW:
                self.paused = False
                self.pause_until = 0.0
                self.dim_now_at = time.time() + 2.0
            elif cmd == ID_PAUSE_1H:
                self.paused = True
                self.pause_until = time.time() + 3600.0
                self.dim_now_at = 0.0
            elif cmd == ID_PAUSE_FOREVER:
                self.paused = True
                self.pause_until = 0.0
                self.dim_now_at = 0.0
            elif cmd == ID_RESUME:
                self.paused = False
                self.pause_until = 0.0
            elif cmd == ID_TOGGLE_AUDIO:
                self.cfg["audio_guard"] = not self.cfg.get("audio_guard", True)
                save_config(self.cfg)
            elif cmd == ID_TOGGLE_AWAKE:
                self.cfg["keep_awake"] = not self.cfg.get("keep_awake", True)
                save_config(self.cfg)
            elif cmd == ID_TOGGLE_OVERLAY:
                self.cfg["overlay_fallback"] = not self.cfg.get("overlay_fallback", False)
                save_config(self.cfg)
            elif cmd == ID_TOGGLE_AUTOSTART:
                set_autostart(not is_autostart_enabled())
            elif cmd == ID_LANG_AUTO:
                self.cfg["language"] = "auto"
                save_config(self.cfg)
            elif cmd == ID_LANG_ZH:
                self.cfg["language"] = "zh"
                save_config(self.cfg)
            elif cmd == ID_LANG_EN:
                self.cfg["language"] = "en"
                save_config(self.cfg)
            elif ID_IDLE_BASE < cmd < ID_IDLE_BASE + 120:
                self.cfg["idle_minutes"] = cmd - ID_IDLE_BASE
                save_config(self.cfg)
            elif cmd == ID_EXIT:
                self.stop_event.set()
                user32.PostQuitMessage(0)
                return
        self._update_tray_ui()

    def _wndproc(self, hwnd, msg, wparam, lparam):
        if msg == self.wm_taskbar_created:
            self._add_tray()
            return 0
        if msg == WM_APP_OVERLAY:
            self._apply_overlay_ui(bool(wparam))
            return 0
        if msg == WM_APP_TRAY_UPDATE:
            self._update_tray_ui()
            return 0
        if msg == WM_TRAY:
            ev = lparam & 0xFFFF
            if ev in (WM_RBUTTONUP, WM_CONTEXTMENU, WM_LBUTTONUP):
                self._show_menu()
            return 0
        if msg == WM_POWERBROADCAST and wparam == PBT_APMRESUMEAUTOMATIC:
            with self.lock:
                self.dim_now_at = 0.0
            return 1
        if msg == WM_DESTROY:
            self.stop_event.set()
            user32.PostQuitMessage(0)
            return 0
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    def _worker_loop(self):
        ctl = BrightnessController()
        self.hw_supported = ctl.supported
        if not self.hw_supported and not self.cfg.get("overlay_fallback", False):
            self.cfg["overlay_fallback"] = True
            save_config(self.cfg)

        cur0 = ctl.get() if self.hw_supported else None
        if cur0 is not None and cur0 > 0:
            self.saved_brightness = cur0
            self.cfg["saved_brightness"] = cur0
            save_config(self.cfg)
        elif cur0 == 0:
            self.dimmed = True

        last_wall = time.time()
        last_awake_refresh = 0.0
        last_media_time = 0.0
        audio_hits = []
        awake_applied = None

        log(
            f"DarkAwake v{__version__} started (PID={os.getpid()}), "
            f"hw_wmi={self.hw_supported}, monitors={user32.GetSystemMetrics(SM_CMONITORS)}, init_b={cur0}"
        )

        def need_overlay():
            return (
                bool(self.cfg.get("overlay_fallback", False))
                or (not self.hw_supported)
                or (user32.GetSystemMetrics(SM_CMONITORS) > 1)
            )

        def apply_dim(reason):
            if self.hw_supported:
                cur = ctl.get()
                if cur is not None and cur > 0:
                    self.saved_brightness = cur
                    self.cfg["saved_brightness"] = cur
                    save_config(self.cfg)
                ctl.set(0)
            use_ov = need_overlay()
            if use_ov:
                self._post_overlay(True)
            self.dimmed = True
            self._post_tray_update()
            log(f"Dimmed ({reason}): saved={self.saved_brightness} -> 0 (overlay={use_ov})")

        def apply_wake(reason):
            self._post_overlay(False)
            if self.hw_supported:
                cur = ctl.get()
                if cur == 0:
                    ctl.set(self.saved_brightness)
            self.dimmed = False
            audio_hits.clear()
            self._post_tray_update()
            log(f"Woke ({reason}): restored -> {self.saved_brightness}")

        try:
            while not self.stop_event.is_set():
                now_wall = time.time()

                if self.paused and self.pause_until > 0 and now_wall >= self.pause_until:
                    with self.lock:
                        self.paused = False
                        self.pause_until = 0.0
                    self._post_tray_update()

                want_awake = (not self.paused) and bool(self.cfg.get("keep_awake", True))
                if want_awake != awake_applied or (want_awake and (now_wall - last_awake_refresh) >= 30.0):
                    set_keep_awake(want_awake)
                    awake_applied = want_awake
                    last_awake_refresh = now_wall

                if self.dimmed and (now_wall - last_wall) > 15.0:
                    apply_wake("system_resume")
                last_wall = now_wall

                if self.paused:
                    if self.dimmed:
                        apply_wake("paused")
                    self.stop_event.wait(0.8)
                    continue

                idle = get_idle_seconds()

                if not self.dimmed and self.dim_now_at > 0 and now_wall >= self.dim_now_at:
                    with self.lock:
                        self.dim_now_at = 0.0
                    if idle >= 1.2:
                        apply_dim("manual_test")
                        self.stop_event.wait(0.25)
                        continue

                if not self.dimmed:
                    idle_limit = float(self.cfg.get("idle_minutes", 3)) * 60.0
                    if self.cfg.get("audio_guard", True):
                        peak = get_max_active_render_peak()
                        if peak > float(self.cfg.get("audio_threshold", 0.0005)):
                            audio_hits.append(now_wall)
                        audio_hits = [t for t in audio_hits if now_wall - t <= 5.0]
                        if len(audio_hits) >= int(self.cfg.get("audio_sustain_hits", 3)):
                            last_media_time = now_wall
                    effective_idle = (
                        min(idle, now_wall - last_media_time)
                        if (self.cfg.get("audio_guard", True) and last_media_time > 0)
                        else idle
                    )
                    if effective_idle >= idle_limit:
                        cur = ctl.get() if self.hw_supported else 1
                        if (not self.hw_supported) or (cur is not None and cur > 0):
                            apply_dim(f"idle_{effective_idle:.0f}s")
                    self.stop_event.wait(0.8)
                else:
                    if idle < 1.2:
                        apply_wake(f"input_idle_{idle:.2f}s")
                    self.stop_event.wait(0.12)
        finally:
            if self.dimmed:
                apply_wake("app_exit")
            set_keep_awake(False)
            log("DarkAwake exited cleanly.")

    def run(self):
        self._create_windows()
        self._add_tray()
        worker = threading.Thread(target=self._worker_loop, daemon=True)
        worker.start()

        msg = wt.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))

        self.stop_event.set()
        worker.join(timeout=2.0)
        self._apply_overlay_ui(False)
        self._remove_tray()
        for h in self.icons.values():
            if h:
                user32.DestroyIcon(h)


def main():
    enable_dpi_awareness()
    mutex = acquire_single_instance()
    if mutex is None:
        sys.exit(0)
    app = DarkAwakeApp()
    app.run()


if __name__ == "__main__":
    main()

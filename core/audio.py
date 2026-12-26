import ctypes
import uuid

ole32 = ctypes.oledll.ole32


class GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", ctypes.c_uint32),
        ("Data2", ctypes.c_uint16),
        ("Data3", ctypes.c_uint16),
        ("Data4", ctypes.c_ubyte * 8),
    ]

    @classmethod
    def from_str(cls, s):
        g = cls()
        ctypes.memmove(ctypes.byref(g), uuid.UUID(s).bytes_le, 16)
        return g


CLSID_MMDeviceEnumerator = GUID.from_str("{BCDE0395-E52F-467C-8E3D-C4579291692E}")
IID_IMMDeviceEnumerator = GUID.from_str("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
IID_IAudioMeterInfo = GUID.from_str("{C02216F6-8C67-4B5B-9D00-D008E73E0064}")

W_RELEASE = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)
W_ENUM_ENDPOINTS = ctypes.WINFUNCTYPE(
    ctypes.c_long, ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)
)
W_GET_COUNT = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint))
W_ITEM = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p))
W_ACTIVATE = ctypes.WINFUNCTYPE(
    ctypes.c_long,
    ctypes.c_void_p,
    ctypes.POINTER(GUID),
    ctypes.c_uint,
    ctypes.c_void_p,
    ctypes.POINTER(ctypes.c_void_p),
)
W_GET_PEAK = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(ctypes.c_float))


def _vt(ptr, idx):
    return ctypes.cast(ctypes.cast(ptr, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))[idx]


def _release(ptr):
    if ptr and ptr.value:
        try:
            W_RELEASE(_vt(ptr, 2))(ptr)
        except Exception:
            pass


def get_max_active_render_peak():
    """Return max real-time audio output peak across all active render devices (speakers, wired, Bluetooth)."""
    enum_p = ctypes.c_void_p()
    coll_p = ctypes.c_void_p()
    max_peak = 0.0
    try:
        hr = ole32.CoCreateInstance(
            ctypes.byref(CLSID_MMDeviceEnumerator),
            None,
            23,  # CLSCTX_ALL
            ctypes.byref(IID_IMMDeviceEnumerator),
            ctypes.byref(enum_p),
        )
        if hr != 0 or not enum_p.value:
            return 0.0
        # EnumAudioEndpoints(eRender=0, DEVICE_STATE_ACTIVE=1)
        hr = W_ENUM_ENDPOINTS(_vt(enum_p, 3))(enum_p, 0, 1, ctypes.byref(coll_p))
        if hr != 0 or not coll_p.value:
            return 0.0
        cnt = ctypes.c_uint(0)
        if W_GET_COUNT(_vt(coll_p, 3))(coll_p, ctypes.byref(cnt)) != 0:
            return 0.0
        for i in range(cnt.value):
            dev_p = ctypes.c_void_p()
            meter_p = ctypes.c_void_p()
            try:
                if W_ITEM(_vt(coll_p, 4))(coll_p, i, ctypes.byref(dev_p)) != 0 or not dev_p.value:
                    continue
                if (
                    W_ACTIVATE(_vt(dev_p, 3))(
                        dev_p, ctypes.byref(IID_IAudioMeterInfo), 23, None, ctypes.byref(meter_p)
                    )
                    != 0
                    or not meter_p.value
                ):
                    continue
                peak = ctypes.c_float(0.0)
                if W_GET_PEAK(_vt(meter_p, 3))(meter_p, ctypes.byref(peak)) == 0:
                    if peak.value > max_peak:
                        max_peak = peak.value
            finally:
                _release(meter_p)
                _release(dev_p)
    except Exception:
        return 0.0
    finally:
        _release(coll_p)
        _release(enum_p)
    return max_peak

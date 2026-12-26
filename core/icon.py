import ctypes
import math
import struct
import zlib

user32 = ctypes.windll.user32
user32.CreateIconFromResourceEx.argtypes = [
    ctypes.c_void_p,
    ctypes.c_uint32,
    ctypes.c_int,
    ctypes.c_uint32,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_uint32,
]
user32.CreateIconFromResourceEx.restype = ctypes.c_void_p


def _make_png(width, height, rgba_bytes):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)
        raw.extend(rgba_bytes[y * stride : (y + 1) * stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )


def _render_crescent_rgba(size, bg_rgb, fg_rgb, mode="active"):
    buf = bytearray(size * size * 4)
    cx = (size - 1) / 2.0
    cy = (size - 1) / 2.0
    outer_r = size * 0.45

    for y in range(size):
        for x in range(size):
            dx = x - cx
            dy = y - cy
            d = math.hypot(dx, dy)
            # Soft antialiased circle background
            bg_a = max(0.0, min(1.0, (outer_r - d) * 1.4 + 0.5))
            if bg_a <= 0.0:
                continue

            r, g, b = bg_rgb
            a = bg_a

            if mode == "paused":
                # Two crisp vertical pause bars
                in_left = (-size * 0.17 <= dx <= -size * 0.05) and (abs(dy) <= size * 0.20)
                in_right = (size * 0.05 <= dx <= size * 0.17) and (abs(dy) <= size * 0.20)
                if in_left or in_right:
                    r, g, b = fg_rgb
            else:
                # Crescent moon + tiny star dot
                d_moon = math.hypot(dx + size * 0.03, dy)
                d_cut = math.hypot(dx - size * 0.11, dy + size * 0.07)
                in_moon = (d_moon <= size * 0.27) and (d_cut >= size * 0.22)
                d_star = math.hypot(dx - size * 0.16, dy + size * 0.14)
                in_star = d_star <= size * 0.065
                if in_moon or in_star:
                    r, g, b = fg_rgb

            idx = (y * size + x) * 4
            buf[idx] = r
            buf[idx + 1] = g
            buf[idx + 2] = b
            buf[idx + 3] = int(round(a * 255))
    return bytes(buf)


def build_ico_bytes(mode="active", size=64):
    palettes = {
        "active": ((24, 34, 56), (255, 204, 77)),   # deep midnight blue + warm gold crescent
        "dimmed": ((15, 23, 42), (125, 211, 252)),  # dark slate + soft sky-blue moon
        "paused": ((71, 85, 105), (226, 232, 240)), # muted slate + light grey pause bars
    }
    bg, fg = palettes.get(mode, palettes["active"])
    png = _make_png(size, size, _render_crescent_rgba(size, bg, fg, mode=mode))
    # Standard ICO container wrapping PNG
    header = struct.pack("<HHH", 0, 1, 1)
    dim = 0 if size >= 256 else size
    entry = struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(png), 6 + 16)
    return header + entry + png


def create_tray_hicon(mode="active", size=32):
    palettes = {
        "active": ((24, 34, 56), (255, 204, 77)),
        "dimmed": ((15, 23, 42), (125, 211, 252)),
        "paused": ((71, 85, 105), (226, 232, 240)),
    }
    bg, fg = palettes.get(mode, palettes["active"])
    png = _make_png(size, size, _render_crescent_rgba(size, bg, fg, mode=mode))
    buf = ctypes.create_string_buffer(png)
    return user32.CreateIconFromResourceEx(buf, len(png), 1, 0x00030000, size, size, 0)

"""Desktop pets of Lil Lil, Deejay, and D.

They walk along the top of the taskbar, follow the cursor, and react when
you type. A keypress only tells them to move. Nothing you type is saved.

Right-click a cat, or the cat icon in the system tray, to pause or quit.
Start one cat with: pythonw cats.py "Lil Lil"   (or "Deejay" or "D")
Drag a cat to move it. Click for a pat. Double-click to tuck them in.
"""

from __future__ import annotations

import ctypes
import math
import random
import sys
import time
import traceback
from ctypes import wintypes
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

def _resource_root() -> Path:
    """Pictures live next to the script, or inside the packaged executable."""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    return Path(__file__).resolve().parent


def _runtime_root() -> Path:
    """The log sits beside the executable, where it can be written."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


ROOT = _runtime_root()
ASSETS = _resource_root() / "assets"
LOG_PATH = ROOT / "cats.log"

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
kernel32 = ctypes.windll.kernel32
shell32 = ctypes.windll.shell32

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        user32.SetProcessDPIAware()
    except Exception:
        pass

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)

WM_DESTROY = 0x0002
WM_TIMER = 0x0113
WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_LBUTTONDBLCLK = 0x0203
WM_RBUTTONUP = 0x0205
WM_KEYDOWN = 0x0100
WM_SYSKEYDOWN = 0x0104
WM_MOUSEACTIVATE = 0x0021
WM_NULL = 0x0000
WM_TRAY = 0x8001
WM_OPEN_CATS = 0x8002
MA_NOACTIVATE = 3
CS_DBLCLKS = 0x0008
WS_POPUP = 0x80000000
WS_EX_LAYERED = 0x00080000
WS_EX_TOPMOST = 0x00000008
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
SW_SHOWNOACTIVATE = 4
SWP_NOACTIVATE = 0x0010
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
HWND_TOPMOST = -1
HWND_NOTOPMOST = -2
ULW_ALPHA = 0x00000002
AC_SRC_OVER = 0
AC_SRC_ALPHA = 1
WH_KEYBOARD_LL = 13
MF_STRING = 0x0000
MF_GRAYED = 0x0001
MF_CHECKED = 0x0008
MF_POPUP = 0x0010
MF_SEPARATOR = 0x0800
TPM_RETURNCMD = 0x0100
TPM_NONOTIFY = 0x0080
TPM_RIGHTBUTTON = 0x0002
NIM_ADD = 0x00000000
NIM_MODIFY = 0x00000001
NIM_DELETE = 0x00000002
NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004
IDI_APPLICATION = 32512
IDC_HAND = 32649
MONITOR_DEFAULTTONEAREST = 2
DIB_RGB_COLORS = 0
BI_RGB = 0
RGN_OR = 2
ERROR_ALREADY_EXISTS = 183
ERROR_CLASS_ALREADY_EXISTS = 1410
IGNORE_VK = {0x10, 0x11, 0x12, 0x14, 0x5B, 0x5C, 0x90, 0x91, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5}

CLASS_NAME = "CatPetSprite"
CAT_BITS = {"Lil Lil": 1, "D": 2, "Deejay": 4}
CAT_ALIASES = {
    "lil": "Lil Lil",
    "lil lil": "Lil Lil",
    "lillil": "Lil Lil",
    "d": "D",
    "deejay": "Deejay",
    "dj": "Deejay",
}
CAT_SPOTS = {
    "Lil Lil": (0.22, 0.4),
    "D": (0.5, 0.72),
    "Deejay": (0.76, 0.28),
}


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class SIZE(ctypes.Structure):
    _fields_ = [("cx", ctypes.c_long), ("cy", ctypes.c_long)]


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


class MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", RECT),
        ("rcWork", RECT),
        ("dwFlags", wintypes.DWORD),
    ]


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [
        ("BlendOp", ctypes.c_ubyte),
        ("BlendFlags", ctypes.c_ubyte),
        ("SourceConstantAlpha", ctypes.c_ubyte),
        ("AlphaFormat", ctypes.c_ubyte),
    ]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", ctypes.c_long),
        ("biHeight", ctypes.c_long),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", ctypes.c_long),
        ("biYPelsPerMeter", ctypes.c_long),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
    ]


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", wintypes.DWORD),
        ("scanCode", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("hWnd", wintypes.HWND),
        ("uID", wintypes.UINT),
        ("uFlags", wintypes.UINT),
        ("uCallbackMessage", wintypes.UINT),
        ("hIcon", wintypes.HICON),
        ("szTip", ctypes.c_wchar * 128),
    ]


def _bind():
    user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.DefWindowProcW.restype = LRESULT
    user32.CreateWindowExW.argtypes = [
        wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
        ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID,
    ]
    user32.CreateWindowExW.restype = wintypes.HWND
    user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
    user32.RegisterClassW.restype = wintypes.ATOM
    user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
    user32.GetMessageW.restype = ctypes.c_int
    user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
    user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
    user32.DispatchMessageW.restype = LRESULT
    user32.PostQuitMessage.argtypes = [ctypes.c_int]
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.ShowWindow.restype = wintypes.BOOL
    user32.SetWindowPos.argtypes = [
        wintypes.HWND, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, ctypes.c_int, wintypes.UINT,
    ]
    user32.SetWindowPos.restype = wintypes.BOOL
    user32.DestroyWindow.argtypes = [wintypes.HWND]
    user32.UpdateLayeredWindow.argtypes = [
        wintypes.HWND, wintypes.HDC, ctypes.POINTER(POINT), ctypes.POINTER(SIZE),
        wintypes.HDC, ctypes.POINTER(POINT), wintypes.DWORD,
        ctypes.POINTER(BLENDFUNCTION), wintypes.DWORD,
    ]
    user32.UpdateLayeredWindow.restype = wintypes.BOOL
    user32.GetDC.argtypes = [wintypes.HWND]
    user32.GetDC.restype = wintypes.HDC
    user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
    user32.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
    user32.GetCursorPos.restype = wintypes.BOOL
    user32.SetCapture.argtypes = [wintypes.HWND]
    user32.SetCapture.restype = wintypes.HWND
    user32.ReleaseCapture.restype = wintypes.BOOL
    user32.SetTimer.argtypes = [wintypes.HWND, ctypes.c_size_t, wintypes.UINT, ctypes.c_void_p]
    user32.SetTimer.restype = ctypes.c_size_t
    user32.LoadCursorW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR]
    user32.LoadCursorW.restype = wintypes.HANDLE
    user32.LoadIconW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR]
    user32.LoadIconW.restype = wintypes.HICON
    user32.MonitorFromPoint.argtypes = [POINT, wintypes.DWORD]
    user32.MonitorFromPoint.restype = wintypes.HMONITOR
    user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(MONITORINFO)]
    user32.GetMonitorInfoW.restype = wintypes.BOOL
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.SetForegroundWindow.restype = wintypes.BOOL
    user32.CreatePopupMenu.restype = wintypes.HMENU
    user32.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
    user32.AppendMenuW.restype = wintypes.BOOL
    user32.TrackPopupMenu.argtypes = [
        wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, wintypes.HWND, ctypes.c_void_p,
    ]
    user32.TrackPopupMenu.restype = wintypes.UINT
    user32.DestroyMenu.argtypes = [wintypes.HMENU]
    user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.MessageBoxW.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT]
    user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
    user32.SetWindowsHookExW.restype = wintypes.HHOOK
    user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
    user32.CallNextHookEx.restype = LRESULT
    user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
    user32.SetWindowRgn.argtypes = [wintypes.HWND, wintypes.HRGN, wintypes.BOOL]
    user32.SetWindowRgn.restype = ctypes.c_int
    gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
    gdi32.CreateCompatibleDC.restype = wintypes.HDC
    gdi32.CreateDIBSection.argtypes = [
        wintypes.HDC, ctypes.POINTER(BITMAPINFO), wintypes.UINT,
        ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD,
    ]
    gdi32.CreateDIBSection.restype = wintypes.HBITMAP
    gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
    gdi32.SelectObject.restype = wintypes.HGDIOBJ
    gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
    gdi32.DeleteDC.argtypes = [wintypes.HDC]
    gdi32.CreateRectRgn.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    gdi32.CreateRectRgn.restype = wintypes.HRGN
    gdi32.CombineRgn.argtypes = [wintypes.HRGN, wintypes.HRGN, wintypes.HRGN, ctypes.c_int]
    gdi32.CombineRgn.restype = ctypes.c_int
    kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
    kernel32.GetModuleHandleW.restype = wintypes.HINSTANCE
    kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    kernel32.CreateMutexW.restype = wintypes.HANDLE
    kernel32.GetLastError.restype = wintypes.DWORD
    shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]
    shell32.Shell_NotifyIconW.restype = wintypes.BOOL


_bind()


def log(text: str) -> None:
    try:
        with LOG_PATH.open("a", encoding="utf-8") as handle:
            handle.write(text.rstrip() + "\n")
    except Exception:
        pass


def cursor_pos() -> tuple[int, int]:
    pt = POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y


def work_area_at(x: int, y: int) -> tuple[int, int, int, int]:
    info = MONITORINFO()
    info.cbSize = ctypes.sizeof(MONITORINFO)
    monitor = user32.MonitorFromPoint(POINT(int(x), int(y)), MONITOR_DEFAULTTONEAREST)
    if monitor and user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
        box = info.rcWork
        return box.left, box.top, box.right, box.bottom
    return 0, 0, user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)


def split_lparam(value: int) -> tuple[int, int]:
    raw = int(value) & 0xFFFFFFFF
    x = ctypes.c_short(raw & 0xFFFF).value
    y = ctypes.c_short((raw >> 16) & 0xFFFF).value
    return x, y


def scale_to_height(image: Image.Image, height: int) -> Image.Image:
    width = max(1, round(image.width * height / image.height))
    return image.resize((width, height), Image.Resampling.LANCZOS)


def step_variant(image: Image.Image, shift: int) -> Image.Image:
    width, height = image.size
    frame = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    cut = int(height * 0.62)
    top = image.crop((0, 0, width, cut))
    lower = image.crop((0, cut, width, height))
    frame.alpha_composite(top, (0, 0))
    frame.alpha_composite(lower, (shift, cut))
    return frame


def align_frames(frames: list[Image.Image]) -> list[Image.Image]:
    # Keep the chest still between walk frames so the legs move and the body does not slide.
    anchors = []
    for frame in frames:
        alpha = np.asarray(frame)[:, :, 3]
        band = alpha[: max(1, int(alpha.shape[0] * 0.62))]
        cols = band.sum(axis=0).astype(np.float64)
        total = float(cols.sum())
        if total <= 0:
            anchors.append(frame.width / 2)
        else:
            anchors.append(float((np.arange(frame.width) * cols).sum() / total))
    left_pad = max(anchors)
    right_pad = max(frame.width - anchor for frame, anchor in zip(frames, anchors))
    width = max(1, int(math.ceil(left_pad + right_pad)))
    height = max(frame.height for frame in frames)
    aligned = []
    for frame, anchor in zip(frames, anchors):
        canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        canvas.alpha_composite(frame, (int(round(left_pad - anchor)), height - frame.height))
        aligned.append(canvas)
    return aligned


def cut_bop_paw(frame: Image.Image) -> Image.Image | None:
    """The front paw from a left-facing walk frame, used as a swat."""
    try:
        from scipy import ndimage
    except ImportError:
        return None

    arr = np.array(frame)
    alpha = arr[:, :, 3]
    height, width = alpha.shape
    y0 = int(height * 0.78)
    region = np.zeros_like(alpha, dtype=bool)
    region[y0:, : int(width * 0.42)] = alpha[y0:, : int(width * 0.42)] > 50
    labeled, count = ndimage.label(region)
    best = None
    best_x = width
    for index in range(1, count + 1):
        xs = np.where(labeled == index)[1]
        if len(xs) > 40 and int(xs.min()) < best_x:
            best = index
            best_x = int(xs.min())
    if best is None:
        return None
    ys, xs = np.where(labeled == best)
    x0, x1 = max(0, int(xs.min()) - 1), min(width, int(xs.max()) + 2)
    yy0, yy1 = max(0, int(ys.min()) - 1), min(height, int(ys.max()) + 2)
    foot = Image.fromarray(arr[yy0:yy1, x0:x1])
    return foot.resize(
        (max(1, int(foot.width * 0.92)), max(1, int(foot.height * 0.92))),
        Image.Resampling.LANCZOS,
    )


def cut_foreleg(frame: Image.Image):
    """The near front leg of a left-facing sit, hinged at the shoulder."""
    arr = np.array(frame.convert("RGBA"))
    height, width = arr.shape[:2]
    alpha = arr[:, :, 3]
    x0, x1 = int(width * 0.16), int(width * 0.42)
    hinge = int(height * 0.72)
    erase_from = int(height * 0.93)
    mask = np.zeros((height, width), np.float32)
    mask[hinge:, x0:x1] = (alpha[hinge:, x0:x1] > 35).astype(np.float32)
    feather = max(8, int(height * 0.07))
    for step in range(feather):
        row = hinge + step
        if row < height:
            mask[row, :] *= step / feather
    soft = np.array(
        Image.fromarray((np.clip(mask, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))
    ).astype(np.float32) / 255.0
    ys, xs = np.where(soft > 0.08)
    if len(xs) < 30:
        return None
    piece = arr.copy()
    piece[:, :, 3] = (piece[:, :, 3].astype(np.float32) * soft).astype(np.uint8)
    cx0, cx1 = int(xs.min()), int(xs.max()) + 1
    cy0, cy1 = int(ys.min()), int(ys.max()) + 1
    crop = Image.fromarray(piece[cy0:cy1, cx0:cx1])
    pivot = (crop.width // 2, min(8, max(2, crop.height // 8)))
    erase = soft.copy()
    erase[:erase_from, :] = 0
    body = arr.copy()
    body[:, :, 3] = (body[:, :, 3].astype(np.float32) * (1 - np.clip(erase, 0, 1) * 0.9)).astype(np.uint8)
    return crop, (cx0, cy0), pivot, Image.fromarray(body)


def spin_about(image: Image.Image, angle: float, pivot: tuple[int, int]) -> tuple[Image.Image, tuple[int, int]]:
    diag = int(math.hypot(image.width, image.height)) + 8
    canvas = Image.new("RGBA", (diag * 2, diag * 2), (0, 0, 0, 0))
    canvas.alpha_composite(image, (diag - pivot[0], diag - pivot[1]))
    spun = canvas.rotate(angle, resample=Image.Resampling.BICUBIC, center=(diag, diag))
    bbox = spun.getbbox()
    if bbox is None:
        return image, pivot
    return spun.crop(bbox), (diag - bbox[0], diag - bbox[1])


def load_pose(files: list[str], height: int, step: bool = False) -> list[Image.Image]:
    frames = []
    for name in files:
        image = Image.open(ASSETS / name).convert("RGBA")
        frames.append(scale_to_height(image, height))
    if step and len(frames) == 1:
        frames = [frames[0], step_variant(frames[0], 4), frames[0], step_variant(frames[0], -4)]
    return align_frames(frames)


COSTUMES: dict[str, Image.Image] = {}
COSTUME_NAMES = ("none", "halloween", "christmas")


def load_costumes() -> None:
    global COSTUMES
    if COSTUMES:
        return
    folder = ASSETS / "costumes"
    loaded: dict[str, Image.Image] = {}
    for key in ("wing", "hat", "hat-bell", "bells"):
        path = folder / f"{key}.png"
        if path.exists():
            loaded[key] = Image.open(path).convert("RGBA")
    COSTUMES = loaded


def _landmarks(image: Image.Image, name: str) -> tuple[int, int, int, int, int, int, int, int, tuple[int, int] | None] | None:
    arr = np.asarray(image)
    alpha = arr[:, :, 3]
    ys, xs = np.where(alpha > 80)
    if len(xs) == 0:
        return None
    left, top = int(xs.min()), int(ys.min())
    width = max(1, int(xs.max()) - left + 1)
    height = max(1, int(ys.max()) - top + 1)
    side = (xs >= left) & (xs <= left + int(width * 0.42))
    if not np.any(side):
        side = np.ones(len(xs), dtype=bool)
    ear_at = np.where(side)[0][np.argmin(ys[side])]
    ear_x, ear_y = int(xs[ear_at]), int(ys[ear_at])
    nose_at = int(np.argmin(xs))
    nose_x, nose_y = int(xs[nose_at]), int(ys[nose_at])
    red, green, blue = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    if name == "Lil Lil":
        collar_mask = (alpha > 80) & (blue > 70) & (blue > red + 15) & (blue > green + 10)
    elif name == "D":
        collar_mask = (alpha > 80) & (green > 80) & (green > red + 25) & (green > blue + 20)
    else:
        collar_mask = None
    collar = None
    if collar_mask is not None and collar_mask.any():
        cy, cx = np.where(collar_mask)
        point = (int(np.median(cx)), int(np.median(cy)))
        if point[0] < left + width * 0.5:
            collar = point
    return left, top, width, height, ear_x, ear_y, nose_x, nose_y, collar


def _fit_piece(piece: Image.Image, height: int) -> Image.Image:
    height = max(8, int(height))
    scale = height / max(1, piece.height)
    return piece.resize((max(1, int(piece.width * scale)), height), Image.Resampling.LANCZOS)


def _stamp(base: Image.Image, piece: Image.Image, x: int, y: int) -> Image.Image:
    x, y = int(x), int(y)
    left = min(0, x)
    top = min(0, y)
    right = max(base.width, x + piece.width)
    bottom = max(base.height, y + piece.height)
    if left == 0 and top == 0 and right == base.width and bottom == base.height:
        canvas = base.copy()
    else:
        canvas = Image.new("RGBA", (right - left, bottom - top), (0, 0, 0, 0))
        canvas.alpha_composite(base, (-left, -top))
    canvas.alpha_composite(piece, (x - left, y - top))
    return canvas


def dress_sprite(image: Image.Image, costume: str, name: str, pose: str) -> Image.Image:
    if costume not in ("halloween", "christmas") or not COSTUMES:
        return image
    marks = _landmarks(image, name)
    if marks is None:
        return image
    _left, _top, width, height, ear_x, ear_y, nose_x, nose_y, collar = marks
    sleeping = pose == "sleep"
    head_x = nose_x if sleeping else ear_x
    head_y = nose_y if sleeping else ear_y
    out = image
    if costume == "halloween" and "wing" in COSTUMES and not sleeping:
        wing = _fit_piece(COSTUMES["wing"], int(height * 0.34))
        anchor_x = int(wing.width * 0.12)
        anchor_y = int(wing.height * 0.86)
        shoulder_x = head_x + int(width * 0.18)
        shoulder_y = head_y + int(height * 0.22)
        out = _stamp(out, wing, shoulder_x - anchor_x, shoulder_y - anchor_y)
    elif costume == "christmas":
        hat_key = "hat-bell" if name == "Deejay" else "hat"
        if hat_key in COSTUMES:
            hat = _fit_piece(COSTUMES[hat_key], int(height * (0.22 if sleeping else 0.20)))
            if sleeping:
                cuff = head_y + int(height * 0.04)
                center_x = head_x + int(width * 0.16)
            else:
                # Ear tip is head_y. The cuff sits on the skull, over the base of the ears.
                cuff = head_y + int(height * 0.20)
                center_x = head_x + int(width * 0.06)
            out = _stamp(out, hat, center_x - hat.width // 2, cuff - hat.height)
        if name != "Deejay" and "bells" in COSTUMES:
            bells = _fit_piece(COSTUMES["bells"], int(height * 0.09))
            near_collar = (
                collar is not None
                and collar[1] > ear_y + height * 0.12
                and abs(collar[0] - ear_x) < width * 0.30
            )
            if near_collar and collar is not None:
                bell_x = collar[0] - bells.width // 4
                bell_y = collar[1] + int(height * 0.04)
            else:
                bell_x = head_x + int(width * 0.08)
                bell_y = head_y + int(height * 0.22)
            out = _stamp(out, bells, bell_x, bell_y)
    return out


def load_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    filename = "segoeuib.ttf" if bold else "segoeui.ttf"
    try:
        return ImageFont.truetype(str(Path(r"C:\Windows\Fonts") / filename), size)
    except Exception:
        return ImageFont.load_default()


FONT = load_font(16, bold=True)
FONT_SMALL = load_font(15, bold=True)


class LayeredWindow:
    def __init__(self, hwnd: int):
        self.hwnd = hwnd
        self.hdc = None
        self.bmp = None
        self.old = None
        self.bits = None
        self.size = (0, 0)

    def close(self) -> None:
        if self.hdc and self.old:
            gdi32.SelectObject(self.hdc, self.old)
        if self.bmp:
            gdi32.DeleteObject(self.bmp)
        if self.hdc:
            gdi32.DeleteDC(self.hdc)
        self.hdc = None
        self.bmp = None

    def _alloc(self, width: int, height: int) -> None:
        if self.bmp and self.old:
            gdi32.SelectObject(self.hdc, self.old)
            gdi32.DeleteObject(self.bmp)
            self.bmp = None
        header = BITMAPINFO()
        header.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        header.bmiHeader.biWidth = width
        header.bmiHeader.biHeight = -height
        header.bmiHeader.biPlanes = 1
        header.bmiHeader.biBitCount = 32
        header.bmiHeader.biCompression = BI_RGB
        bits = ctypes.c_void_p()
        screen = user32.GetDC(None)
        try:
            if not self.hdc:
                self.hdc = gdi32.CreateCompatibleDC(screen)
            self.bmp = gdi32.CreateDIBSection(screen, ctypes.byref(header), DIB_RGB_COLORS, ctypes.byref(bits), None, 0)
        finally:
            user32.ReleaseDC(None, screen)
        if not self.bmp or not bits.value:
            raise RuntimeError(f"CreateDIBSection failed ({kernel32.GetLastError()})")
        self.old = gdi32.SelectObject(self.hdc, self.bmp)
        self.bits = bits.value
        self.size = (width, height)

    def present(self, image: Image.Image, left: int, top: int) -> None:
        width, height = image.size
        if self.size != (width, height):
            self._alloc(width, height)
        array = np.asarray(image)
        alpha = array[:, :, 3:4].astype(np.uint16)
        rgb = (array[:, :, :3].astype(np.uint16) * alpha + 127) // 255
        bgra = np.empty((height, width, 4), dtype=np.uint8)
        bgra[:, :, 0] = rgb[:, :, 2]
        bgra[:, :, 1] = rgb[:, :, 1]
        bgra[:, :, 2] = rgb[:, :, 0]
        bgra[:, :, 3] = array[:, :, 3]
        ctypes.memmove(self.bits, bgra.tobytes(), width * height * 4)
        origin = POINT(0, 0)
        size = SIZE(width, height)
        pos = POINT(int(left), int(top))
        blend = BLENDFUNCTION(AC_SRC_OVER, 0, 255, AC_SRC_ALPHA)
        screen = user32.GetDC(None)
        try:
            ok = user32.UpdateLayeredWindow(
                self.hwnd, screen, ctypes.byref(pos), ctypes.byref(size),
                self.hdc, ctypes.byref(origin), 0, ctypes.byref(blend), ULW_ALPHA,
            )
        finally:
            user32.ReleaseDC(None, screen)
        if not ok:
            log(f"UpdateLayeredWindow failed ({kernel32.GetLastError()})")


class Cat:
    def __init__(self, spec: dict, x: float, y: float, left: int, top: int, right: int, bottom: int):
        self.name = spec["name"]
        self.speed = spec["speed"]
        self.curiosity = spec["curiosity"]
        self.chase = spec["chase"]
        self.zoomies = spec["zoomies"]
        self.play = spec["play"]
        self.nap_after = spec["nap_after"]
        self.native_dir = spec["native_dir"]
        self.poses = spec["poses"]
        self.hwnd = 0
        self.window: LayeredWindow | None = None
        self.x = float(x)
        self.y = float(y)
        self.vx = 0.0
        self.vy = 0.0
        self.dir = self.native_dir
        self.min_x = left
        self.max_x = right
        self.min_y = top
        self.max_y = bottom
        self.state = "walk"
        self.target = x
        self.pose = "move"
        self.frame = 0
        self.frame_at = 0.0
        self.lift = 0.0
        self.bob_phase = random.random() * math.tau
        self.idle_for = 0.0
        self.awake_for = 0.0
        self.state_left = 0.0
        self.sprint_until = 0.0
        self.play_until = 0.0
        self.squash = 1.0
        self.dragging = False
        self.press_screen_x = 0
        self.press_cat_x = 0.0
        self.press_moved = False
        self.ignore_release = False
        self.bubble = ""
        self.bubble_until = 0.0
        self.hearts: list[dict] = []
        self.notes: list[dict] = []
        self.hover = False
        self.pounce_a = float(x)
        self.pounce_b = float(x)
        self.pounce_ay = float(y)
        self.pounce_by = float(y)
        self.pounce_t = 0.0
        self.stride = 0.0
        self.friend: Cat | None = None
        self.bop_role = ""
        self.bop_t = 0.0
        self.bop_left = 0
        self.bop_struck = False
        self.bop_side = 1
        self.bop_until = 0.0
        self.tilt = 0.0
        self.reach = 0.0
        self.paw_swing = 0.0
        self.held_sleep = False
        self.turned_at = 0.0
        self.type_until = 0.0
        self.chase_until = 0.0
        self.roll = 0.0
        self.roll_t = 0.0
        self.roll_dir = self.native_dir
        self.paw = cut_bop_paw(self.poses["move"][0])
        self.bat = 0.0
        leg = cut_foreleg(self.poses["look"][0])
        if leg is None:
            self.foreleg = None
            self.foreleg_origin = (0, 0)
            self.foreleg_pivot = (0, 0)
            self.look_body = None
        else:
            self.foreleg, self.foreleg_origin, self.foreleg_pivot, self.look_body = leg
        self.press_screen_y = 0
        self.press_cat_y = float(y)
        self.signature = None
        self.image: Image.Image | None = None
        self.set_bounds(left, top, right, bottom)
        self.pick_target()

    def current_sprite(self) -> Image.Image:
        frames = self.poses[self.pose]
        image = frames[self.frame % len(frames)]
        costume = APP.costume if APP is not None else "none"
        if costume != "none":
            image = dress_sprite(image, costume, self.name, self.pose)
        if self.dir != self.native_dir:
            image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        return image

    def say(self, text: str, seconds: float = 1.5) -> None:
        self.bubble = text
        self.bubble_until = time.monotonic() + seconds

    def add_hearts(self, count: int = 3) -> None:
        for _ in range(count):
            self.hearts.append({
                "x": random.uniform(-28, 28),
                "y": random.uniform(8, 28),
                "vy": random.uniform(-36, -18),
                "life": random.uniform(0.8, 1.3),
                "max": 1.3,
            })

    def depth_scale(self) -> float:
        span = max(1.0, self.max_y - self.min_y)
        depth = (self.y - self.min_y) / span
        raw = 0.70 + 0.30 * min(1.0, max(0.0, depth))
        return round(raw * 25) / 25

    def set_bounds(self, left: int, top: int, right: int, bottom: int) -> None:
        self.min_x = left + 120
        self.max_x = max(self.min_x + 80, right - 120)
        self.min_y = top + 140
        self.max_y = max(self.min_y + 80, bottom - 4)

    def clamp_pos(self) -> None:
        self.x = min(self.max_x, max(self.min_x, self.x))
        self.y = min(self.max_y, max(self.min_y, self.y))

    def pick_target(self) -> None:
        for _ in range(6):
            self.target = random.uniform(self.min_x, self.max_x)
            self.target_y = random.uniform(self.min_y, self.max_y)
            if math.hypot(self.target - self.x, self.target_y - self.y) > 220:
                return
        self.target = self.min_x if self.x > (self.min_x + self.max_x) / 2 else self.max_x
        self.target_y = random.uniform(self.min_y, self.max_y)

    def adopt_monitor(self, x: int, y: int) -> None:
        left, top, right, bottom = work_area_at(x, y)
        self.set_bounds(left, top, right, bottom)
        self.clamp_pos()

    def wake(self) -> None:
        self.held_sleep = False
        self.state = "idle"
        self.pose = "idle"
        self.idle_for = 0.0
        self.awake_for = 0.0
        self.lift = 16
        self.squash = 0.9

    def nap(self, held: bool = False) -> None:
        if self.state == "bop" or (self.friend is not None and self.friend.state == "bop"):
            self._leave_bop()
        self.state = "nap"
        self.pose = "sleep"
        self.frame = 0
        self.lift = 0
        self.held_sleep = held
        self.state_left = random.uniform(14, 32) if self.name != "Lil Lil" else random.uniform(24, 48)
        self.notes.clear()

    def start_pounce(self, dest_x: float, dest_y: float) -> None:
        self.state = "pounce"
        self.pose = "move"
        self.pounce_a = self.x
        self.pounce_ay = self.y
        self.pounce_b = min(self.max_x, max(self.min_x, dest_x))
        self.pounce_by = min(self.max_y, max(self.min_y, dest_y))
        self.pounce_t = 0.0
        self.dir = 1 if self.pounce_b >= self.x else -1
        self.vx = 0.0
        self.vy = 0.0
        self.play_until = time.monotonic() + 1.4

    def pat(self) -> None:
        if self.state == "bop" or (self.friend is not None and self.friend.state == "bop"):
            self._leave_bop()
        if self.state == "nap":
            self.wake()
        self.state = "pet"
        self.pose = "look"
        self.state_left = 1.7
        self.squash = 0.88
        self.say(self.name, 1.8)
        self.add_hearts(4)

    def notice_typing(self, energy: float) -> None:
        now = time.monotonic()
        if self.state == "nap":
            if not self.held_sleep and energy > 1.05:
                self.wake()
                self.say(self.name, 1.2)
            return
        if now < self.type_until:
            return
        if self.state in ("pet", "bop", "pounce", "roll", "play", "chase"):
            self.type_until = now + 0.9
            return
        self.type_until = now + 1.4
        self.awake_for += 0.3
        self.lift = max(self.lift, 6)
        if self.zoomies >= 0.55 and energy > 0.9 and self.state in ("walk", "idle") and random.random() < 0.4:
            ahead = self.dir if self.dir else self.native_dir
            self.sprint_until = max(self.sprint_until, now + 1.15)
            self.state = "walk"
            self.pose = "move"
            self.target = min(self.max_x, max(self.min_x, self.x + ahead * random.uniform(240, 520)))
            self.target_y = min(self.max_y, max(self.min_y, self.y + random.uniform(-60, 80)))

    def _step_length(self) -> float:
        # Each reach lasts about a third of a second, so the paws stay with the body.
        hold = 0.28 if time.monotonic() < self.sprint_until else 0.36
        return max(18.0, self.speed * hold)

    def _advance_gait(self, pixels: float) -> None:
        self.stride += max(0.0, pixels)
        step = self._step_length()
        while self.stride >= step:
            self.stride -= step
            self.frame += 1

    def _half_size(self) -> tuple[float, float]:
        frames = self.poses.get(self.pose) or self.poses["move"]
        frame = frames[self.frame % len(frames)]
        scale = self.depth_scale()
        return frame.width * scale * 0.5, frame.height * scale * 0.88

    def _body_gap(self, other: "Cat") -> tuple[float, float, float, float, float]:
        aw, ah = self._half_size()
        bw, bh = other._half_size()
        rx = max(48.0, aw + bw)
        ry = max(48.0, ah + bh)
        dx = other.x - self.x
        dy = other.y - self.y
        dist = math.hypot(dx / rx, dy / ry)
        return dist, dx, dy, rx, ry

    def _passing(self, other: "Cat") -> bool:
        if other is self or other.dragging:
            return False
        if self.state in ("bop", "pet") or other.state == "bop":
            return False
        if self.state == "play" and self.friend is other:
            return False
        if other.state == "play" and other.friend is self:
            return False
        return True

    def _steer_goal(self, dest_x: float, dest_y: float, others: list["Cat"] | None) -> tuple[float, float]:
        if not others:
            return dest_x, dest_y
        tx = dest_x - self.x
        ty = dest_y - self.y
        tdist = math.hypot(tx, ty)
        if tdist < 40:
            return dest_x, dest_y
        fx, fy = tx / tdist, ty / tdist
        chosen = None
        nearest = 1e9
        for other in others:
            if not self._passing(other):
                continue
            gap, dx, dy, rx, ry = self._body_gap(other)
            if gap > 1.85 or gap < 0.001:
                continue
            along = dx * fx + dy * fy
            cross = abs(dx * fy - dy * fx)
            clear = max(rx, ry)
            if along < 30 or along > tdist + 40 or cross > clear * 0.92:
                continue
            if along >= nearest:
                continue
            nearest = along
            blen = math.hypot(dx, dy) or 1.0
            px, py = -dy / blen, dx / blen
            moving = other.state in ("walk", "chase", "watch", "play", "pounce")
            if moving:
                order = 1 if self.name > other.name else -1
            else:
                here = (self.x - other.x) * px + (self.y - other.y) * py
                order = 1 if here >= 0 else -1
            chosen = (
                other.x + fx * (rx * 0.25 + 50) + px * order * clear * 1.12,
                other.y + fy * (rx * 0.25 + 50) + py * order * clear * 1.12,
            )
        if chosen is None:
            return dest_x, dest_y
        return chosen

    def _separate(self, others: list["Cat"]) -> None:
        if self.state not in ("walk", "chase", "watch", "play", "pounce") or self.dragging:
            return
        for other in others:
            if not self._passing(other):
                continue
            gap, dx, dy, rx, ry = self._body_gap(other)
            if gap >= 1 or gap < 0.001:
                continue
            # Step fully outside the other cat's body, toward the side we are passing.
            blen = math.hypot(dx, dy) or 1.0
            px, py = -dy / blen, dx / blen
            moving = other.state in ("walk", "chase", "watch", "play", "pounce")
            if moving:
                order = 1 if self.name > other.name else -1
            else:
                here = (self.x - other.x) * px + (self.y - other.y) * py
                order = 1 if here > 0 else -1
            clear = max(rx, ry)
            k = 1.05 / gap
            self.x = other.x - dx * k + px * order * min(70.0, clear * 0.22)
            self.y = other.y - dy * k + py * order * min(70.0, clear * 0.22)
            gap2, dx2, dy2, _, _ = self._body_gap(other)
            if 0.001 < gap2 < 1:
                k2 = 1.05 / gap2
                self.x = other.x - dx2 * k2
                self.y = other.y - dy2 * k2
                dx, dy = dx2, dy2
            into = self.vx * dx + self.vy * dy
            span = dx * dx + dy * dy
            if into > 0 and span > 1:
                self.vx -= dx * into / span
                self.vy -= dy * into / span
            self.vx += px * order * 70
            self.vy += py * order * 70
            if self.state == "pounce":
                self.pounce_b = self.x
                self.pounce_by = self.y

    def _seek(self, dest_x: float, dest_y: float, speed: float, dt: float, others: list["Cat"] | None = None) -> bool:
        goal_x, goal_y = dest_x, dest_y
        dest_x, dest_y = self._steer_goal(dest_x, dest_y, others)
        dx = dest_x - self.x
        dy = dest_y - self.y
        dist = math.hypot(dx, dy)
        arrived = math.hypot(goal_x - self.x, goal_y - self.y) < 10
        if dist < 16 and not arrived:
            dx = goal_x - self.x
            dy = goal_y - self.y
            dist = math.hypot(dx, dy)
        if arrived or dist < 10:
            self.vx *= max(0.0, 1 - dt * 9)
            self.vy *= max(0.0, 1 - dt * 9)
            self.x += self.vx * dt
            self.y += self.vy * dt
            if math.hypot(self.vx, self.vy) > 22:
                self.pose = "move"
                self._advance_gait(math.hypot(self.vx, self.vy) * dt)
                return True
            return False
        ux, uy = dx / dist, dy / dist
        blend = min(1.0, dt * 5.2)
        self.vx += (ux * speed - self.vx) * blend
        self.vy += (uy * speed - self.vy) * blend
        self.x += self.vx * dt
        self.y += self.vy * dt
        if abs(self.vx) > 28:
            face = 1 if self.vx > 0 else -1
            now = time.monotonic()
            if face != self.dir and now - self.turned_at > 0.55:
                self.dir = face
                self.turned_at = now
        self.pose = "move"
        self._advance_gait(math.hypot(self.vx, self.vy) * dt)
        return True

    def _start_friend_chase(self, others: list["Cat"], now: float) -> bool:
        awake = [other for other in others if other is not self and other.state != "nap" and not other.dragging]
        if not awake:
            return False
        other = min(awake, key=lambda cat: math.hypot(cat.x - self.x, cat.y - self.y))
        if math.hypot(other.x - self.x, other.y - self.y) > 2600:
            return False
        dist = math.hypot(other.x - self.x, other.y - self.y)
        self.friend = other
        self.state = "play"
        self.state_left = max(3.2, min(14.0, dist / max(40.0, self.speed) + 2.0))
        self.play_until = now + 2.0
        return True

    def begin_roll(self) -> bool:
        if self.state in ("nap", "pet", "bop", "pounce", "roll") or self.dragging:
            return False
        self.state = "roll"
        self.pose = "look"
        self.frame = 0
        self.roll = 0.0
        self.roll_t = 0.0
        self.roll_dir = self.dir if self.dir else self.native_dir
        self.vx = 0.0
        self.vy = 0.0
        self.paw_swing = 0.0
        self.lift = 0.0
        return True

    def begin_chase(self, now: float) -> None:
        self.state = "chase"
        self.pose = "move"
        self.state_left = random.uniform(5.0, 8.5)
        self.chase_until = now + self.state_left + random.uniform(14.0, 24.0)
        self.vx = 0.0
        self.vy = 0.0

    def _nearest_playmate(self, others: list["Cat"], reach: float) -> "Cat | None":
        best = None
        best_d = reach
        for other in others:
            if other is self or other.dragging or other.state in ("nap", "pet", "pounce", "bop", "watch", "roll"):
                continue
            dist = math.hypot(other.x - self.x, other.y - self.y)
            if dist < best_d:
                best = other
                best_d = dist
        return best

    def _maybe_bop(self, others: list["Cat"], now: float, dt: float, certain: bool = False) -> bool:
        if now < self.play_until:
            return False
        mate = self._nearest_playmate(others, 160 if certain else 118)
        if mate is None:
            return False
        if not certain:
            near = math.hypot(mate.x - self.x, mate.y - self.y) < 130
            chance = dt * (0.35 + self.play) * (2.0 if near else 1.0)
            if random.random() >= chance:
                return False
        return self.begin_bop(mate)

    def begin_bop(self, other: "Cat") -> bool:
        if other is self or other.dragging or self.dragging:
            return False
        if other.state in ("nap", "pet", "pounce"):
            return False
        if other.state == "bop" and other.friend is not self:
            return False
        if self.state == "bop" and self.friend is other:
            return True
        swings = random.randint(3, 5)
        if self.play > 0.75 or other.play > 0.75:
            swings += 1
        now = time.monotonic()
        if abs(self.x - other.x) < 1:
            self.bop_side = -1
            other.bop_side = 1
        else:
            self.bop_side = 1 if self.x > other.x else -1
            other.bop_side = -self.bop_side
        for cat, role, pal in ((self, "swing", other), (other, "wait", self)):
            cat.friend = pal
            cat.state = "bop"
            cat.bop_role = role
            cat.bop_t = 0.0
            cat.bop_left = swings
            cat.bop_struck = False
            cat.bop_until = now + 14.0
            cat.tilt = 0.0
            cat.reach = 0.0
            cat.vx = 0.0
            cat.vy = 0.0
            cat.lift = 0.0
            cat.pose = "look"
            cat.frame = 0
        return True

    def _leave_bop(self) -> None:
        other = self.friend if self.friend is not None and self.friend.friend is self else None
        self._clear_bop()
        if other is not None and other.state == "bop":
            other._clear_bop()

    def _clear_bop(self) -> None:
        if self.state == "bop":
            self.state = "idle"
            self.pose = "idle"
            self.frame = 0
            self.idle_for = 0.0
            self.state_left = random.uniform(0.35, 1.1)
        self.bop_role = ""
        self.bop_t = 0.0
        self.bop_left = 0
        self.bop_struck = False
        self.tilt = 0.0
        self.reach = 0.0
        self.paw_swing = 0.0
        self.bat = 0.0
        self.friend = None
        self.vx = 0.0
        self.vy = 0.0
        self.play_until = time.monotonic() + random.uniform(3.0, 5.5)

    def _bop_slot(self, friend: "Cat") -> tuple[float, float]:
        mid_x = (self.x + friend.x) / 2
        mid_y = (self.y + friend.y) / 2
        return mid_x + self.bop_side * 68, mid_y

    def _connect_paw(self, friend: "Cat") -> None:
        if self.bop_struck:
            return
        self.bop_struck = True
        self.bop_left = max(0, self.bop_left - 1)
        friend.bop_left = self.bop_left
        self.squash = 0.9
        if math.hypot(friend.x - self.x, friend.y - self.y) < 270:
            friend.receive_bop(self)

    def receive_bop(self, src: "Cat") -> None:
        if self.dragging or self.state in ("nap", "pet") or self.bop_role == "flinch":
            return
        away = 1 if self.x >= src.x else -1
        self.vx = away * random.uniform(14, 28)
        self.vy = 0.0
        self.squash = 0.93
        self.lift = 0.0
        self.bop_role = "flinch"
        self.bop_t = 0.0
        self.pose = "look"
        self.frame = 0
        self.dir = 1 if src.x >= self.x else -1
        self.add_hearts(1)

    def _finish_swing(self, friend: "Cat") -> None:
        self.bop_role = "wait"
        self.bop_t = 0.0
        self.tilt = 0.0
        self.reach = 0.0
        self.pose = "look"
        if friend.state != "bop":
            self._leave_bop()
            return
        if friend.bop_role == "flinch":
            return
        if self.bop_left <= 0:
            self._leave_bop()
            return
        friend.bop_role = "swing"
        friend.bop_t = 0.0
        friend.bop_struck = False

    def _finish_flinch(self, friend: "Cat") -> None:
        self.tilt = 0.0
        self.reach = 0.0
        if friend.state != "bop" or self.bop_left <= 0:
            self._leave_bop()
            return
        if friend.bop_role == "wait":
            self.bop_role = "swing"
            self.bop_t = 0.0
            self.bop_struck = False
        else:
            self.bop_role = "wait"
            self.bop_t = 0.0

    def _flinch(self, friend: "Cat", dt: float) -> None:
        self.bop_t += dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vx *= max(0.0, 1 - dt * 7)
        self.vy *= max(0.0, 1 - dt * 7)
        self.pose = "look"
        self.frame = 0
        if abs(friend.x - self.x) > 14:
            self.dir = 1 if friend.x > self.x else -1
        rock = math.sin(min(1.0, self.bop_t / 0.36) * math.pi)
        self.tilt = -8 * rock
        self.bat = 0.0
        self.reach = -self.dir * 5 * rock
        if self.bop_t >= 0.32:
            self._finish_flinch(friend)

    def _swing_paw(self, friend: "Cat", dt: float) -> None:
        self.bop_t += dt
        t = self.bop_t
        self.vx *= 0.4
        self.vy *= 0.4
        self.pose = "look"
        self.frame = 0
        self.paw_swing = 0.0
        self.tilt = 0.0
        if abs(friend.x - self.x) > 14:
            self.dir = 1 if friend.x > self.x else -1
        if t < 0.22:
            gather = t / 0.22
            self.bat = 0.0
            self.tilt = -4 * gather
            self.reach = -self.dir * 3 * gather
        elif t < 0.55:
            mag = math.sin(min(1.0, (t - 0.22) / 0.33) * math.pi * 0.5)
            self.bat = 0.0
            self.tilt = 12 * mag
            self.reach = self.dir * 8 * mag
            if mag > 0.8:
                self._connect_paw(friend)
        elif t < 0.78:
            self.tilt = 12
            self.reach = self.dir * 8
        else:
            settle = min(1.0, (t - 0.78) / 0.32)
            self.tilt = 12 * (1.0 - settle)
            self.reach = self.dir * 8 * (1.0 - settle)
            if t >= 1.12:
                self.tilt = 0.0
                self.reach = 0.0
                self._finish_swing(friend)

    def _update_bop(self, friend: "Cat", dt: float, now: float) -> None:
        if friend.state != "bop" or friend.friend is not self or friend.dragging or now > self.bop_until:
            self._leave_bop()
            return
        if abs(friend.x - self.x) > 14:
            self.dir = 1 if friend.x > self.x else -1
        if self.bop_role == "flinch":
            self._flinch(friend, dt)
            return
        if self.bop_role == "swing" and self.bop_t > 0:
            self._swing_paw(friend, dt)
            return
        slot_x, slot_y = self._bop_slot(friend)
        if math.hypot(slot_x - self.x, slot_y - self.y) > 52:
            self.tilt = 0.0
            self.reach = 0.0
            self._seek(slot_x, slot_y, max(76.0, self.speed * 0.92), dt)
            return
        self.vx *= 0.45
        self.vy *= 0.45
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.bop_role == "swing":
            self._swing_paw(friend, dt)
        else:
            self.pose = "look"
            self.frame = 0
            self.tilt = 0.0
            self.reach = 0.0

    def update(self, dt: float, mx: int, my: int, energy: float, cursor_speed: float, others: list["Cat"], paused: bool) -> None:
        now = time.monotonic()
        self.squash += (1 - self.squash) * min(1, dt * 7)
        self.lift = max(0.0, self.lift - dt * 70)
        for heart in self.hearts:
            heart["y"] += heart["vy"] * dt
            heart["life"] -= dt
        self.hearts = [heart for heart in self.hearts if heart["life"] > 0]
        for note in self.notes:
            note["y"] += note["vy"] * dt
            note["life"] -= dt
        self.notes = [note for note in self.notes if note["life"] > 0]

        if self.dragging or paused:
            return

        sprint = 1.7 if now < self.sprint_until else 1.0
        speed = self.speed * sprint
        if self.state == "pounce":
            self.pounce_t += dt
            u = min(1.0, self.pounce_t / 0.5)
            ease = u * u * (3 - 2 * u)
            self.x = self.pounce_a + (self.pounce_b - self.pounce_a) * ease
            self.y = self.pounce_ay + (self.pounce_by - self.pounce_ay) * ease
            leap = math.hypot(self.pounce_b - self.pounce_a, self.pounce_by - self.pounce_ay)
            self.lift = math.sin(math.pi * u) * min(72, 28 + leap * 0.08)
            self.pose = "move"
            self.frame = 0
            if u >= 1:
                self.lift = 0
                self.squash = 0.78
                self.vx = 0
                self.vy = 0
                self.state = "idle"
                self.pose = "look"
                self.frame = 0
                self.idle_for = 0
                self.state_left = random.uniform(0.45, 1.3)
        elif self.state == "nap":
            self.pose = "sleep"
            self.vx = 0
            self.vy = 0
            self.state_left -= dt
            if len(self.notes) < 3 and random.random() < dt * 0.7:
                self.notes.append({
                    "x": random.uniform(-16, 24),
                    "y": 8,
                    "vy": 26,
                    "life": 1.5,
                    "text": random.choice(("z", "z", "Z")),
                })
            if not self.held_sleep and self.state_left <= 0:
                self.wake()
        elif self.state == "pet":
            self.pose = "look"
            self.vx = 0
            self.vy = 0
            self.state_left -= dt
            if self.state_left <= 0:
                self.state = "idle"
                self.pose = "idle"
                self.frame = 0
                self.idle_for = 0
                self.state_left = random.uniform(0.5, 1.6)
        elif self.state == "bop":
            friend = self.friend
            if friend is None:
                self._leave_bop()
            else:
                self._update_bop(friend, dt, now)
        elif self.state == "roll":
            self.roll_t += dt
            t = self.roll_t
            self.frame = 0
            self.vx = 0.0
            self.vy = 0.0
            self.tilt = 0.0
            if t < 0.4:
                self.pose = "look"
                self.roll = 0.0
                self.squash = 1 - 0.16 * (t / 0.4)
            elif t < 0.85:
                self.pose = "sleep"
                self.squash = 1.0
                self.roll = 0.0
                self.x += self.roll_dir * 16 * dt
            elif t < 1.45:
                self.pose = "sleep"
                ease = (t - 0.85) / 0.6
                ease = ease * ease * (3 - 2 * ease)
                self.roll = -11 * ease
            elif t < 2.55:
                self.pose = "sleep"
                self.roll = -8 + math.sin((t - 1.45) * 3.2) * 3.5
            elif t < 3.15:
                self.pose = "sleep"
                ease = (t - 2.55) / 0.6
                ease = ease * ease * (3 - 2 * ease)
                self.roll = -8 * (1 - ease)
            elif t < 3.55:
                self.pose = "sleep"
                self.roll = 0.0
            else:
                self.roll = 0.0
                self.squash = 0.92
                self.state = "idle"
                self.pose = "idle"
                self.frame = 0
                self.idle_for = 0.0
                self.state_left = random.uniform(0.4, 1.2)
        else:
            dx = mx - self.x
            dy = my - self.y
            dist = math.hypot(dx, dy)
            interested = dist < self.curiosity
            if self.state == "chase":
                self.state_left -= dt
                gap = math.hypot(dx, dy)
                if gap > 56:
                    self._seek(mx, my, speed * 1.2, dt, others)
                else:
                    self.pose = "look"
                    self.vx *= 0.55
                    self.vy *= 0.55
                    if abs(dx) > 50 and now - self.turned_at > 0.45:
                        face = 1 if dx > 0 else -1
                        if face != self.dir:
                            self.dir = face
                            self.turned_at = now
                    if cursor_speed > 320 and gap < 110 and self.play_until < now and random.random() < dt * 0.7:
                        self.start_pounce(mx + random.uniform(-24, 24), my + random.uniform(-16, 20))
                if self.state == "chase" and self.state_left <= 0:
                    self.state = "walk"
                    self.pose = "move"
                    self.pick_target()
            elif self.state == "watch":
                self.state_left -= dt
                if dist > 72:
                    self._seek(mx, my, speed * 1.08, dt, others)
                else:
                    self.pose = "look"
                    if abs(dx) > 50 and now - self.turned_at > 0.45:
                        face = 1 if dx > 0 else -1
                        if face != self.dir:
                            self.dir = face
                            self.turned_at = now
                    self.vx *= 0.6
                    self.vy *= 0.6
                    if cursor_speed > 200 and self.play_until < now and random.random() < dt * (0.7 + self.play):
                        self.start_pounce(mx + random.uniform(-36, 36), my + random.uniform(-24, 36))
                    elif random.random() < dt * 0.55:
                        self.lift = max(self.lift, 18)
                if self.state != "pounce" and (self.state_left <= 0 or dist > self.curiosity * 1.4):
                    self.state = "walk"
                    self.pick_target()
            elif self.state == "play":
                friend = self.friend
                if friend is None or friend.state == "nap" or friend.dragging:
                    self.state = "walk"
                    self.pick_target()
                else:
                    self.state_left -= dt
                    gap = math.hypot(friend.x - self.x, friend.y - self.y)
                    self._seek(friend.x, friend.y, speed * 1.12, dt, others)
                    if gap < 130 and self.begin_bop(friend):
                        pass
                    elif self.state_left <= 0 and self.state != "bop":
                        self.state = "walk"
                        self.pick_target()
            elif (
                self.state in ("walk", "idle")
                and now > self.chase_until
                and random.random() < dt * (0.05 + 0.16 * self.chase)
            ):
                self.begin_chase(now)
            elif (
                dist < 160
                and cursor_speed > 240
                and self.play_until < now
                and self.state in ("walk", "idle")
                and random.random() < dt * (0.35 + self.play)
            ):
                self.start_pounce(mx + random.uniform(-28, 28), my + random.uniform(-20, 28))
            elif self.state == "walk":
                moving = self._seek(self.target, self.target_y, speed, dt, others)
                self.awake_for += dt
                if not moving:
                    self.state = "idle"
                    self.pose = "idle"
                    self.frame = 0
                    self.vx = 0
                    self.vy = 0
                    self.idle_for = 0
                    self.state_left = random.uniform(0.45, 1.5 if self.play > 0.4 else 2.6)
                elif self._maybe_bop(others, now, dt):
                    pass
                elif random.random() < dt * (0.04 + self.play * 0.07):
                    self.begin_roll()
                elif random.random() < dt * self.play * 0.45:
                    self.lift = max(self.lift, 16)
                elif self.play_until < now and random.random() < dt * self.play * 0.4:
                    self._start_friend_chase(others, now)
            elif self.state == "idle":
                self.pose = "look" if interested and dist < 240 else "idle"
                if interested and abs(dx) > 46 and dist < 260 and now - self.turned_at > 0.7:
                    face = 1 if dx > 0 else -1
                    if face != self.dir:
                        self.dir = face
                        self.turned_at = now
                self.idle_for += dt
                self.state_left -= dt
                self.awake_for += dt
                if self.awake_for > self.nap_after and self.idle_for > 1.0 and random.random() < dt * 0.4:
                    self.nap()
                elif self.state_left <= 0:
                    if random.random() < 0.16 + self.play * 0.22 and self.begin_roll():
                        pass
                    elif random.random() < 0.3 + self.play * 0.55 and self._maybe_bop(others, now, dt, certain=True):
                        pass
                    elif self.play_until < now and random.random() < self.play * 0.7 and self._start_friend_chase(others, now):
                        pass
                    else:
                        self.state = "walk"
                        self.pose = "move"
                        self.pick_target()

        self._separate(others)
        self.clamp_pos()

    def _paw_overlay(self, sprite: Image.Image) -> tuple[Image.Image, int, int] | None:
        if self.paw is None or self.paw_swing <= 0.04:
            return None
        paw = self.paw
        native = self.poses["look"][0].height
        factor = sprite.height / max(1, native)
        if abs(factor - 1) > 0.03:
            paw = paw.resize(
                (max(1, int(paw.width * factor)), max(1, int(paw.height * factor))),
                Image.Resampling.BILINEAR,
            )
        face_left = self.dir == self.native_dir
        if not face_left:
            paw = paw.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        mag = min(1.0, self.paw_swing)
        base = -64 - 46 * mag
        angle = base if face_left else -base
        pivot = (int(paw.width * (0.62 if face_left else 0.38)), 2)
        spun, pv = spin_about(paw, angle, pivot)
        ax = int(sprite.width * (0.34 if face_left else 0.66))
        ay = int(sprite.height * 0.58)
        return spun, ax - pv[0], ay - pv[1]

    def _batting_sprite(self) -> Image.Image | None:
        if self.foreleg is None or self.look_body is None or self.bat < 0.04 or self.pose != "look":
            return None
        face_left = self.dir == self.native_dir
        body = self.look_body
        leg = self.foreleg
        origin = self.foreleg_origin
        pivot = self.foreleg_pivot
        angle = -64 * min(1.0, self.bat)
        if not face_left:
            body = body.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            leg = leg.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            origin = (body.width - origin[0] - self.foreleg.width, origin[1])
            pivot = (leg.width - pivot[0], pivot[1])
            angle = -angle
        spun, pv = spin_about(leg, angle, pivot)
        ox = origin[0] + pivot[0] - pv[0] + (4 if face_left else -4)
        oy = origin[1] + pivot[1] - pv[1] + 6
        pad_l = max(0, -ox)
        pad_t = max(0, -oy)
        pad_r = max(0, ox + spun.width - body.width)
        side = max(pad_l, pad_r)
        top = max(pad_t, 0)
        width = body.width + side * 2
        height = max(body.height + top, oy + top + spun.height)
        canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        canvas.alpha_composite(body, (side, top))
        canvas.alpha_composite(spun, (ox + side, oy + top))
        return canvas

    def _grounded_roll(self, sprite: Image.Image) -> Image.Image:
        face_left = self.dir == self.native_dir
        pivot = (
            int(sprite.width * (0.42 if face_left else 0.58)),
            max(1, int(sprite.height * 0.96)),
        )
        angle = self.roll if face_left else -self.roll
        spun, _pv = spin_about(sprite, angle, pivot)
        alpha = np.array(spun)[:, :, 3]
        rows = np.where(alpha.max(axis=1) > 12)[0]
        cols = np.where(alpha.max(axis=0) > 12)[0]
        if len(rows) == 0 or len(cols) == 0:
            return sprite
        return spun.crop((int(cols.min()), int(rows.min()), int(cols.max()) + 1, int(rows.max()) + 1))

    def _grounded_lean(self, sprite: Image.Image, angle: float) -> Image.Image:
        face_left = self.dir == self.native_dir
        pivot = (
            int(sprite.width * (0.76 if face_left else 0.24)),
            max(1, int(sprite.height * 0.97)),
        )
        applied = angle if face_left else -angle
        spun, _pv = spin_about(sprite, applied, pivot)
        alpha = np.array(spun)[:, :, 3]
        rows = np.where(alpha.max(axis=1) > 12)[0]
        cols = np.where(alpha.max(axis=0) > 12)[0]
        if len(rows) == 0 or len(cols) == 0:
            return sprite
        return spun.crop((int(cols.min()), int(rows.min()), int(cols.max()) + 1, int(rows.max()) + 1))

    def render(self) -> Image.Image:
        sprite = self.current_sprite()
        if self.state == "bop" and abs(self.tilt) > 0.6:
            sprite = self._grounded_lean(sprite, self.tilt)
        elif self.state == "roll" and self.pose == "sleep" and abs(self.roll) > 0.8:
            sprite = self._grounded_roll(sprite)
        scale = self.depth_scale()
        if abs(scale - 1) > 0.01:
            sprite = sprite.resize(
                (max(1, int(sprite.width * scale)), max(1, int(sprite.height * scale))),
                Image.Resampling.BILINEAR,
            )
        overlay = None if self.state in ("bop", "roll") else self._paw_overlay(sprite)
        if overlay is not None:
            paw_im, ox, oy = overlay
            pad_l = max(0, -ox)
            pad_t = max(0, -oy)
            pad_r = max(0, ox + paw_im.width - sprite.width)
            pad_b = max(0, oy + paw_im.height - sprite.height)
            side = max(pad_l, pad_r)
            held = Image.new("RGBA", (sprite.width + side * 2, sprite.height + pad_t + pad_b), (0, 0, 0, 0))
            held.alpha_composite(sprite, (side, pad_t))
            held.alpha_composite(paw_im, (ox + side, oy + pad_t))
            sprite = held
        if self.state not in ("roll", "bop") and abs(self.tilt) > 0.4:
            sprite = sprite.rotate(self.tilt, resample=Image.Resampling.BICUBIC, expand=True)
        if self.squash < 0.985:
            sw, sh = sprite.size
            sprite = sprite.resize(
                (max(1, int(sw * (1 + (1 - self.squash) * 0.45))), max(1, int(sh * self.squash))),
                Image.Resampling.BILINEAR,
            )
        sw, sh = sprite.size
        pad_x, pad_top, pad_bot = 24, 58, 28
        image = Image.new("RGBA", (sw + pad_x * 2, sh + pad_top + pad_bot), (0, 0, 0, 0))
        cx = image.width // 2
        paw = pad_top + sh - 2
        lift = max(0.0, self.lift)
        spread = max(0.62, 1 - lift / 160)
        strength = int(110 * max(0.28, 1 - lift / 120))
        shadow = Image.new("RGBA", image.size, (0, 0, 0, 0))
        shade = ImageDraw.Draw(shadow)
        wide = sw * 0.46 * spread
        shade.ellipse((cx - wide, paw - 8, cx + wide, paw + 18), fill=(0, 0, 0, strength))
        shade.ellipse((cx - wide * 0.55, paw - 3, cx + wide * 0.55, paw + 10), fill=(0, 0, 0, strength))
        shadow = shadow.filter(ImageFilter.GaussianBlur(radius=5))
        image.alpha_composite(shadow)
        image.alpha_composite(sprite, (pad_x, pad_top))
        draw = ImageDraw.Draw(image)
        now = time.monotonic()
        label = self.bubble if now < self.bubble_until else (self.name if self.hover else "")
        if label:
            box = draw.textbbox((0, 0), label, font=FONT)
            tw, th = box[2] - box[0], box[3] - box[1]
            lx = cx - tw // 2
            ly = 4
            draw.rounded_rectangle((lx - 7, ly - 2, lx + tw + 7, ly + th + 5), radius=8, fill=(28, 22, 32, 176))
            draw.text((lx, ly), label, font=FONT, fill=(255, 248, 242, 255))
        for heart in self.hearts:
            fade = max(0, min(255, int(255 * (heart["life"] / heart["max"]))))
            draw.text((cx + heart["x"], pad_top - 16 + heart["y"]), "♥", font=FONT_SMALL, fill=(235, 70, 112, fade))
        for note in self.notes:
            fade = max(0, min(255, int(255 * note["life"])))
            draw.text((cx + 20 + note["x"], pad_top - note["y"]), note["text"], font=FONT_SMALL, fill=(236, 236, 245, fade))
        return image

    def bob(self) -> float:
        if self.state in ("nap", "roll") or self.dragging:
            return 0.0
        scale = self.depth_scale()
        if self.state == "bop":
            return 0.0
        if self.pose != "move":
            return math.sin(time.monotonic() * 1.7 + self.bob_phase) * 2.2 * scale
        phase = self.stride / self._step_length()
        hop = 4.6 if time.monotonic() < self.sprint_until else 3.4
        return math.sin(phase * math.pi) * hop * scale

    def redraw(self, force: bool = False) -> None:
        if self.window is None:
            return
        sig = self.visual_signature()
        image = self.image
        if force or sig != self.signature or image is None:
            image = self.render()
            self.image = image
            self.signature = sig
            changed = True
        else:
            changed = False
        feet = self.y - self.lift - self.bob()
        left = int(self.x + self.reach - image.width / 2)
        top = int(feet - image.height)
        if changed:
            self.window.present(image, left, top)
        else:
            menu_open = APP is not None and APP.menu_open
            flags = SWP_NOSIZE | SWP_NOACTIVATE
            if menu_open:
                flags |= SWP_NOZORDER
            user32.SetWindowPos(self.hwnd, 0 if menu_open else HWND_TOPMOST, left, top, 0, 0, flags)

    def visual_signature(self) -> tuple:
        now = time.monotonic()
        label = self.bubble if now < self.bubble_until else (self.name if self.hover else "")
        hearts = tuple((round(item["x"]), round(item["y"]), round(item["life"], 1)) for item in self.hearts)
        notes = tuple((round(item["y"]), round(item["life"], 1), item["text"]) for item in self.notes)
        return (
            APP.costume if APP is not None else "none",
            self.pose,
            self.frame % max(1, len(self.poses[self.pose])),
            self.dir,
            round(self.squash, 2),
            int(self.lift // 6),
            round(self.tilt),
            round(self.reach),
            round(self.paw_swing, 2),
            round(self.bat, 2),
            round(self.roll),
            self.depth_scale(),
            label,
            hearts,
            notes,
        )

    def on_message(self, msg: int, wparam: int, lparam: int) -> int | None:
        if msg == WM_MOUSEACTIVATE:
            return MA_NOACTIVATE
        if msg == WM_LBUTTONDOWN:
            sx, sy = cursor_pos()
            self.dragging = True
            self.press_moved = False
            self.press_screen_x = sx
            self.press_screen_y = sy
            self.press_cat_x = self.x
            self.press_cat_y = self.y
            user32.SetCapture(self.hwnd)
            return 0
        if msg == WM_MOUSEMOVE and self.dragging:
            sx, sy = cursor_pos()
            if abs(sx - self.press_screen_x) > 6 or abs(sy - self.press_screen_y) > 6:
                self.press_moved = True
            self.x = self.press_cat_x + (sx - self.press_screen_x)
            self.y = self.press_cat_y + (sy - self.press_screen_y)
            self.adopt_monitor(sx, sy)
            self.lift = 12
            return 0
        if msg == WM_LBUTTONUP:
            user32.ReleaseCapture()
            was_drag = self.press_moved
            self.dragging = False
            if self.ignore_release:
                self.ignore_release = False
                return 0
            if was_drag:
                if self.state == "bop" or (self.friend is not None and self.friend.state == "bop"):
                    self._leave_bop()
                self.held_sleep = False
                self.state = "idle"
                self.pose = "idle"
                self.squash = 0.86
                self.idle_for = 0
                self.state_left = 1.2
            else:
                self.pat()
            return 0
        if msg == WM_LBUTTONDBLCLK:
            self.ignore_release = True
            if self.state == "nap":
                self.wake()
                self.say(self.name, 1.2)
            else:
                self.nap(held=True)
            return 0
        if msg == WM_RBUTTONUP:
            return -1
        return None


class App:
    def __init__(self):
        self.cats: list[Cat] = []
        self.by_hwnd: dict[int, Cat] = {}
        self.controller = 0
        self.paused = False
        self.energy = 0.0
        self.last_tick = time.monotonic()
        self.in_tick = False
        self.hook = None
        self.tray = NOTIFYICONDATAW()
        self.tray_added = False
        self.prev_cursor = cursor_pos()
        self.cursor_speed = 0.0
        self.logged_ready = False
        self.menu_open = False
        self.costume = "none"
        costume_path = ROOT / "costume.txt"
        if costume_path.exists():
            saved = costume_path.read_text(encoding="utf-8").strip().lower()
            if saved in COSTUME_NAMES:
                self.costume = saved

    def build(self, names: list[str] | None = None) -> None:
        needed = [
            "3d/lil-walk-a.png", "3d/lil-stand.png", "3d/lil-walk-b.png", "3d/lil-sit.png", "3d/lil-sleep.png",
            "3d/dj-walk-a.png", "3d/dj-stand.png", "3d/dj-walk-b.png", "3d/dj-sit.png", "3d/dj-sleep.png",
            "3d/d-walk-a.png", "3d/d-stand.png", "3d/d-walk-b.png", "3d/d-sit.png", "3d/d-sleep.png",
        ]
        missing = [name for name in needed if not (ASSETS / name).exists()]
        if missing:
            user32.MessageBoxW(None, "Missing pictures:\n" + "\n".join(missing), "Cat Pets", 0)
            raise SystemExit(1)
        load_costumes()

        lil_move = load_pose(["3d/lil-walk-a.png", "3d/lil-walk-b.png"], 250)
        lil_sit = load_pose(["3d/lil-sit.png"], 214)
        dj_move = load_pose(["3d/dj-walk-a.png", "3d/dj-walk-b.png"], 246)
        dj_sit = load_pose(["3d/dj-sit.png"], 220)
        d_move = load_pose(["3d/d-walk-a.png", "3d/d-walk-b.png"], 246)
        d_sit = load_pose(["3d/d-sit.png"], 216)
        specs = [
            {
                "name": "Lil Lil",
                "speed": 78,
                "curiosity": 280,
                "chase": 0.28,
                "zoomies": 0.35,
                "play": 0.62,
                "nap_after": 34,
                "native_dir": -1,
                "poses": {
                    "move": lil_move,
                    "idle": lil_sit,
                    "look": lil_sit,
                    "sleep": load_pose(["3d/lil-sleep.png"], 128),
                },
            },
            {
                "name": "D",
                "speed": 150,
                "curiosity": 460,
                "chase": 0.55,
                "zoomies": 0.85,
                "play": 0.92,
                "nap_after": 48,
                "native_dir": -1,
                "poses": {
                    "move": d_move,
                    "idle": d_sit,
                    "look": d_sit,
                    "sleep": load_pose(["3d/d-sleep.png"], 132),
                },
            },
            {
                "name": "Deejay",
                "speed": 112,
                "curiosity": 420,
                "chase": 0.82,
                "zoomies": 0.6,
                "play": 0.7,
                "nap_after": 36,
                "native_dir": -1,
                "poses": {
                    "move": dj_move,
                    "idle": dj_sit,
                    "look": dj_sit,
                    "sleep": load_pose(["3d/dj-sleep.png"], 130),
                },
            },
        ]
        self.specs = specs
        self.open_names(names or [spec["name"] for spec in specs])

    def open_names(self, names: list[str]) -> None:
        have = {cat.name for cat in self.cats}
        wanted = [name for name in names if name in CAT_SPOTS and name not in have]
        if not wanted:
            return
        mx, my = cursor_pos()
        left, top, right, bottom = work_area_at(mx, my)
        width = max(1, right - left)
        height = max(1, bottom - top)
        added = []
        for spec in self.specs:
            if spec["name"] not in wanted:
                continue
            fx, fy = CAT_SPOTS[spec["name"]]
            cat = Cat(spec, left + width * fx, top + height * fy, left, top, right, bottom)
            self.cats.append(cat)
            if self.controller:
                self._mount(cat)
            added.append(spec["name"])
        if added:
            log("opened " + ", ".join(added))
            self._refresh_tip()

    def _mount(self, cat: Cat) -> None:
        if cat.hwnd or not self.controller:
            return
        instance = kernel32.GetModuleHandleW(None)
        extra = WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
        hwnd = user32.CreateWindowExW(
            WS_EX_LAYERED | WS_EX_TOPMOST | extra,
            CLASS_NAME,
            cat.name,
            WS_POPUP,
            0, 0, 10, 10,
            None, None, instance, None,
        )
        if not hwnd:
            log(f"window for {cat.name} failed ({kernel32.GetLastError()})")
            return
        cat.hwnd = hwnd
        cat.window = LayeredWindow(hwnd)
        self.by_hwnd[int(hwnd)] = cat
        cat.redraw(force=True)
        user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)

    def _refresh_tip(self) -> None:
        if not self.tray_added:
            return
        names = [cat.name for cat in self.cats]
        if len(names) == 1:
            tip = names[0]
        elif len(names) == 2:
            tip = f"{names[0]} and {names[1]}"
        else:
            tip = "Lil Lil, Deejay, and D"
        self.tray.szTip = tip
        shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(self.tray))

    def create_windows(self) -> None:
        instance = kernel32.GetModuleHandleW(None)
        cursor = user32.LoadCursorW(None, ctypes.cast(IDC_HAND, wintypes.LPCWSTR))
        wc = WNDCLASSW()
        wc.style = CS_DBLCLKS
        wc.lpfnWndProc = WNDPROC(wndproc)
        wc.hInstance = instance
        wc.hCursor = cursor
        wc.lpszClassName = CLASS_NAME
        atom = user32.RegisterClassW(ctypes.byref(wc))
        if not atom and kernel32.GetLastError() not in (0, ERROR_CLASS_ALREADY_EXISTS):
            raise RuntimeError(f"RegisterClass failed ({kernel32.GetLastError()})")
        self._wndproc = wc.lpfnWndProc
        extra = WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
        self.controller = user32.CreateWindowExW(extra, CLASS_NAME, "Cat Pets", WS_POPUP, 0, 0, 0, 0, None, None, instance, None)
        if not self.controller:
            raise RuntimeError(f"controller window failed ({kernel32.GetLastError()})")
        for cat in self.cats:
            self._mount(cat)
        user32.SetTimer(self.controller, 1, 33, None)
        self._install_hook()
        self._add_tray(instance)

    def _install_hook(self) -> None:
        global KEY_HOOK
        KEY_HOOK = HOOKPROC(keyboard_hook)
        self.hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, KEY_HOOK, kernel32.GetModuleHandleW(None), 0)
        if not self.hook:
            log(f"keyboard hook not installed ({kernel32.GetLastError()})")

    def _add_tray(self, instance) -> None:
        icon = user32.LoadIconW(None, ctypes.cast(IDI_APPLICATION, wintypes.LPCWSTR))
        self.tray.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        self.tray.hWnd = self.controller
        self.tray.uID = 1
        self.tray.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
        self.tray.uCallbackMessage = WM_TRAY
        self.tray.hIcon = icon
        self.tray.szTip = "Cat Pets"
        self.tray_added = bool(shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(self.tray)))
        if not self.tray_added:
            log(f"tray icon not added ({kernel32.GetLastError()})")
        else:
            self._refresh_tip()

    def menu(self, hwnd) -> None:
        menu = user32.CreatePopupMenu()
        present = {cat.name for cat in self.cats}
        title = ", ".join(cat.name for cat in self.cats) or "Cat Pets"
        user32.AppendMenuW(menu, MF_GRAYED, 0, title)
        user32.AppendMenuW(menu, MF_SEPARATOR, 0, "")
        for index, name in enumerate(("Lil Lil", "D", "Deejay")):
            flags = MF_STRING | (MF_CHECKED if name in present else 0)
            user32.AppendMenuW(menu, flags, 3 + index, name)
        user32.AppendMenuW(menu, MF_SEPARATOR, 0, "")
        costumes = user32.CreatePopupMenu()
        for cmd_id, (key, label) in enumerate((("none", "None"), ("halloween", "Halloween"), ("christmas", "Christmas")), start=10):
            flags = MF_STRING | (MF_CHECKED if self.costume == key else 0)
            user32.AppendMenuW(costumes, flags, cmd_id, label)
        user32.AppendMenuW(menu, MF_POPUP, costumes, "Costume")
        user32.AppendMenuW(menu, MF_SEPARATOR, 0, "")
        user32.AppendMenuW(menu, MF_STRING, 1, "Resume" if self.paused else "Pause")
        user32.AppendMenuW(menu, MF_STRING, 2, "Quit")
        pt = POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        self.menu_open = True
        self._set_cats_topmost(False)
        user32.SetForegroundWindow(hwnd)
        try:
            cmd = user32.TrackPopupMenu(
                menu, TPM_RETURNCMD | TPM_NONOTIFY | TPM_RIGHTBUTTON,
                pt.x, pt.y, 0, hwnd, None,
            )
        finally:
            self.menu_open = False
            self._set_cats_topmost(True)
        user32.PostMessageW(hwnd, WM_NULL, 0, 0)
        user32.DestroyMenu(menu)
        if cmd == 1:
            self.paused = not self.paused
        elif cmd == 2:
            self.quit()
        elif cmd in (3, 4, 5):
            self.open_names([("Lil Lil", "D", "Deejay")[cmd - 3]])
        elif cmd in (10, 11, 12):
            self.set_costume(("none", "halloween", "christmas")[cmd - 10])

    def _set_cats_topmost(self, topmost: bool) -> None:
        place = HWND_TOPMOST if topmost else HWND_NOTOPMOST
        flags = SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE
        for cat in self.cats:
            if cat.hwnd:
                user32.SetWindowPos(cat.hwnd, place, 0, 0, 0, 0, flags)

    def set_costume(self, name: str) -> None:
        if name not in COSTUME_NAMES or name == self.costume:
            return
        self.costume = name
        try:
            (ROOT / "costume.txt").write_text(name, encoding="utf-8")
        except OSError:
            log(f"could not save costume {name}")
        for cat in self.cats:
            cat.signature = None

    def quit(self) -> None:
        if self.tray_added:
            shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(self.tray))
            self.tray_added = False
        if self.hook:
            user32.UnhookWindowsHookEx(self.hook)
            self.hook = None
        for cat in self.cats:
            if cat.window:
                cat.window.close()
            if cat.hwnd:
                user32.DestroyWindow(cat.hwnd)
        user32.PostQuitMessage(0)

    def tick(self) -> None:
        if self.in_tick:
            return
        self.in_tick = True
        try:
            now = time.monotonic()
            dt = min(0.05, max(0.001, now - self.last_tick))
            self.last_tick = now
            self.energy = max(0.0, self.energy - dt * 0.42)
            mx, my = cursor_pos()
            px, py = self.prev_cursor
            self.cursor_speed = math.hypot(mx - px, my - py) / dt
            self.prev_cursor = (mx, my)
            nkeys = take_keys()
            if nkeys and not self.paused:
                self.energy = min(1.8, self.energy + 0.18 + 0.04 * min(nkeys, 8))
                for cat in self.cats:
                    cat.notice_typing(self.energy)
            for cat in self.cats:
                cat.hover = (not cat.dragging) and math.hypot(mx - cat.x, my - cat.y) < 110
                cat.update(dt, mx, my, self.energy, self.cursor_speed, self.cats, self.paused)
                cat.redraw()
            if not self.menu_open:
                for cat in self.cats:
                    if cat.state == "bop" and cat.bop_role == "swing" and cat.tilt > 4 and cat.hwnd:
                        user32.SetWindowPos(cat.hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE)
            if not self.logged_ready:
                self.logged_ready = True
                bits = ", ".join(f"{cat.name}@{int(cat.x)},{int(cat.y)}" for cat in self.cats)
                log("ready " + bits)
        except Exception:
            log(traceback.format_exc())
        finally:
            self.in_tick = False


APP: App | None = None
KEY_HOOK = None
PENDING_KEYS = 0
MUTEX = None


def take_keys() -> int:
    global PENDING_KEYS
    count = PENDING_KEYS
    PENDING_KEYS = 0
    return count


def keyboard_hook(nCode, wParam, lParam):
    global PENDING_KEYS
    if nCode >= 0 and wParam in (WM_KEYDOWN, WM_SYSKEYDOWN):
        info = ctypes.cast(lParam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
        if info.vkCode not in IGNORE_VK and not (info.flags & 0x80):
            PENDING_KEYS += 1
    return user32.CallNextHookEx(APP.hook if APP else None, nCode, wParam, lParam)


def wndproc(hwnd, msg, wparam, lparam):
    try:
        if APP is None:
            return user32.DefWindowProcW(hwnd, msg, wparam, lparam)
        if msg == WM_TIMER:
            APP.tick()
            return 0
        if msg == WM_TRAY and (int(lparam) & 0xFFFF) in (WM_LBUTTONUP, WM_RBUTTONUP):
            APP.menu(hwnd)
            return 0
        if msg == WM_OPEN_CATS:
            APP.open_names(names_from_mask(int(wparam)))
            return 0
        cat = APP.by_hwnd.get(int(hwnd))
        if cat is not None:
            if msg == WM_RBUTTONUP:
                APP.menu(hwnd)
                return 0
            handled = cat.on_message(msg, wparam, lparam)
            if handled is not None and handled != -1:
                return handled
    except Exception:
        log(traceback.format_exc())
    return user32.DefWindowProcW(hwnd, msg, wparam, lparam)


def requested_names(argv: list[str]) -> list[str]:
    chosen: list[str] = []
    for raw in argv[1:]:
        key = raw.strip().lower()
        if key in ("", "all"):
            return ["Lil Lil", "D", "Deejay"]
        name = CAT_ALIASES.get(key)
        if name and name not in chosen:
            chosen.append(name)
    return chosen or ["Lil Lil", "D", "Deejay"]


def names_from_mask(mask: int) -> list[str]:
    return [name for name, bit in CAT_BITS.items() if mask & bit]


def already_running() -> bool:
    global MUTEX
    MUTEX = kernel32.CreateMutexW(None, False, "Local\\RazCatPetsLilDeejayD")
    return kernel32.GetLastError() == ERROR_ALREADY_EXISTS


def signal_running(names: list[str]) -> bool:
    user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    user32.FindWindowW.restype = wintypes.HWND
    mask = 0
    for name in names:
        mask |= CAT_BITS.get(name, 0)
    if not mask:
        return False
    for _ in range(25):
        hwnd = user32.FindWindowW(CLASS_NAME, "Cat Pets")
        if hwnd:
            user32.PostMessageW(hwnd, WM_OPEN_CATS, mask, 0)
            return True
        time.sleep(0.1)
    return False


def main() -> None:
    global APP
    names = requested_names(sys.argv)
    if already_running():
        signal_running(names)
        sys.exit(0)
    LOG_PATH.write_text("", encoding="utf-8")
    APP = App()
    APP.build(names)
    APP.create_windows()
    log("windows created")
    msg = wintypes.MSG()
    while True:
        code = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
        if code <= 0:
            break
        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception:
        log(traceback.format_exc())
        traceback.print_exc()
        sys.exit(1)

"""Small Lil Lil, Deejay, and D, walking the tops of real windows.

The full-size pets are a separate program and can stay open. Close these
by right-clicking a small cat, or the tray icon labelled Small Cats.

Click a cat to pat. Drag to pick one up and drop them on a window.
Double-click to send one to sleep on the taskbar.
Hold the pointer still just above a window and a red dot appears.
A yarn ball and a mug and a plant sit on the windows. Walking into those
knocks them off.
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

import cats
from PIL import Image, ImageDraw, ImageFilter, ImageFont

user32 = cats.user32
gdi32 = cats.gdi32
kernel32 = cats.kernel32
shell32 = cats.shell32
dwmapi = ctypes.WinDLL("dwmapi")

WS_EX_TRANSPARENT = 0x00000020
WS_EX_LAYERED = cats.WS_EX_LAYERED
WS_EX_TOPMOST = cats.WS_EX_TOPMOST
WS_EX_TOOLWINDOW = cats.WS_EX_TOOLWINDOW
WS_EX_NOACTIVATE = cats.WS_EX_NOACTIVATE
GWL_EXSTYLE = -20
GA_ROOT = 2
SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79
DWMWA_EXTENDED_FRAME_BOUNDS = 9
DWMWA_CLOAKED = 14
SW_HIDE = 0
SWP_FRAMECHANGED = 0x0020
WM_RBUTTONUP = 0x0205
WM_LBUTTONDBLCLK = 0x0203
WM_TIMER = 0x0113
WM_DESTROY = 0x0002
WM_MOUSEACTIVATE = 0x0021
WM_TRAY = 0x8001
MA_NOACTIVATE = 3
NIN_BALLOONUSERCLICK = 0x0405
CLASS_NAME = "CatEdgeSample"
MIN_FEET = 112
LOG_PATH = cats.ROOT / "small-cats.log"
SKIP_CLASS = {
    "Progman",
    "WorkerW",
    "CatPetSprite",
    CLASS_NAME,
    "Windows.UI.Core.CoreWindow",
    "NotifyIconOverflowWindow",
    "TopLevelWindowForOverflowXamlIsland",
}
TRAY_CLASS = {"Shell_TrayWnd", "Shell_SecondaryTrayWnd"}

APP = None


def log(text: str) -> None:
    try:
        with LOG_PATH.open("a", encoding="utf-8") as handle:
            handle.write(text.rstrip() + "\n")
    except OSError:
        pass


def bind_extra() -> None:
    user32.EnumWindows.argtypes = [ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM), wintypes.LPARAM]
    user32.EnumWindows.restype = wintypes.BOOL
    user32.IsWindowVisible.argtypes = [wintypes.HWND]
    user32.IsWindowVisible.restype = wintypes.BOOL
    user32.IsIconic.argtypes = [wintypes.HWND]
    user32.IsIconic.restype = wintypes.BOOL
    user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    user32.GetAncestor.restype = wintypes.HWND
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(cats.RECT)]
    user32.GetWindowRect.restype = wintypes.BOOL
    user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetClassNameW.restype = ctypes.c_int
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    user32.MonitorFromWindow.restype = wintypes.HMONITOR
    user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    user32.FindWindowW.restype = wintypes.HWND
    user32.GetCapture.restype = wintypes.HWND
    user32.LoadImageW.argtypes = [
        wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
        ctypes.c_int, ctypes.c_int, wintypes.UINT,
    ]
    user32.LoadImageW.restype = wintypes.HANDLE
    get_long = getattr(user32, "GetWindowLongPtrW", user32.GetWindowLongW)
    set_long = getattr(user32, "SetWindowLongPtrW", user32.SetWindowLongW)
    get_long.argtypes = [wintypes.HWND, ctypes.c_int]
    get_long.restype = ctypes.c_ssize_t
    set_long.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
    set_long.restype = ctypes.c_ssize_t
    dwmapi.DwmGetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
    dwmapi.DwmGetWindowAttribute.restype = ctypes.c_long
    bind_extra.get_long = get_long
    bind_extra.set_long = set_long


def exstyle(hwnd: int) -> int:
    return int(bind_extra.get_long(hwnd, GWL_EXSTYLE))


def set_click_through(hwnd: int, enabled: bool) -> None:
    current = exstyle(hwnd)
    updated = (current | WS_EX_TRANSPARENT) if enabled else (current & ~WS_EX_TRANSPARENT)
    if updated == current:
        return
    bind_extra.set_long(hwnd, GWL_EXSTYLE, updated)
    user32.SetWindowPos(
        hwnd, None, 0, 0, 0, 0,
        cats.SWP_NOMOVE | cats.SWP_NOSIZE | cats.SWP_NOZORDER | cats.SWP_NOACTIVATE | SWP_FRAMECHANGED,
    )


def class_name(hwnd: int) -> str:
    buffer = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buffer, 256)
    return buffer.value


def window_bounds(hwnd: int) -> tuple[int, int, int, int] | None:
    rect = cats.RECT()
    if dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_EXTENDED_FRAME_BOUNDS, ctypes.byref(rect), ctypes.sizeof(rect)) != 0:
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return None
    if rect.right - rect.left < 40 or rect.bottom - rect.top < 40:
        return None
    return rect.left, rect.top, rect.right, rect.bottom


def cloaked(hwnd: int) -> bool:
    value = wintypes.DWORD()
    if dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, ctypes.byref(value), ctypes.sizeof(value)) != 0:
        return False
    return value.value != 0


def monitor_top_at(x: float, y: float) -> int:
    info = cats.MONITORINFO()
    info.cbSize = ctypes.sizeof(cats.MONITORINFO)
    monitor = user32.MonitorFromPoint(cats.POINT(int(x), int(y)), cats.MONITOR_DEFAULTTONEAREST)
    if monitor and user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
        return info.rcMonitor.top
    return 0


def virtual_screen() -> tuple[int, int, int, int]:
    x = user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
    y = user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
    return x, y, x + user32.GetSystemMetrics(SM_CXVIRTUALSCREEN), y + user32.GetSystemMetrics(SM_CYVIRTUALSCREEN)


def fullscreen_foreground(own: set[int]) -> bool:
    hwnd = user32.GetForegroundWindow()
    if not hwnd or int(hwnd) in own:
        return False
    if class_name(hwnd) in SKIP_CLASS or user32.IsIconic(hwnd):
        return False
    rect = cats.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        return False
    info = cats.MONITORINFO()
    info.cbSize = ctypes.sizeof(cats.MONITORINFO)
    monitor = user32.MonitorFromWindow(hwnd, 2)
    if not monitor or not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
        return False
    box = info.rcMonitor
    return (
        rect.left <= box.left + 2
        and rect.top <= box.top + 2
        and rect.right >= box.right - 2
        and rect.bottom >= box.bottom - 2
    )


class Ledge:
    def __init__(self, hwnd: int, kind: str, x1: int, x2: int, y: int):
        self.hwnd = int(hwnd)
        self.kind = kind
        self.x1 = int(x1)
        self.x2 = int(x2)
        self.y = int(y)

    @property
    def key(self) -> tuple:
        return (self.kind, self.hwnd)

    def clamp(self, x: float, margin: int = 18) -> float:
        left = self.x1 + margin
        right = self.x2 - margin
        if right < left:
            return (self.x1 + self.x2) / 2
        return min(max(x, left), right)

    def contains(self, x: float, pad: int = 0) -> bool:
        return self.x1 - pad <= x <= self.x2 + pad


def scan_ledges(own: set[int]) -> list[Ledge]:
    found: list[Ledge] = []

    def consider(hwnd, _lparam) -> bool:
        hwnd = int(hwnd)
        if hwnd in own or not user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
            return True
        if int(user32.GetAncestor(hwnd, GA_ROOT)) != hwnd:
            return True
        name = class_name(hwnd)
        if cloaked(hwnd):
            return True
        bounds = window_bounds(hwnd)
        if bounds is None:
            return True
        left, top, right, bottom = bounds
        if name in TRAY_CLASS:
            if (bottom - top) < (right - left):
                found.append(Ledge(hwnd, "taskbar", left + 8, right - 8, top))
            return True
        if name in SKIP_CLASS or exstyle(hwnd) & WS_EX_TOOLWINDOW:
            return True
        if right - left < 220 or bottom - top < 120:
            return True
        # A cat this tall needs the whole body below the top of the screen.
        if top < monitor_top_at((left + right) / 2, top) + MIN_FEET:
            return True
        found.append(Ledge(hwnd, "window", left, right, top))
        return True

    callback = user32.EnumWindows.argtypes[0](consider)
    user32.EnumWindows(callback, 0)
    if not any(ledge.kind == "taskbar" for ledge in found):
        for tray_name in TRAY_CLASS:
            tray = user32.FindWindowW(tray_name, None)
            if not tray:
                continue
            bounds = window_bounds(tray)
            if bounds is None:
                continue
            left, top, right, bottom = bounds
            if (bottom - top) < (right - left):
                found.append(Ledge(tray, "taskbar", left + 8, right - 8, top))
    taskbars = [ledge for ledge in found if ledge.kind == "taskbar"]
    windows = []
    for ledge in found:
        if ledge.kind != "window":
            continue
        if any(abs(ledge.y - other.y) < 10 and abs(ledge.x1 - other.x1) < 16 and abs(ledge.x2 - other.x2) < 16 for other in windows):
            continue
        windows.append(ledge)
    if not taskbars:
        _x, _y, right, bottom = virtual_screen()
        taskbars.append(Ledge(0, "taskbar", 0, right, bottom - 48))
    return taskbars + windows


def font(size: int) -> ImageFont.ImageFont:
    return ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", size)


def draw_mug() -> Image.Image:
    image = Image.new("RGBA", (36, 32), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((4, 8, 26, 30), 4, fill=(248, 248, 248, 255), outline=(170, 170, 170, 255))
    draw.arc((20, 12, 34, 26), -70, 70, fill=(190, 190, 190, 255), width=2)
    draw.ellipse((8, 8, 22, 14), fill=(122, 74, 42, 255))
    return image


def draw_plant() -> Image.Image:
    image = Image.new("RGBA", (40, 46), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.polygon([(14, 26), (8, 44), (32, 44), (26, 26)], fill=(190, 118, 72, 255))
    draw.ellipse((2, 14, 22, 34), fill=(62, 145, 72, 255))
    draw.ellipse((16, 4, 38, 28), fill=(86, 168, 78, 255))
    return image


def draw_yarn() -> Image.Image:
    image = Image.new("RGBA", (22, 22), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((1, 1, 20, 20), fill=(214, 86, 112, 255))
    draw.arc((4, 4, 16, 16), 30, 320, fill=(255, 214, 220, 255), width=2)
    return image


def draw_laser() -> Image.Image:
    image = Image.new("RGBA", (18, 18), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((1, 1, 16, 16), fill=(255, 48, 48, 210))
    draw.ellipse((6, 6, 11, 11), fill=(255, 230, 230, 255))
    return image


def draw_notice() -> Image.Image:
    text = "Small cats    click to pat    drag to move    double-click to nap    right-click to close"
    face = font(15)
    width = int(face.getlength(text)) + 28
    image = Image.new("RGBA", (width, 36), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((0, 0, width - 1, 35), 8, fill=(28, 28, 28, 220))
    draw.text((14, 8), text, font=face, fill=(255, 255, 255, 255))
    return image


def with_shadow(sprite: Image.Image) -> Image.Image:
    canvas = Image.new("RGBA", sprite.size, (0, 0, 0, 0))
    oval = Image.new("RGBA", (max(8, int(sprite.width * 0.45)), 8), (0, 0, 0, 0))
    ImageDraw.Draw(oval).ellipse((0, 0, oval.width - 1, oval.height - 1), fill=(0, 0, 0, 70))
    oval = oval.filter(ImageFilter.GaussianBlur(1))
    canvas.alpha_composite(oval, ((sprite.width - oval.width) // 2, sprite.height - oval.height))
    canvas.alpha_composite(sprite, (0, 0))
    return canvas


def crop_feet(frames: list[Image.Image]) -> list[Image.Image]:
    boxes = []
    for frame in frames:
        mask = frame.getchannel("A").point(lambda p: 255 if p > 24 else 0)
        box = mask.getbbox()
        boxes.append(box or (0, 0, frame.width, frame.height))
    left = min(box[0] for box in boxes)
    top = min(box[1] for box in boxes)
    right = max(box[2] for box in boxes)
    bottom = max(box[3] for box in boxes)
    return [with_shadow(frame.crop((left, top, right, bottom))) for frame in frames]


def load_cats() -> list[dict]:
    specs = [
        ("Lil Lil", 22, 0.1, ["3d/lil-walk-a.png", "3d/lil-walk-b.png"], 89, "3d/lil-sit.png", 76, "3d/lil-sleep.png", 46),
        ("Deejay", 28, 0.16, ["3d/dj-walk-a.png", "3d/dj-walk-b.png"], 87, "3d/dj-sit.png", 78, "3d/dj-sleep.png", 46),
        ("D", 34, 0.2, ["3d/d-walk-a.png", "3d/d-walk-b.png"], 87, "3d/d-sit.png", 77, "3d/d-sleep.png", 47),
    ]
    loaded = []
    for name, speed, hoppy, walk, walk_h, sit, sit_h, sleep, sleep_h in specs:
        loaded.append({
            "name": name,
            "speed": speed,
            "hoppy": hoppy,
            "move": crop_feet(cats.load_pose(walk, walk_h)),
            "idle": crop_feet(cats.load_pose([sit], sit_h)),
            "sleep": crop_feet(cats.load_pose([sleep], sleep_h)),
        })
    return loaded


class Actor:
    """A mug, plant, yarn ball, laser dot, or the note."""

    def __init__(self, image: Image.Image):
        self.base = image
        self.image = image
        self.hwnd = 0
        self.window: cats.LayeredWindow | None = None
        self.x = 0.0
        self.y = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.spin = 0.0
        self.falling = False
        self.alive = False
        self.ledge: Ledge | None = None
        self.respawn_at = 0.0
        self.through = False

    def mount(self, host, click_through: bool) -> None:
        self.hwnd = host.make_window(self.base.width, self.base.height)
        self.window = cats.LayeredWindow(self.hwnd)
        self.through = click_through
        if click_through:
            set_click_through(self.hwnd, True)
        host.own.add(int(self.hwnd))

    def place(self, x: float, y: float, image: Image.Image | None = None) -> None:
        shown = image or self.image
        self.image = shown
        if self.window:
            self.window.present(shown, int(x - shown.width / 2), int(y - shown.height))

    def show(self, visible: bool) -> None:
        if self.hwnd:
            user32.ShowWindow(self.hwnd, cats.SW_SHOWNOACTIVATE if visible else SW_HIDE)


class SmallCat:
    def __init__(self, spec: dict):
        self.name = spec["name"]
        self.speed = spec["speed"]
        self.hoppy = spec["hoppy"]
        self.poses = {"move": spec["move"], "idle": spec["idle"], "sleep": spec["sleep"]}
        self.hwnd = 0
        self.window: cats.LayeredWindow | None = None
        self.x = 0.0
        self.y = 0.0
        self.dir = -1
        self.pose = "move"
        self.frame = 0
        self.step_px = 0.0
        self.ledge: Ledge | None = None
        self.state = "walk"
        self.until = 0.0
        self.then = ""
        self.goal: Ledge | None = None
        self.goal_x = 0.0
        self.napping = False
        self.hop_from = (0.0, 0.0)
        self.hop_to = (0.0, 0.0)
        self.hop_t = 0.0
        self.hop_len = 0.4
        self.hearts_until = 0.0
        self.wander_at = 0.0
        self.shown: Image.Image | None = None
        self.left = 0
        self.top = 0
        self.drag_dx = 0.0
        self.drag_dy = 0.0
        self.press_x = 0
        self.press_y = 0
        self.press_moved = False
        self.solid = False
        self.cache: dict = {}

    def mount(self, host) -> None:
        image = self.picture()
        self.hwnd = host.make_window(image.width, image.height)
        self.window = cats.LayeredWindow(self.hwnd)
        host.own.add(int(self.hwnd))
        host.by_hwnd[int(self.hwnd)] = self

    def picture(self) -> Image.Image:
        frames = self.poses[self.pose]
        frame = frames[self.frame % len(frames)]
        key = (self.pose, self.frame % len(frames), self.dir, time.time() < self.hearts_until)
        cached = self.cache.get(key)
        if cached is not None:
            return cached
        image = frame
        if self.dir == 1:
            image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        if key[3]:
            canvas = Image.new("RGBA", (image.width, image.height + 16), (0, 0, 0, 0))
            draw = ImageDraw.Draw(canvas)
            for hx in (image.width // 2 - 10, image.width // 2, image.width // 2 + 10):
                draw.ellipse((hx, 2, hx + 7, 9), fill=(220, 70, 90, 230))
            canvas.alpha_composite(image, (0, 16))
            image = canvas
        self.cache[key] = image
        return image

    def present(self) -> None:
        image = self.picture()
        self.shown = image
        self.left = int(self.x - image.width / 2)
        self.top = int(self.y - image.height)
        if self.window:
            self.window.present(image, self.left, self.top)

    def hit(self, sx: int, sy: int) -> bool:
        image = self.shown
        if image is None:
            return False
        ix = sx - self.left
        iy = sy - self.top
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                x = ix + dx
                y = iy + dy
                if 0 <= x < image.width and 0 <= y < image.height and image.getpixel((x, y))[3] > 24:
                    return True
        return False


class Sample:
    def __init__(self):
        self.cats: list[SmallCat] = []
        self.by_hwnd: dict[int, SmallCat] = {}
        self.own: set[int] = set()
        self.ledges: list[Ledge] = []
        self.controller = 0
        self._wndproc = None
        self._enum = None
        self.tray_added = False
        self.tray = cats.NOTIFYICONDATAW()
        self.hidden = False
        self.notice = Actor(draw_notice())
        self.mug = Actor(draw_mug())
        self.plant = Actor(draw_plant())
        self.yarn = Actor(draw_yarn())
        self.laser = Actor(draw_laser())
        self.notice_until = 0.0
        self.laser_until = 0.0
        self.laser_cat: SmallCat | None = None
        self.still_since = 0.0
        self.still_at = (0, 0)
        self.yarn_until = 0.0
        self.next_yarn = 0.0
        self.scanned_at = 0.0
        self.status_at = 0.0
        self.started = time.time()

    def make_window(self, width: int, height: int) -> int:
        hwnd = user32.CreateWindowExW(
            WS_EX_LAYERED | WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE,
            CLASS_NAME,
            "Small Cats",
            cats.WS_POPUP,
            0, 0, width, height,
            None, None, kernel32.GetModuleHandleW(None), None,
        )
        if not hwnd:
            raise RuntimeError(f"window failed ({kernel32.GetLastError()})")
        user32.ShowWindow(hwnd, cats.SW_SHOWNOACTIVATE)
        return hwnd

    def refresh_ledges(self) -> None:
        self.ledges = scan_ledges(self.own)
        by_key = {ledge.key: ledge for ledge in self.ledges}
        for cat in self.cats:
            if cat.state in ("hop", "drag") or cat.ledge is None:
                if cat.goal is not None:
                    cat.goal = by_key.get(cat.goal.key, cat.goal if cat.goal.kind == "taskbar" else None)
                continue
            fresh = by_key.get(cat.ledge.key)
            if fresh is None:
                cat.ledge = self.taskbar()
                if cat.ledge and cat.state != "sleep":
                    cat.y = cat.ledge.y
                continue
            if cat.state != "sleep":
                cat.y = fresh.y
            else:
                cat.y = fresh.y + int(cat.poses["sleep"][0].height * 0.34)
            cat.x = fresh.clamp(cat.x, 12)
            cat.ledge = fresh
            if cat.goal is not None:
                cat.goal = by_key.get(cat.goal.key)
        for prop in (self.mug, self.plant):
            if prop.falling or not prop.alive or prop.ledge is None:
                continue
            fresh = by_key.get(prop.ledge.key)
            if fresh is None:
                prop.alive = False
                prop.respawn_at = time.time() + 2
                continue
            prop.ledge = fresh
            prop.x = fresh.clamp(prop.x, 16)
            prop.y = fresh.y

    def taskbar(self) -> Ledge | None:
        bars = [ledge for ledge in self.ledges if ledge.kind == "taskbar"]
        return bars[0] if bars else None

    def windows(self) -> list[Ledge]:
        return [ledge for ledge in self.ledges if ledge.kind == "window"]

    def resolve(self, ledge: Ledge | None) -> Ledge | None:
        if ledge is None:
            return None
        for fresh in self.ledges:
            if fresh.key == ledge.key:
                return fresh
        return ledge if ledge.kind == "taskbar" else None

    def begin_hop(self, cat: SmallCat, x: float, y: float, ledge: Ledge | None) -> None:
        cat.hop_from = (cat.x, cat.y)
        cat.hop_to = (x, y)
        cat.hop_t = 0.0
        distance = math.hypot(x - cat.x, y - cat.y)
        cat.hop_len = min(1.6, 0.9 + distance / 280)
        cat.ledge = ledge
        cat.state = "hop"
        cat.pose = "move"
        if abs(x - cat.x) > 4:
            cat.dir = 1 if x > cat.x else -1

    def pursue(self, cat: SmallCat) -> bool:
        goal = self.resolve(cat.goal)
        cat.goal = goal
        if goal is None:
            return False
        if cat.ledge is not None and cat.ledge.key == goal.key:
            return False
        land_x = goal.clamp(cat.goal_x if goal.x1 <= cat.goal_x <= goal.x2 else cat.x, 16)
        if cat.ledge is not None and goal.contains(cat.x, 24):
            if -90 <= goal.y - cat.y <= 180:
                self.begin_hop(cat, goal.clamp(cat.x, 16), goal.y, goal)
                return True
        step = self.between(cat, goal)
        if step is not None:
            self.begin_hop(cat, step.clamp(cat.x, 16), step.y, step)
            return True
        gap = goal.y - cat.y
        frac = min(1.0, 90 / max(1.0, abs(gap)))
        step_x = cat.x + (land_x - cat.x) * frac
        step_y = cat.y + gap * frac
        self.begin_hop(cat, step_x, step_y, goal if frac >= 0.999 else None)
        return True

    def between(self, cat: SmallCat, goal: Ledge) -> Ledge | None:
        low, high = sorted((cat.y, goal.y))
        best = None
        best_gap = 1e9
        current = cat.ledge.key if cat.ledge is not None else None
        for ledge in self.windows():
            if ledge.key == current or ledge.key == goal.key:
                continue
            if not (low + 36 < ledge.y < high - 24):
                continue
            if ledge.x2 < cat.x - 200 or ledge.x1 > cat.x + 200:
                continue
            gap = abs(ledge.y - cat.y)
            if gap < best_gap:
                best = ledge
                best_gap = gap
        return best

    def walk_toward(self, cat: SmallCat, target: float, dt: float) -> bool:
        if cat.ledge is None:
            return False
        target = cat.ledge.clamp(target, 12)
        if abs(cat.x - target) <= 3:
            cat.x = target
            return True
        cat.dir = 1 if target > cat.x else -1
        cat.pose = "move"
        step = cat.speed * dt
        cat.x += cat.dir * step
        if (cat.dir > 0 and cat.x > target) or (cat.dir < 0 and cat.x < target):
            cat.x = target
        self.advance_frame(cat, step)
        return abs(cat.x - target) <= 3

    def advance_frame(self, cat: SmallCat, distance: float) -> None:
        cat.step_px += distance
        if cat.step_px >= max(8, cat.speed * 0.5):
            cat.frame = (cat.frame + 1) % len(cat.poses["move"])
            cat.step_px = 0

    def sit(self, cat: SmallCat, seconds: float, then: str = "") -> None:
        cat.state = "sit"
        cat.pose = "idle"
        cat.frame = 0
        cat.until = time.time() + seconds
        cat.then = then

    def start_sleep(self, cat: SmallCat) -> None:
        bar = self.taskbar()
        if bar is None:
            return
        cat.ledge = bar
        cat.x = bar.clamp(cat.x, 20)
        cat.y = bar.y + int(cat.poses["sleep"][0].height * 0.34)
        cat.state = "sleep"
        cat.pose = "sleep"
        cat.frame = 0
        cat.napping = False
        cat.goal = None
        cat.until = time.time() + random.uniform(8, 14)

    def land(self, cat: SmallCat, x: float, y: float) -> None:
        chosen = None
        best = 1e9
        for ledge in self.ledges:
            if not ledge.contains(x, 30):
                continue
            drop = ledge.y - y
            if -20 <= drop < best:
                best = drop
                chosen = ledge
        if chosen is None:
            chosen = self.taskbar()
        cat.ledge = chosen
        if chosen is None:
            cat.x, cat.y = x, y
            cat.state = "walk"
            return
        cat.x = chosen.clamp(x, 12)
        cat.y = chosen.y
        if chosen.kind == "taskbar":
            self.start_sleep(cat)
            return
        self.sit(cat, random.uniform(0.4, 1.1))

    def separate(self) -> None:
        for i, cat in enumerate(self.cats):
            if cat.state not in ("walk", "sit") or cat.ledge is None:
                continue
            for other in self.cats[i + 1:]:
                if other.ledge is None or other.ledge.key != cat.ledge.key or other.state not in ("walk", "sit"):
                    continue
                gap = other.x - cat.x
                if abs(gap) > 52:
                    continue
                push = (52 - abs(gap)) * 0.5
                if gap >= 0:
                    cat.x -= push
                    other.x += push
                else:
                    cat.x += push
                    other.x -= push
                cat.x = cat.ledge.clamp(cat.x, 8)
                other.x = other.ledge.clamp(other.x, 8)
                if cat.state == "walk" and other.state == "walk" and cat.dir != other.dir and abs(gap) < 30:
                    if cat.goal is None:
                        cat.dir *= -1
                    if other.goal is None:
                        other.dir *= -1

    def tick_cat(self, cat: SmallCat, dt: float, now: float) -> None:
        if cat.state == "drag":
            sx, sy = cats.cursor_pos()
            cat.x = sx - cat.drag_dx
            cat.y = max(sy - cat.drag_dy, monitor_top_at(sx, sy) + MIN_FEET)
            cat.pose = "idle"
            return
        if cat.state == "hop":
            cat.hop_t = min(1.0, cat.hop_t + dt / max(0.2, cat.hop_len))
            t = cat.hop_t
            ease = t * t * (3 - 2 * t)
            cat.x = cat.hop_from[0] + (cat.hop_to[0] - cat.hop_from[0]) * ease
            cat.y = cat.hop_from[1] + (cat.hop_to[1] - cat.hop_from[1]) * ease
            cat.y -= math.sin(t * math.pi) * 8
            cat.y = max(cat.y, monitor_top_at(cat.x, cat.y) + MIN_FEET - 8)
            self.advance_frame(cat, cat.speed * dt)
            if t >= 1:
                cat.x, cat.y = cat.hop_to
                cat.state = "walk"
                cat.pose = "move"
                if cat.ledge is not None:
                    cat.ledge = self.resolve(cat.ledge) or cat.ledge
                    cat.y = cat.ledge.y
                    cat.x = cat.ledge.clamp(cat.x, 12)
            return
        if cat.state == "pet":
            cat.pose = "idle"
            if now >= cat.until:
                cat.state = "walk"
            return
        if cat.state == "sleep":
            if now >= cat.until:
                bar = cat.ledge or self.taskbar()
                if bar is not None:
                    cat.y = bar.y
                    cat.ledge = bar
                windows = self.windows()
                if windows:
                    dest = min(windows, key=lambda ledge: abs(ledge.y - cat.y))
                    cat.goal = dest
                    cat.goal_x = dest.clamp((dest.x1 + dest.x2) / 2, 16)
                    cat.napping = False
                    cat.state = "walk"
                    cat.pose = "move"
                else:
                    cat.until = now + 4
            return
        if cat.state == "sit":
            cat.pose = "idle"
            self.watch(cat)
            if now < cat.until:
                return
            cat.state = "walk"
            if cat.then == "flip":
                cat.dir *= -1
            cat.then = ""
        if self.yarn.alive and cat.ledge is not None and self.yarn.ledge is not None and cat.ledge.key == self.yarn.ledge.key:
            if self.walk_toward(cat, self.yarn.x, dt):
                self.yarn.alive = False
                self.yarn_until = 0
                self.next_yarn = now + 14
                self.sit(cat, 1.2)
            return
        if cat.goal is not None:
            if self.pursue(cat):
                return
            if cat.ledge is not None and self.walk_toward(cat, cat.goal_x, dt):
                arrived = cat.goal
                cat.goal = None
                if cat.napping and arrived is not None and arrived.kind == "taskbar":
                    self.start_sleep(cat)
                else:
                    self.sit(cat, random.uniform(1.4, 3.2))
            return
        if cat.ledge is None:
            self.land(cat, cat.x, cat.y)
            return
        if now >= cat.wander_at:
            cat.wander_at = now + random.uniform(14, 26)
            self.pick_goal(cat)
            if cat.goal is not None:
                return
        nxt = cat.x + cat.dir * cat.speed * dt
        if nxt < cat.ledge.x1 + 14 or nxt > cat.ledge.x2 - 14:
            cat.x = cat.ledge.clamp(cat.x, 14)
            self.sit(cat, random.uniform(0.45, 1.0), "flip")
            return
        cat.x = nxt
        cat.pose = "move"
        self.advance_frame(cat, cat.speed * dt)
        self.maybe_cross(cat, now)

    def watch(self, cat: SmallCat) -> None:
        if cat.ledge is None or cat.ledge.kind != "window":
            return
        sx, sy = cats.cursor_pos()
        if cat.ledge.contains(sx, 0) and sy > cat.ledge.y:
            cat.dir = -1 if sx < cat.x else 1

    def pick_goal(self, cat: SmallCat) -> None:
        roll = random.random()
        bar = self.taskbar()
        windows = self.windows()
        if bar is not None and roll < 0.08:
            cat.napping = True
            cat.goal = bar
            cat.goal_x = random.uniform(bar.x1 + 40, max(bar.x1 + 41, bar.x2 - 40))
            return
        if windows and roll < 0.08 + cat.hoppy:
            dest = random.choice(windows)
            if cat.ledge is not None and dest.key == cat.ledge.key and len(windows) > 1:
                dest = random.choice([ledge for ledge in windows if ledge.key != cat.ledge.key])
            cat.napping = False
            cat.goal = dest
            cat.goal_x = random.uniform(dest.x1 + 20, max(dest.x1 + 21, dest.x2 - 20))

    def maybe_cross(self, cat: SmallCat, now: float) -> None:
        if now < getattr(cat, "cross_at", 0):
            return
        cat.cross_at = now + random.uniform(8, 14)
        if random.random() > cat.hoppy:
            return
        choices = [
            ledge for ledge in self.windows()
            if cat.ledge is not None and ledge.key != cat.ledge.key and ledge.contains(cat.x, 10)
            and -90 <= ledge.y - cat.y <= 180 and abs(ledge.y - cat.y) > 28
        ]
        if not choices:
            return
        dest = min(choices, key=lambda ledge: abs(ledge.y - cat.y))
        cat.napping = False
        cat.goal = dest
        cat.goal_x = dest.clamp(cat.x, 16)

    def knockables(self, dt: float, now: float) -> None:
        bottom = virtual_screen()[3]
        for prop in (self.mug, self.plant):
            if prop.falling:
                prop.vy += 980 * dt
                prop.x += prop.vx * dt
                prop.y += prop.vy * dt
                prop.spin += 160 * dt
                spun = prop.base.rotate(prop.spin, expand=True, resample=Image.Resampling.BICUBIC)
                prop.place(prop.x, prop.y, spun)
                if prop.y > bottom + 30:
                    prop.falling = False
                    prop.alive = False
                    prop.show(False)
                    prop.respawn_at = now + 12
                continue
            if not prop.alive and now >= prop.respawn_at:
                self.seat_prop(prop)
            if not prop.alive:
                continue
            for cat in self.cats:
                if cat.state != "walk" or cat.ledge is None or prop.ledge is None:
                    continue
                if cat.ledge.key == prop.ledge.key and abs(cat.x - prop.x) < 28 and abs(cat.y - prop.y) < 30:
                    prop.falling = True
                    prop.vx = 70 if cat.dir > 0 else -70
                    prop.vy = -80
                    prop.ledge = None
                    break

    def seat_prop(self, prop: Actor) -> None:
        windows = sorted(self.windows(), key=lambda ledge: ledge.x2 - ledge.x1, reverse=True)
        if not windows:
            prop.alive = False
            prop.show(False)
            return
        used = {other.ledge.key for other in (self.mug, self.plant) if other is not prop and other.alive and other.ledge}
        ledge = next((item for item in windows if item.key not in used), windows[0])
        prop.ledge = ledge
        prop.alive = True
        prop.falling = False
        prop.spin = 0
        slot = 0.78 if prop is self.mug else 0.28
        prop.x = ledge.x1 + (ledge.x2 - ledge.x1) * slot
        prop.y = ledge.y
        prop.image = prop.base
        prop.show(True)
        prop.place(prop.x, prop.y, prop.base)

    def tick_yarn(self, dt: float, now: float) -> None:
        if not self.yarn.alive:
            if now >= self.next_yarn:
                windows = self.windows()
                if not windows:
                    self.next_yarn = now + 6
                    return
                ledge = random.choice(windows)
                self.yarn.ledge = ledge
                self.yarn.x = ledge.clamp(random.uniform(ledge.x1, ledge.x2), 20)
                self.yarn.y = ledge.y
                self.yarn.vx = random.choice((-18, 18))
                self.yarn.alive = True
                self.yarn_until = now + 12
                self.yarn.show(True)
            return
        ledge = self.resolve(self.yarn.ledge)
        if ledge is None or now >= self.yarn_until:
            self.yarn.alive = False
            self.yarn.show(False)
            self.next_yarn = now + 10
            return
        self.yarn.ledge = ledge
        self.yarn.x += self.yarn.vx * dt
        if self.yarn.x < ledge.x1 + 16 or self.yarn.x > ledge.x2 - 16:
            self.yarn.vx *= -1
            self.yarn.x = ledge.clamp(self.yarn.x, 16)
        self.yarn.y = ledge.y
        self.yarn.place(self.yarn.x, self.yarn.y)

    def tick_laser(self, now: float) -> None:
        sx, sy = cats.cursor_pos()
        moved = math.hypot(sx - self.still_at[0], sy - self.still_at[1])
        if moved > 12:
            self.still_since = now
            self.still_at = (sx, sy)
        near = None
        for ledge in self.windows():
            if ledge.contains(sx, 8) and -64 <= sy - ledge.y <= 6:
                near = ledge
                break
        hovering_cat = any(cat.hit(sx, sy) for cat in self.cats)
        if near is not None and not hovering_cat and now - self.still_since > 0.55:
            self.laser_until = now + 0.9
            self.laser.x = sx
            self.laser.y = sy - 16
            self.laser.alive = True
            self.laser.show(True)
            self.laser.place(self.laser.x, self.laser.y + 8)
            if self.laser_cat is None or self.laser_cat.goal is None:
                reachable = [
                    cat for cat in self.cats
                    if cat.state not in ("drag", "sleep", "pet")
                ]
                if reachable:
                    self.laser_cat = min(reachable, key=lambda cat: abs(cat.x - sx) + abs(cat.y - near.y))
                    self.laser_cat.goal = near
                    self.laser_cat.goal_x = sx
                    self.laser_cat.napping = False
                    if self.laser_cat.state in ("sit", "sleep"):
                        self.laser_cat.state = "walk"
        if now >= self.laser_until and self.laser.alive:
            self.laser.alive = False
            self.laser.show(False)
            self.laser_cat = None

    def hover(self) -> None:
        sx, sy = cats.cursor_pos()
        hit = None
        for cat in self.cats:
            if cat.state == "drag":
                hit = cat
                break
            if cat.hit(sx, sy):
                hit = cat
        for cat in self.cats:
            solid = cat is hit or cat.state == "drag"
            if solid != cat.solid:
                set_click_through(cat.hwnd, not solid)
                cat.solid = solid
            if cat is hit and cat.state != "drag":
                user32.SetWindowPos(cat.hwnd, cats.HWND_TOPMOST, 0, 0, 0, 0, cats.SWP_NOMOVE | cats.SWP_NOSIZE | cats.SWP_NOACTIVATE)

    def tick(self) -> None:
        now = time.time()
        if now - self.scanned_at > 0.35:
            self.scanned_at = now
            self.refresh_ledges()
        hiding = fullscreen_foreground(self.own)
        if hiding != self.hidden:
            self.hidden = hiding
            for cat in self.cats:
                user32.ShowWindow(cat.hwnd, SW_HIDE if hiding else cats.SW_SHOWNOACTIVATE)
            for actor in (self.mug, self.plant, self.yarn, self.laser, self.notice):
                actor.show(False if hiding or not actor.alive else True)
            log("hide" if hiding else "show")
        if hiding:
            return
        dt = 0.033
        for cat in self.cats:
            self.tick_cat(cat, dt, now)
        self.separate()
        self.knockables(dt, now)
        self.tick_yarn(dt, now)
        self.tick_laser(now)
        for prop in (self.mug, self.plant):
            if prop.alive and not prop.falling:
                prop.place(prop.x, prop.y, prop.base)
        for cat in self.cats:
            cat.present()
        self.hover()
        if self.notice.alive and now >= self.notice_until:
            self.notice.alive = False
            self.notice.show(False)
        if now < self.started + 8 and now >= self.status_at:
            self.status_at = now + 1.5
            bits = [f"{cat.name}:{cat.state}@{int(cat.x)},{int(cat.y)}" for cat in self.cats]
            log(f"ledges {len(self.windows())} " + " ".join(bits))

    def on_down(self, cat: SmallCat) -> None:
        sx, sy = cats.cursor_pos()
        cat.press_x, cat.press_y = sx, sy
        cat.press_moved = False
        cat.drag_dx = sx - cat.x
        cat.drag_dy = sy - cat.y
        user32.SetCapture(cat.hwnd)

    def on_move(self, cat: SmallCat) -> None:
        if user32.GetCapture() != cat.hwnd:
            return
        sx, sy = cats.cursor_pos()
        if abs(sx - cat.press_x) + abs(sy - cat.press_y) > 5:
            cat.press_moved = True
            cat.state = "drag"
            cat.goal = None
            cat.napping = False

    def on_up(self, cat: SmallCat) -> None:
        user32.ReleaseCapture()
        if cat.state == "drag":
            self.land(cat, cat.x, cat.y)
            return
        if not cat.press_moved:
            cat.state = "pet"
            cat.pose = "idle"
            cat.goal = None
            cat.until = time.time() + 1.2
            cat.hearts_until = cat.until

    def on_double(self, cat: SmallCat) -> None:
        bar = self.taskbar()
        if bar is None:
            return
        cat.napping = True
        cat.goal = bar
        cat.goal_x = bar.clamp(cat.x, 30)
        cat.state = "walk"
        cat.pose = "move"
        cat.until = 0

    def place_cats(self) -> None:
        windows = self.windows()
        bar = self.taskbar()
        home = windows[0] if windows else bar
        if home is None:
            raise RuntimeError("no place to stand")
        sx, sy = cats.cursor_pos()
        under = [ledge for ledge in windows if ledge.contains(sx, 40) and ledge.y <= sy]
        if under:
            home = min(under, key=lambda ledge: sy - ledge.y)
        span = home.x2 - home.x1
        for index, cat in enumerate(self.cats):
            cat.ledge = home
            cat.x = home.clamp(home.x1 + span * (index + 1) / (len(self.cats) + 1), 16)
            cat.y = home.y
            cat.dir = -1 if index % 2 == 0 else 1
            cat.wander_at = time.time() + 8 + index
            cat.present()

    def create(self) -> None:
        instance = kernel32.GetModuleHandleW(None)
        cursor = user32.LoadCursorW(None, ctypes.cast(cats.IDC_HAND, wintypes.LPCWSTR))
        wc = cats.WNDCLASSW()
        wc.style = cats.CS_DBLCLKS
        wc.lpfnWndProc = cats.WNDPROC(wndproc)
        wc.hInstance = instance
        wc.hCursor = cursor
        wc.lpszClassName = CLASS_NAME
        self._wndproc = wc.lpfnWndProc
        atom = user32.RegisterClassW(ctypes.byref(wc))
        if not atom and kernel32.GetLastError() not in (0, cats.ERROR_CLASS_ALREADY_EXISTS):
            raise RuntimeError(f"RegisterClass failed ({kernel32.GetLastError()})")
        self.controller = self.make_window(1, 1)
        self.own.add(int(self.controller))
        for spec in load_cats():
            cat = SmallCat(spec)
            cat.mount(self)
            self.cats.append(cat)
        for actor in (self.notice, self.mug, self.plant, self.yarn, self.laser):
            actor.mount(self, True)
            actor.show(False)
        self.refresh_ledges()
        self.place_cats()
        self.seat_prop(self.mug)
        self.seat_prop(self.plant)
        self.next_yarn = time.time() + 8
        work = cats.work_area_at(*cats.cursor_pos())
        self.notice.alive = True
        self.notice_until = time.time() + 9
        self.notice.show(True)
        self.notice.place((work[0] + work[2]) / 2, work[1] + 72)
        user32.SetTimer(self.controller, 1, 33, None)
        self.add_tray(instance)
        log(f"ready windows={len(self.windows())} cats={len(self.cats)}")

    def add_tray(self, instance) -> None:
        icon_path = cats.ASSETS / "cats.ico"
        icon = user32.LoadImageW(None, str(icon_path), 1, 0, 0, 0x0010) if icon_path.exists() else None
        if not icon:
            icon = user32.LoadIconW(None, ctypes.cast(cats.IDI_APPLICATION, wintypes.LPCWSTR))
        self.tray.cbSize = ctypes.sizeof(cats.NOTIFYICONDATAW)
        self.tray.hWnd = self.controller
        self.tray.uID = 7
        self.tray.uFlags = cats.NIF_MESSAGE | cats.NIF_ICON | cats.NIF_TIP
        self.tray.uCallbackMessage = WM_TRAY
        self.tray.hIcon = icon
        self.tray.szTip = "Small Cats"
        self.tray_added = bool(shell32.Shell_NotifyIconW(cats.NIM_ADD, ctypes.byref(self.tray)))

    def close(self) -> None:
        if self.tray_added:
            shell32.Shell_NotifyIconW(cats.NIM_DELETE, ctypes.byref(self.tray))
            self.tray_added = False
        user32.PostQuitMessage(0)


def wndproc(hwnd, msg, wparam, lparam):
    app = APP
    if app is None:
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)
    cat = app.by_hwnd.get(int(hwnd))
    if msg == WM_TIMER:
        try:
            app.tick()
        except Exception:
            log(traceback.format_exc())
        return 0
    if msg == WM_MOUSEACTIVATE:
        return MA_NOACTIVATE
    if cat is not None and msg == cats.WM_LBUTTONDOWN:
        app.on_down(cat)
        return 0
    if cat is not None and msg == cats.WM_MOUSEMOVE:
        app.on_move(cat)
        return 0
    if cat is not None and msg == cats.WM_LBUTTONUP:
        app.on_up(cat)
        return 0
    if cat is not None and msg == WM_LBUTTONDBLCLK:
        app.on_double(cat)
        return 0
    if cat is not None and msg == WM_RBUTTONUP:
        app.close()
        return 0
    if msg == WM_TRAY and lparam in (WM_RBUTTONUP, cats.WM_LBUTTONUP):
        app.close()
        return 0
    if msg == WM_DESTROY and int(hwnd) == int(app.controller):
        user32.PostQuitMessage(0)
        return 0
    return user32.DefWindowProcW(hwnd, msg, wparam, lparam)


def already_running() -> bool:
    handle = kernel32.CreateMutexW(None, False, "Local\\RazCatPetsWindowSample")
    if kernel32.GetLastError() == cats.ERROR_ALREADY_EXISTS:
        return True
    already_running.handle = handle
    return False


def main() -> None:
    global APP
    LOG_PATH.write_text("", encoding="utf-8")
    if already_running():
        user32.MessageBoxW(None, "Small Cats is already running.\nRight-click a small cat, or its tray icon, to close it.", "Small Cats", 0)
        return
    bind_extra()
    APP = Sample()
    APP.create()
    message = wintypes.MSG()
    while True:
        code = user32.GetMessageW(ctypes.byref(message), None, 0, 0)
        if code <= 0:
            break
        user32.TranslateMessage(ctypes.byref(message))
        user32.DispatchMessageW(ctypes.byref(message))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log(traceback.format_exc())
        traceback.print_exc()
        sys.exit(1)

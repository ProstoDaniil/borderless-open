# -*- coding: utf-8 -*-
"""Borderless Open 1.4.2 — хоткей для растягивания + ярлыки для ядер и приоритета.
Python 3.9+. pip install customtkinter pystray pillow"""

import ctypes
import ctypes.wintypes as wt
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
import winsound
import winreg

import customtkinter as ctk

try:
    import pystray
    from PIL import Image, ImageDraw
    TRAY_OK = True
except Exception:
    TRAY_OK = False

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

u32 = ctypes.windll.user32
k32 = ctypes.windll.kernel32

VERSION = "1.4.2"
APP_TITLE = f"Borderless Open {VERSION}"

BG = "#0f1115"
CARD = "#16191f"
ROW = "#1d222a"
DARK = "#252b35"
EDGE = "#333b47"
TAB_SEL = "#3d4653"
ACCENT = "#e8eaee"
ACCENT_HOVER = "#cfd4db"
ON_ACCENT = "#15171b"
TEXT = "#f2f3f5"
DIM = "#b9c0cb"
SECTION = "#d8dce3"
OK_COLOR = "#6ee7a0"
FIELD = "#1f242d"
FIELD_HOVER = "#2a313c"
FIELD_BORDER = "#3b4451"
WHITE = "#ffffff"

GWL_STYLE = -16
WS_CAPTION, WS_THICKFRAME = 0x00C00000, 0x00040000
WS_SYSMENU, WS_MINIMIZEBOX, WS_MAXIMIZEBOX = 0x00080000, 0x00020000, 0x00010000
WS_POPUP, WS_VISIBLE = 0x80000000, 0x10000000
SWP_NOSIZE, SWP_NOMOVE, SWP_NOZORDER = 0x0001, 0x0002, 0x0004
SWP_SHOWWINDOW, SWP_FRAMECHANGED = 0x0040, 0x0020
MONITOR_DEFAULTTONEAREST = 2
WM_HOTKEY, PM_REMOVE = 0x0312, 0x0001
MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_NOREPEAT = 0x1, 0x2, 0x4, 0x4000
HWND_TOP = 0
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
PROCESS_QUERY_INFORMATION, PROCESS_SET_INFORMATION = 0x0400, 0x0200
CREATE_NO_WINDOW = 0x08000000
TH32CS_SNAPTHREAD = 0x4
TH32CS_SNAPPROCESS = 0x2
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_REG = "BorderlessOpen"
PRIORITY = {"normal": 0x00000020, "above": 0x00008000, "high": 0x00000080}

u32.GetForegroundWindow.restype = wt.HWND
u32.GetWindowLongW.argtypes = [wt.HWND, ctypes.c_int]
u32.GetWindowLongW.restype = ctypes.c_uint32
u32.SetWindowLongW.argtypes = [wt.HWND, ctypes.c_int, ctypes.c_uint32]
u32.SetWindowLongW.restype = ctypes.c_uint32
u32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int,
                             ctypes.c_int, ctypes.c_int, ctypes.c_uint]
u32.MonitorFromWindow.argtypes = [wt.HWND, ctypes.c_ulong]
u32.MonitorFromWindow.restype = wt.HMONITOR
k32.OpenProcess.argtypes = [ctypes.c_ulong, wt.BOOL, ctypes.c_ulong]
k32.OpenProcess.restype = wt.HANDLE
k32.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, ctypes.c_ulong,
                                          wt.LPWSTR, ctypes.POINTER(ctypes.c_ulong)]
k32.SetProcessAffinityMask.argtypes = [wt.HANDLE, ctypes.c_size_t]
k32.SetPriorityClass.argtypes = [wt.HANDLE, ctypes.c_ulong]
k32.GetLogicalProcessorInformation.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
k32.CreateToolhelp32Snapshot.argtypes = [ctypes.c_ulong, ctypes.c_ulong]
k32.CreateToolhelp32Snapshot.restype = wt.HANDLE
k32.Thread32First.argtypes = [wt.HANDLE, ctypes.c_void_p]
k32.Thread32Next.argtypes = [wt.HANDLE, ctypes.c_void_p]
k32.Process32First.argtypes = [wt.HANDLE, ctypes.c_void_p]
k32.Process32Next.argtypes = [wt.HANDLE, ctypes.c_void_p]


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_ulong), ("rcMonitor", RECT),
                ("rcWork", RECT), ("dwFlags", ctypes.c_ulong)]


class SLPI(ctypes.Structure):
    _fields_ = [("ProcessorMask", ctypes.c_size_t),
                ("Relationship", ctypes.c_int),
                ("Reserved", ctypes.c_ubyte * 16)]


class THREADENTRY32(ctypes.Structure):
    _fields_ = [("dwSize", ctypes.c_ulong), ("cntUsage", ctypes.c_ulong),
                ("th32ThreadID", ctypes.c_ulong), ("th32OwnerProcessID", ctypes.c_ulong),
                ("tpBasePri", ctypes.c_long), ("tpDeltaPri", ctypes.c_long),
                ("dwFlags", ctypes.c_ulong)]


class PROCESSENTRY32(ctypes.Structure):
    _fields_ = [("dwSize", ctypes.c_ulong), ("cntUsage", ctypes.c_ulong),
                ("th32ProcessID", ctypes.c_ulong), ("th32DefaultHeapID", ctypes.c_size_t),
                ("th32ModuleID", ctypes.c_ulong), ("cntThreads", ctypes.c_ulong),
                ("th32ParentProcessID", ctypes.c_ulong), ("pcPriClassBase", ctypes.c_long),
                ("dwFlags", ctypes.c_ulong), ("szExeFile", ctypes.c_char * 260)]


u32.GetMonitorInfoW.argtypes = [wt.HMONITOR, ctypes.POINTER(MONITORINFO)]
MonitorEnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HMONITOR, wt.HDC,
                                     ctypes.POINTER(RECT), wt.LPARAM)
EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)

VK = {
    "home": 0x24, "end": 0x23, "insert": 0x2D, "delete": 0x2E,
    "pgup": 0x21, "pgdown": 0x22, "space": 0x20, "tab": 0x09, "pause": 0x13,
    "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27,
    **{f"f{i}": 0x6F + i for i in range(1, 13)},
}

FROZEN = getattr(sys, "frozen", False)
BASE = os.path.dirname(sys.executable) if FROZEN else os.path.dirname(os.path.abspath(__file__))

# --- данные в %APPDATA%\BorderlessOpen ---
APPDATA = os.environ.get("APPDATA") or os.path.expanduser("~")
DATA_DIR = os.path.join(APPDATA, "BorderlessOpen")
try:
    os.makedirs(DATA_DIR, exist_ok=True)
except Exception:
    DATA_DIR = BASE
CONFIG = os.path.join(DATA_DIR, "borderless_open.json")
LOG = os.path.join(DATA_DIR, "borderless_log.txt")

# миграция из старого места (рядом с exe/скриптом)
for _old_name, _new_path in (("borderless_open.json", CONFIG),
                             ("borderless_log.txt", LOG)):
    _old = os.path.join(BASE, _old_name)
    if os.path.exists(_old) and not os.path.exists(_new_path):
        try:
            shutil.move(_old, _new_path)
        except Exception:
            pass

SKIP = {"Progman", "Shell_TrayWnd", "WorkerW", "Windows.UI.Core.CoreWindow"}


# ---------------- локализация ----------------
STR = {
    "ru": {
        "subtitle": "borderless без рамки · хоткей + ярлыки",
        "tab_key": "Клавиша", "tab_games": "Ярлыки", "tab_set": "Настройки",
        "active": "АКТИВНОЕ ОКНО", "make": "Сделать borderless", "restore": "Вернуть рамку",
        "hotkey": "ГОРЯЧАЯ КЛАВИША", "ok": "ОК", "recent": "НЕДАВНИЕ",
        "games_hint": "⚙ — ядра и приоритет.\n"
                      "Ярлык только запускает игру и ставит ядра/приоритет.\n"
                      "Растягивание — вручную: Alt+Enter, затем Shift+Home.",
        "add_game": "+ добавить игру",
        "hint_manual": "Порядок вручную: запусти игру → Alt+Enter (оконный режим) → "
                       "Shift+Home. Из эксклюзивного фуллскрина borderless не сработает.",
        "target_exe": "ПРОЦЕСС ИГРЫ", "target_none": "не задан — ищу в папке лаунчера",
        "keep": "Дожимать рамку, если окно её вернуло", "sound": "Звук + тост при срабатывании",
        "tray": "Сворачивать в трей", "no_tray": " (нет pystray)",
        "autostart": "Запускать вместе с Windows", "log": "Открыть папку данных",
        "empty": "пока пусто", "ready": "готово",
        "monitor_hotkey": "МОНИТОР ДЛЯ ХОТКЕЯ", "monitors": "Монитор",
        "auto_mon": "авто (под окном)",
        "pick_window": "переключись на окно игры", "borderless": "borderless",
        "restored": "рамка возвращена", "no_frame": "у окна нет сохранённой рамки",
        "no_window": "окно не найдено", "recent_ok": "применено к недавнему окну",
        "closed": "окно уже закрыто", "shortcut_made": "ярлык создан",
        "shortcut_redone": "ярлык пересоздан", "removed": "удалено",
        "saved": "настройки игры сохранены",
        "hk_active": "клавиша активна: {k}", "hk_busy": "клавиша занята — выбери другую",
        "in_tray": "в трее · хоткей работает", "autostart_fail": "не удалось изменить автозапуск",
        "monitor": "МОНИТОР", "cores": "ЯДРА ПРОЦЕССОРА", "priority": "ПРИОРИТЕТ",
        "keep_always": "Дожимать рамку постоянно", "done": "Готово",
        "all_cores": "все ядра", "no_ht": "без HT — {n} физ.",
        "prio_normal": "обычный", "prio_above": "выше", "prio_high": "высокий",
        "cpu_line": "{p} ядер · {l} потоков · HT/SMT {st}",
        "cpu_phys": "{p} физических ядер · {l} потоков",
        "on": "вкл", "off": "выкл",
        "tray_open": "Открыть", "tray_strip": "Снять рамку", "tray_exit": "Выход",
        "advice_ht": "У тебя {p} ядер / {l} потоков — Hyper-Threading / SMT включён.\n"
                     "Старым движкам это мешает: начни с «без HT — {p} физ.».\n"
                     "Не помогло — {lim} потоков или меньше.",
        "advice_noht": "HT/SMT выключен: {p} ядер = {l} потоков.\n"
                       "Для капризного старого движка начни с {half}.\n"
                       "Больше {lim} потоков старым играм не нужно.",
        "plural1": "{n} ядро", "plural2": "{n} ядра", "plural5": "{n} ядер",
        "all_threads": " (все потоки)",
    },
    "en": {
        "subtitle": "borderless fullscreen · hotkey + shortcuts",
        "tab_key": "Hotkey", "tab_games": "Shortcuts", "tab_set": "Settings",
        "active": "ACTIVE WINDOW", "make": "Make borderless", "restore": "Restore frame",
        "hotkey": "HOTKEY", "ok": "OK", "recent": "RECENT",
        "games_hint": "⚙ — cores and priority.\n"
                      "Shortcut only launches the game and sets cores/priority.\n"
                      "Stretching is manual: Alt+Enter, then Shift+Home.",
        "add_game": "+ add game",
        "hint_manual": "Manual order: launch the game → Alt+Enter (windowed) → "
                       "Shift+Home. Borderless does not work from exclusive fullscreen.",
        "target_exe": "GAME PROCESS", "target_none": "not set — searching launcher folder",
        "keep": "Re-apply frame if window restores it", "sound": "Sound + toast on action",
        "tray": "Minimize to tray", "no_tray": " (pystray missing)",
        "autostart": "Start with Windows", "log": "Open data folder",
        "empty": "empty", "ready": "ready",
        "monitor_hotkey": "HOTKEY MONITOR", "monitors": "Monitor",
        "auto_mon": "auto (window monitor)",
        "pick_window": "switch to the game window", "borderless": "borderless",
        "restored": "frame restored", "no_frame": "no saved frame for this window",
        "no_window": "window not found", "recent_ok": "applied to recent window",
        "closed": "window already closed", "shortcut_made": "shortcut created",
        "shortcut_redone": "shortcut recreated", "removed": "removed",
        "saved": "game settings saved",
        "hk_active": "hotkey active: {k}", "hk_busy": "hotkey is busy — pick another",
        "in_tray": "in tray · hotkey works", "autostart_fail": "could not change autostart",
        "monitor": "MONITOR", "cores": "CPU CORES", "priority": "PRIORITY",
        "keep_always": "Keep re-applying frame", "done": "Done",
        "all_cores": "all cores", "no_ht": "no HT — {n} phys.",
        "prio_normal": "normal", "prio_above": "above normal", "prio_high": "high",
        "cpu_line": "{p} cores · {l} threads · HT/SMT {st}",
        "cpu_phys": "{p} physical cores · {l} threads",
        "on": "on", "off": "off",
        "tray_open": "Open", "tray_strip": "Strip frame", "tray_exit": "Exit",
        "advice_ht": "You have {p} cores / {l} threads — Hyper-Threading / SMT is on.\n"
                     "Old engines hate it: start with «no HT — {p} phys.».\n"
                     "If that fails — {lim} threads or fewer.",
        "advice_noht": "HT/SMT is off: {p} cores = {l} threads.\n"
                       "For a picky old engine start with {half}.\n"
                       "More than {lim} threads is useless for old games.",
        "plural1": "{n} core", "plural2": "{n} cores", "plural5": "{n} cores",
        "all_threads": " (all threads)",
    },
}
LANG = "ru"


def _(key):
    return STR.get(LANG, STR["ru"]).get(key, key)


def plural_core(n):
    if LANG == "ru":
        if n % 10 == 1 and n % 100 != 11:
            return _("plural1").format(n=n)
        if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
            return _("plural2").format(n=n)
        return _("plural5").format(n=n)
    return _("plural1" if n == 1 else "plural5").format(n=n)


# ---------------- CPU ----------------
def cpu_topology():
    need = ctypes.c_ulong(0)
    k32.GetLogicalProcessorInformation(None, ctypes.byref(need))
    if need.value == 0:
        n = os.cpu_count() or 4
        return n, n, []
    buf = (ctypes.c_ubyte * need.value)()
    if not k32.GetLogicalProcessorInformation(buf, ctypes.byref(need)):
        n = os.cpu_count() or 4
        return n, n, []
    items = ctypes.cast(buf, ctypes.POINTER(SLPI))
    cores = [int(items[i].ProcessorMask) for i in range(need.value // ctypes.sizeof(SLPI))
             if items[i].Relationship == 0]
    logical = sum(bin(c).count("1") for c in cores) or (os.cpu_count() or 4)
    return logical, len(cores) or 1, cores


def cpu_name():
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                            r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
            return winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
    except OSError:
        return "CPU"


def core_choices():
    logical, physical, _c = cpu_topology()
    out = [(_("all_cores"), "all")]
    if physical < logical:
        out.append((_("no_ht").format(n=physical), "noht"))
    for n in range(2, logical + 1):
        label = plural_core(n) + (_("all_threads") if n == logical else "")
        out.append((label, f"n{n}"))
    return out


def affinity_mask(code):
    if not code or code == "all":
        return None
    logical, physical, cores = cpu_topology()
    if code == "noht":
        mask = 0
        for c in cores:
            mask |= c & -c
        return mask or None
    try:
        n = int(code[1:])
    except Exception:
        return None
    return (1 << min(n, logical)) - 1


def advice_text():
    logical, physical, _c = cpu_topology()
    limit = min(logical, 8)
    if physical < logical:
        return _("advice_ht").format(p=physical, l=logical, lim=limit)
    return _("advice_noht").format(p=physical, l=logical, lim=limit,
                                  half=plural_core(max(4, logical // 2)))


def count_threads(pid):
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0)
    if not snap or snap == ctypes.c_void_p(-1).value:
        return 0
    total = 0
    try:
        e = THREADENTRY32()
        e.dwSize = ctypes.sizeof(THREADENTRY32)
        ok = k32.Thread32First(snap, ctypes.byref(e))
        while ok:
            if e.th32OwnerProcessID == pid:
                total += 1
            ok = k32.Thread32Next(snap, ctypes.byref(e))
    finally:
        k32.CloseHandle(snap)
    return total


def process_list():
    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    out = []
    if not snap or snap == ctypes.c_void_p(-1).value:
        return out
    try:
        e = PROCESSENTRY32()
        e.dwSize = ctypes.sizeof(PROCESSENTRY32)
        ok = k32.Process32First(snap, ctypes.byref(e))
        while ok:
            name = e.szExeFile.decode("mbcs", "ignore").lower()
            out.append((e.th32ProcessID, e.th32ParentProcessID, name))
            ok = k32.Process32Next(snap, ctypes.byref(e))
    finally:
        k32.CloseHandle(snap)
    return out


def proc_path(pid):
    h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(1024)
        size = ctypes.c_ulong(1024)
        return buf.value if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)) else ""
    finally:
        k32.CloseHandle(h)


def is_descendant(pid, root, parents, depth=6):
    for _i in range(depth):
        pid = parents.get(pid, 0)
        if not pid:
            return False
        if pid == root:
            return True
    return False


def apply_process_settings(pid, mask, priority):
    h = k32.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_SET_INFORMATION, False, pid)
    if not h:
        return False
    try:
        if mask:
            k32.SetProcessAffinityMask(h, ctypes.c_size_t(mask))
        k32.SetPriorityClass(h, PRIORITY.get(priority, PRIORITY["normal"]))
        return True
    finally:
        k32.CloseHandle(h)


def log_line(text):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S  ") + text + "\n")
    except Exception:
        pass


# ---------------- окна ----------------
def monitor_list():
    res = []

    def cb(hmon, hdc, lprc, data):
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(MONITORINFO)
        if u32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
            r = mi.rcMonitor
            res.append({"x": r.left, "y": r.top, "w": r.right - r.left,
                        "h": r.bottom - r.top, "primary": bool(mi.dwFlags & 1)})
        return True

    u32.EnumDisplayMonitors(None, None, MonitorEnumProc(cb), 0)
    res.sort(key=lambda m: (not m["primary"], m["y"], m["x"]))
    for i, m in enumerate(res):
        m["label"] = f"#{i + 1} {m['w']}×{m['h']}" + (" ★" if m["primary"] else "")
    return res


def rect_for(hwnd, mon=None):
    if mon:
        return mon["x"], mon["y"], mon["w"], mon["h"]
    m = u32.MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    u32.GetMonitorInfoW(m, ctypes.byref(mi))
    r = mi.rcMonitor
    return r.left, r.top, r.right - r.left, r.bottom - r.top


def strip_frame(hwnd, mon=None):
    style = u32.GetWindowLongW(hwnd, GWL_STYLE)
    new = style & ~(WS_CAPTION | WS_THICKFRAME | WS_SYSMENU |
                    WS_MINIMIZEBOX | WS_MAXIMIZEBOX) | WS_POPUP | WS_VISIBLE
    u32.SetWindowLongW(hwnd, GWL_STYLE, new)
    x, y, w, h = rect_for(hwnd, mon)
    u32.SetWindowPos(hwnd, HWND_TOP, x, y, w, h, SWP_FRAMECHANGED | SWP_SHOWWINDOW)
    return style


def restore_frame(hwnd, style):
    u32.SetWindowLongW(hwnd, GWL_STYLE, style)
    u32.SetWindowPos(hwnd, HWND_TOP, 0, 0, 0, 0,
                     SWP_FRAMECHANGED | SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER)


def pid_of(hwnd):
    pid = ctypes.c_ulong()
    u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def exe_of(hwnd):
    return proc_path(pid_of(hwnd))


def window_title(hwnd):
    if not hwnd or not u32.IsWindow(hwnd):
        return ""
    n = u32.GetWindowTextLengthW(hwnd)
    if n == 0:
        return ""
    buf = ctypes.create_unicode_buffer(n + 1)
    u32.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value.strip()


# ---------------- конфиг / автозапуск / ярлыки ----------------
def load_config():
    try:
        with open(CONFIG, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_config(data):
    try:
        with open(CONFIG, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def self_command():
    if FROZEN:
        return sys.executable, "", os.path.dirname(sys.executable)
    p = sys.executable
    w = os.path.join(os.path.dirname(p), "pythonw.exe")
    return (w if os.path.exists(w) else p), f'"{os.path.join(BASE, "borderless_open.py")}"', BASE


def autostart_on():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, APP_REG)
            return True
    except OSError:
        return False


def set_autostart(on):
    target, _a, _w = self_command()
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            if on:
                winreg.SetValueEx(k, APP_REG, 0, winreg.REG_SZ, f'"{target}"')
            else:
                try:
                    winreg.DeleteValue(k, APP_REG)
                except OSError:
                    pass
        return True
    except OSError:
        return False


def steam_appid(exe_path):
    low = exe_path.lower()
    i = low.find("steamapps\\common\\")
    if i < 0:
        return None
    common = exe_path[:i] + "steamapps"
    folder = os.path.basename(os.path.dirname(exe_path)).lower()
    try:
        names = [f for f in os.listdir(common) if f.startswith("appmanifest_")]
    except Exception:
        return None
    for f in names:
        try:
            with open(os.path.join(common, f), encoding="utf-8", errors="ignore") as fh:
                if f'"{folder}"' in fh.read().lower():
                    return f.split("_")[1].split(".")[0]
        except Exception:
            continue
    return None


def desktop_dir():
    buf = ctypes.create_unicode_buffer(260)
    ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buf)
    return buf.value


def make_shortcut(game_exe):
    lnk = os.path.join(desktop_dir(),
                       f"{os.path.splitext(os.path.basename(game_exe))[0]} (borderless).lnk")
    target, base_args, workdir = self_command()
    args = (base_args + " " if base_args else "") + f'--launch "{game_exe}"'
    q = lambda s: s.replace("'", "''")
    script = (
        "$w=New-Object -ComObject WScript.Shell;"
        f"$s=$w.CreateShortcut('{q(lnk)}');"
        f"$s.TargetPath='{q(target)}';"
        f"$s.Arguments='{q(args)}';"
        f"$s.WorkingDirectory='{q(workdir)}';"
        f"$s.IconLocation='{q(game_exe)},0';$s.Save()"
    )
    subprocess.run(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", script],
                   creationflags=CREATE_NO_WINDOW)
    return lnk


# ---------------- режим ярлыка: только ядра и приоритет ----------------
def run_launcher(game_exe):
    cfg = load_config()
    game = {}
    for g in cfg.get("games", []):
        if os.path.abspath(g.get("path", "")).lower() == os.path.abspath(game_exe).lower():
            game = g
            break

    mask = affinity_mask(game.get("cores", "all"))
    priority = game.get("priority", "normal")
    target_name = (game.get("target") or "").strip().lower()
    launcher_name = os.path.basename(game_exe).lower()
    folder = os.path.dirname(os.path.abspath(game_exe)).lower()

    already = any(name == launcher_name for _pid, _ppid, name in process_list())
    if not already:
        appid = steam_appid(game_exe)
        try:
            if appid:
                os.startfile(f"steam://rungameid/{appid}")
                log_line(f"{launcher_name}: запуск через steam://{appid}")
            else:
                subprocess.Popen([game_exe], cwd=os.path.dirname(game_exe))
                log_line(f"{launcher_name}: запуск")
        except Exception as exc:
            log_line(f"{launcher_name}: ошибка запуска {exc}")
            return

    tuned = {}
    started = time.time()
    found_once = False
    lost_since = None

    while True:
        procs = process_list()
        parents = {pid: ppid for pid, ppid, _n in procs}
        now = time.time()

        for pid, _ppid, name in procs:
            if pid in tuned or pid == os.getpid():
                continue
            match = False
            if target_name and name == target_name:
                match = True
            elif root_is_descendant := False:
                match = False
            elif name != launcher_name and folder:
                path = proc_path(pid).lower()
                if path.startswith(folder):
                    match = True
            if match:
                ok = apply_process_settings(pid, mask, priority)
                tuned[pid] = now
                found_once = True
                log_line(f"{name}: pid={pid}, cores="
                         f"{'all' if mask is None else bin(mask).count('1')}, "
                         f"priority={priority}, threads={count_threads(pid)}, "
                         f"settings={'ok' if ok else 'failed'}")

        for pid in list(tuned):
            if now - tuned[pid] > 20:
                if apply_process_settings(pid, mask, priority):
                    tuned[pid] = now
                else:
                    tuned.pop(pid, None)

        if tuned:
            lost_since = None
        else:
            if not found_once and now - started > 480:
                log_line(f"{launcher_name}: процесс игры не найден")
                return
            if found_once:
                if lost_since is None:
                    lost_since = now
                elif now - lost_since > 90:
                    log_line(f"{launcher_name}: игра закрыта")
                    return
        time.sleep(1.2)


# ---------------- движок ----------------
def parse_hotkey(combo):
    mods, vk = 0, None
    for p in combo.lower().replace(" ", "").split("+"):
        if p in ("ctrl", "control"):
            mods |= MOD_CONTROL
        elif p == "alt":
            mods |= MOD_ALT
        elif p == "shift":
            mods |= MOD_SHIFT
        elif p in VK:
            vk = VK[p]
        elif len(p) == 1:
            vk = ord(p.upper())
    return mods, vk


class Engine:
    def __init__(self):
        self.original = {}
        self.monitor = {}
        self.events = queue.Queue()
        self.hk_queue = queue.Queue()
        self.hk_id = 0
        self.stop = threading.Event()
        self.game_mask = None
        self.game_priority = "normal"
        self.default_mon = None

    def toggle(self, hwnd, mon=None):
        if not hwnd or not u32.IsWindow(hwnd):
            return _("no_window")
        if hwnd in self.original:
            restore_frame(hwnd, self.original.pop(hwnd))
            self.monitor.pop(hwnd, None)
            return _("restored")
        use = mon if mon is not None else self.default_mon
        self.original[hwnd] = strip_frame(hwnd, use)
        self.monitor[hwnd] = use
        if self.game_mask or self.game_priority != "normal":
            apply_process_settings(pid_of(hwnd), self.game_mask, self.game_priority)
        return _("borderless")

    def hotkey(self, combo):
        mods, vk = parse_hotkey(combo)
        if vk is None:
            self.events.put(("hk_fail", None))
            return
        self.hk_queue.put((mods, vk))

    def hotkey_loop(self):
        while not self.stop.is_set():
            try:
                mods, vk = self.hk_queue.get_nowait()
            except queue.Empty:
                pass
            else:
                if self.hk_id:
                    u32.UnregisterHotKey(None, self.hk_id)
                self.hk_id += 1
                ok = u32.RegisterHotKey(None, self.hk_id, mods | MOD_NOREPEAT, vk)
                self.events.put(("hk_ok" if ok else "hk_fail", None))
            msg = wt.MSG()
            while u32.PeekMessageW(ctypes.byref(msg), None, 0, 0, PM_REMOVE):
                if msg.message == WM_HOTKEY:
                    self.events.put(("hk", self.toggle(u32.GetForegroundWindow())))
            time.sleep(0.03)

    def keepalive_loop(self, enabled):
        while not self.stop.is_set():
            try:
                on = enabled()
            except Exception:
                on = True
            if on:
                for hwnd in list(self.original):
                    if not u32.IsWindow(hwnd):
                        self.original.pop(hwnd, None)
                        self.monitor.pop(hwnd, None)
                        continue
                    if u32.IsIconic(hwnd):
                        continue
                    if u32.GetWindowLongW(hwnd, GWL_STYLE) & WS_CAPTION:
                        strip_frame(hwnd, self.monitor.get(hwnd))
            time.sleep(1.0)


# ---------------- виджеты ----------------
class FieldMenu(ctk.CTkFrame):
    def __init__(self, parent, values, command=None, **kw):
        super().__init__(parent, fg_color=FIELD_BORDER, corner_radius=10)
        self._menu = ctk.CTkOptionMenu(self, values=values, corner_radius=9,
                                       fg_color=FIELD, button_color=FIELD_HOVER,
                                       button_hover_color=FIELD_BORDER,
                                       dropdown_fg_color=CARD,
                                       dropdown_hover_color=FIELD_HOVER,
                                       dropdown_text_color=WHITE, text_color=WHITE,
                                       command=command, **kw)
        self._menu.pack(padx=1, pady=1, fill="both", expand=True)

    def set(self, value):
        self._menu.set(value)

    def get(self):
        return self._menu.get()

    def configure(self, **kw):
        self._menu.configure(**kw)

    config = configure


# ---------------- интерфейс ----------------
ctk.set_appearance_mode("dark")


class App(ctk.CTk):
    def __init__(self, engine):
        super().__init__(fg_color=BG)
        self.engine = engine
        cfg = load_config()
        global LANG
        LANG = cfg.get("lang", "ru")
        self.hotkey = cfg.get("hotkey", "shift+home")
        self.games = self.normalize(cfg.get("games", []))
        self.sound = cfg.get("sound", True)
        self.reapply = cfg.get("reapply", True)
        self.recent = []
        self.hotmon = cfg.get("hotkey_monitor", -1)
        self.geometry(cfg.get("geometry", "400x740+1380+40"))
        self.title(APP_TITLE)
        self.minsize(380, 680)
        self.attributes("-topmost", cfg.get("topmost", True))
        self.tray = None

        self.build_ui()
        self.apply_hotmon()

        self.engine.hotkey(self.hotkey)
        self.after(120, self.pump)
        self.after(450, self.tick)
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.setup_tray()
        if cfg.get("tray", False) and TRAY_OK:
            self.after(700, self.hide)

    @staticmethod
    def normalize(games):
        for g in games:
            cores = g.get("cores", "all")
            if not (cores == "all" or cores == "noht" or
                    (cores.startswith("n") and cores[1:].isdigit())):
                g["cores"] = "all"
            if g.get("priority", "normal") not in PRIORITY:
                g["priority"] = "normal"
            g.setdefault("monitor", 0)
            g.setdefault("reapply", True)
            g.setdefault("target", "")
        return games

    def save(self):
        save_config({"hotkey": self.hotkey, "games": self.games,
                     "topmost": bool(self.attributes("-topmost")),
                     "geometry": self.geometry(), "sound": bool(self.sound),
                     "reapply": bool(self.reapply), "tray": bool(self.tray_var.get()),
                     "lang": LANG, "hotkey_monitor": self.hotmon})

    def apply_hotmon(self):
        mons = monitor_list()
        if 0 <= self.hotmon < len(mons):
            self.engine.default_mon = mons[self.hotmon]
        else:
            self.engine.default_mon = None

    def build_ui(self):
        for w in self.winfo_children():
            w.destroy()

        ctk.CTkFrame(self, height=2, fg_color=TAB_SEL, corner_radius=0).pack(fill="x")

        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", padx=16, pady=(14, 0))
        ctk.CTkLabel(head, text="BORDERLESS", font=ctk.CTkFont(size=19, weight="bold"),
                     text_color=TEXT).pack(side="left")
        ctk.CTkLabel(head, text=" OPEN", font=ctk.CTkFont(size=19, weight="bold"),
                     text_color=DIM).pack(side="left")
        ctk.CTkLabel(head, text=f" {VERSION}", font=ctk.CTkFont(size=11),
                     text_color=DIM).pack(side="left", padx=(6, 0))

        self.pin = ctk.CTkButton(head, text="📌", width=30, height=26,
                                 fg_color=ACCENT if self.attributes("-topmost") else "transparent",
                                 text_color=ON_ACCENT if self.attributes("-topmost") else TEXT,
                                 border_width=0 if self.attributes("-topmost") else 1,
                                 border_color=EDGE, hover_color=ACCENT_HOVER,
                                 command=self.toggle_pin)
        self.pin.pack(side="right", padx=6)

        self.lang_switch = ctk.CTkSegmentedButton(head, values=["RU", "EN"], width=84, height=24,
                                                  font=ctk.CTkFont(size=11, weight="bold"),
                                                  fg_color=ROW, selected_color=TAB_SEL,
                                                  selected_hover_color=DARK,
                                                  unselected_color=ROW,
                                                  unselected_hover_color=DARK,
                                                  text_color=TEXT,
                                                  command=self.set_lang)
        self.lang_switch.set(LANG.upper())
        self.lang_switch.pack(side="right", padx=8)

        ctk.CTkLabel(self, text=_("subtitle"), text_color=DIM,
                     font=ctk.CTkFont(size=13)).pack(anchor="w", padx=16, pady=(2, 6))

        self.tabs = ctk.CTkTabview(self, corner_radius=14, fg_color=CARD,
                                   border_width=1, border_color=EDGE,
                                   segmented_button_selected_color=TAB_SEL,
                                   segmented_button_selected_hover_color=DARK,
                                   segmented_button_unselected_color=ROW,
                                   segmented_button_unselected_hover_color=DARK,
                                   segmented_button_fg_color=ROW, text_color=TEXT)
        self.tabs.pack(fill="both", expand=True, padx=12, pady=6)
        self.tab_key = self.tabs.add(_("tab_key"))
        self.tab_games = self.tabs.add(_("tab_games"))
        self.tab_set = self.tabs.add(_("tab_set"))
        self.build_key_tab()
        self.build_games_tab()
        self.build_set_tab()

        self.status = ctk.CTkLabel(self, text=_("ready"), text_color=OK_COLOR,
                                   font=ctk.CTkFont(size=12))
        self.status.pack(anchor="w", padx=18, pady=(0, 10))
        self.rebuild_games()

    def set_lang(self, value):
        global LANG
        LANG = "en" if value == "EN" else "ru"
        self.save()
        self.build_ui()
        if TRAY_OK and self.tray:
            try:
                self.tray.stop()
            except Exception:
                pass
            self.tray = None
            self.setup_tray()

    def section(self, parent, text):
        ctk.CTkLabel(parent, text=text, text_color=SECTION,
                     font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", pady=(12, 3))

    def primary(self, parent, text, command, **kw):
        return ctk.CTkButton(parent, text=text, height=36, corner_radius=10,
                             fg_color=ACCENT, hover_color=ACCENT_HOVER,
                             text_color=ON_ACCENT, font=ctk.CTkFont(size=13, weight="bold"),
                             command=command, **kw)

    def ghost(self, parent, text, command, **kw):
        return ctk.CTkButton(parent, text=text, height=36, corner_radius=10,
                             fg_color=FIELD, hover_color=FIELD_HOVER,
                             border_width=1, border_color=FIELD_BORDER,
                             text_color=WHITE, command=command, **kw)

    def menu(self, parent, values, **kw):
        return FieldMenu(parent, values, **kw)

    def build_key_tab(self):
        t = self.tab_key
        self.section(t, _("active"))
        self.active = ctk.CTkLabel(t, text="—", anchor="w", wraplength=310, justify="left",
                                   font=ctk.CTkFont(size=15, weight="bold"), text_color=TEXT)
        self.active.pack(anchor="w", pady=(0, 8))

        self.primary(t, _("make"), self.to_borderless).pack(fill="x", pady=3)
        self.ghost(t, _("restore"), self.to_windowed).pack(fill="x", pady=3)

        self.section(t, _("hotkey"))
        row = ctk.CTkFrame(t, fg_color="transparent")
        row.pack(fill="x")
        self.entry = ctk.CTkEntry(row, width=140, height=34, justify="center", corner_radius=8,
                                  fg_color=FIELD, border_color=FIELD_BORDER, border_width=1,
                                  text_color=WHITE, placeholder_text_color=DIM,
                                  font=ctk.CTkFont(size=13, weight="bold"))
        self.entry.insert(0, self.hotkey)
        self.entry.pack(side="left")
        ctk.CTkButton(row, text=_("ok"), width=56, height=34, corner_radius=8,
                      fg_color=TAB_SEL, hover_color=DARK, text_color=WHITE,
                      border_width=1, border_color=EDGE,
                      font=ctk.CTkFont(size=13, weight="bold"),
                      command=self.rebind).pack(side="left", padx=6)

        self.section(t, _("recent"))
        self.recent_menu = self.menu(t, ["—"], height=34, command=self.apply_recent)
        self.recent_menu.pack(fill="x")

        ctk.CTkLabel(t, text=_("hint_manual"), text_color=DIM, wraplength=310,
                     justify="left", font=ctk.CTkFont(size=11)).pack(anchor="w", pady=(10, 0))

    def build_games_tab(self):
        t = self.tab_games
        ctk.CTkLabel(t, text=_("games_hint"), text_color=DIM, wraplength=310,
                     justify="left", font=ctk.CTkFont(size=12)).pack(anchor="w", pady=(8, 6))
        self.games_frame = ctk.CTkScrollableFrame(t, fg_color="transparent", height=300)
        self.games_frame.pack(fill="both", expand=True)
        self.primary(t, _("add_game"), self.add_game).pack(fill="x", pady=(6, 2))

    def build_set_tab(self):
        t = self.tab_set
        self.keep_var = ctk.BooleanVar(value=self.reapply)
        ctk.CTkSwitch(t, text=_("keep"), variable=self.keep_var,
                      progress_color=TAB_SEL, button_color=WHITE, text_color=TEXT,
                      command=self.on_keep).pack(anchor="w", pady=6)
        self.sound_var = ctk.BooleanVar(value=self.sound)
        ctk.CTkSwitch(t, text=_("sound"), variable=self.sound_var,
                      progress_color=TAB_SEL, button_color=WHITE, text_color=TEXT,
                      command=self.on_sound).pack(anchor="w", pady=6)
        self.tray_var = ctk.BooleanVar(value=TRAY_OK and load_config().get("tray", False))
        ctk.CTkSwitch(t, text=_("tray") + ("" if TRAY_OK else _("no_tray")),
                      variable=self.tray_var, progress_color=TAB_SEL, button_color=WHITE,
                      text_color=TEXT, state="normal" if TRAY_OK else "disabled",
                      command=self.on_tray_switch).pack(anchor="w", pady=6)
        self.auto_var = ctk.BooleanVar(value=autostart_on())
        ctk.CTkSwitch(t, text=_("autostart"), variable=self.auto_var,
                      progress_color=TAB_SEL, button_color=WHITE, text_color=TEXT,
                      command=self.on_autostart).pack(anchor="w", pady=6)

        self.section(t, _("monitor_hotkey"))
        mons = monitor_list()
        values = [_("auto_mon")] + [m["label"] for m in mons]
        self.mon_menu = self.menu(t, values, height=32, command=self.on_hotmon)
        idx = self.hotmon + 1 if 0 <= self.hotmon < len(mons) else 0
        self.mon_menu.set(values[idx])
        self.mon_menu.pack(fill="x")

        self.ghost(t, _("log"),
                   lambda: os.startfile(DATA_DIR if os.path.isdir(DATA_DIR) else BASE)
                   ).pack(fill="x", pady=(12, 6))

        logical, physical, _c = cpu_topology()
        ctk.CTkLabel(t, text=cpu_name(), text_color=DIM, wraplength=310,
                     font=ctk.CTkFont(size=12)).pack(anchor="w", pady=(4, 0))
        ctk.CTkLabel(t, text=_("cpu_line").format(p=physical, l=logical,
                                                  st=_("on") if physical < logical else _("off")),
                     text_color=DIM, font=ctk.CTkFont(size=12)).pack(anchor="w")
        ctk.CTkLabel(t, text=f"v{VERSION} · {DATA_DIR}", text_color=DIM, wraplength=310,
                     font=ctk.CTkFont(size=10)).pack(anchor="w", pady=(6, 0))

    def on_hotmon(self, value):
        mons = [m["label"] for m in monitor_list()]
        self.hotmon = mons.index(value) if value in mons else -1
        self.apply_hotmon()
        self.save()

    def fire(self, text):
        if self.sound_var.get():
            try:
                winsound.MessageBeep(winsound.MB_ICONASTERISK)
            except Exception:
                pass
            self.toast(text)
        self.set_status(text)

    def toast(self, text):
        try:
            if getattr(self, "_toast", None) and self._toast.winfo_exists():
                self._toast.destroy()
        except Exception:
            pass
        w = ctk.CTkToplevel(self)
        w.overrideredirect(True)
        w.attributes("-topmost", True)
        w.geometry(f"290x58+{self.winfo_screenwidth() - 310}+{self.winfo_screenheight() - 120}")
        w.configure(fg_color=CARD)
        ctk.CTkFrame(w, fg_color=TAB_SEL, width=4, corner_radius=2).pack(side="left", fill="y",
                                                                        padx=(6, 0), pady=6)
        ctk.CTkLabel(w, text=text, text_color=WHITE,
                     font=ctk.CTkFont(size=13, weight="bold")).pack(expand=True, padx=10)
        self._toast = w
        w.after(1700, w.destroy)

    def to_borderless(self):
        hwnd = u32.GetForegroundWindow()
        if hwnd == self.winfo_id():
            self.set_status(_("pick_window"), "#fbbf24")
            return
        res = self.engine.toggle(hwnd)
        title = window_title(hwnd) or "—"
        if (hwnd, title) not in self.recent:
            self.recent.insert(0, (hwnd, title))
            del self.recent[6:]
            self.recent_menu.configure(values=[t2[:34] for _, t2 in self.recent] or ["—"])
        self.fire(res)

    def to_windowed(self):
        hwnd = u32.GetForegroundWindow()
        if hwnd in self.engine.original:
            self.engine.toggle(hwnd)
            self.fire(_("restored"))
        else:
            self.set_status(_("no_frame"), "#fbbf24")

    def apply_recent(self, title):
        for hwnd, t2 in self.recent:
            if t2[:34] == title and u32.IsWindow(hwnd):
                self.engine.toggle(hwnd)
                self.fire(_("recent_ok"))
                return
        self.set_status(_("closed"), "#fbbf24")

    def rebind(self):
        self.hotkey = self.entry.get().strip() or "shift+home"
        self.entry.delete(0, "end")
        self.entry.insert(0, self.hotkey)
        self.engine.hotkey(self.hotkey)
        self.save()

    def toggle_pin(self):
        on = not bool(self.attributes("-topmost"))
        self.attributes("-topmost", on)
        if on:
            self.pin.configure(fg_color=ACCENT, text_color=ON_ACCENT, border_width=0)
        else:
            self.pin.configure(fg_color="transparent", text_color=TEXT, border_width=1)
        self.save()

    def on_keep(self):
        self.reapply = bool(self.keep_var.get())
        self.save()

    def on_sound(self):
        self.sound = bool(self.sound_var.get())
        self.save()

    def add_game(self):
        from tkinter import filedialog
        path = filedialog.askopenfilename(title=_("add_game"),
                                         filetypes=[("executable", "*.exe")])
        if not path:
            return
        self.games.append({"path": path, "lnk": make_shortcut(path), "monitor": 0,
                           "cores": "all", "priority": "normal", "reapply": True,
                           "target": ""})
        self.rebuild_games()
        self.save()
        self.fire(_("shortcut_made"))

    def rebuild_games(self):
        for w in self.games_frame.winfo_children():
            w.destroy()
        if not self.games:
            ctk.CTkLabel(self.games_frame, text=_("empty"), text_color=DIM).pack(pady=18)
            return
        for i, g in enumerate(self.games):
            row = ctk.CTkFrame(self.games_frame, fg_color=ROW, corner_radius=10,
                               border_width=1, border_color=EDGE)
            row.pack(fill="x", pady=3)
            name = os.path.splitext(os.path.basename(g["path"]))[0]
            ctk.CTkLabel(row, text=name[:17], anchor="w", text_color=TEXT,
                         font=ctk.CTkFont(size=13, weight="bold")).pack(side="left",
                                                                       padx=(10, 4), pady=8)
            ctk.CTkButton(row, text="✕", width=26, height=26, corner_radius=8,
                          fg_color="transparent", hover_color="#4a2230", text_color="#ff9aa6",
                          command=lambda i=i: self.remove_game(i)).pack(side="right", padx=3)
            ctk.CTkButton(row, text="↻", width=26, height=26, corner_radius=8,
                          fg_color=FIELD, hover_color=FIELD_HOVER, text_color=WHITE,
                          command=lambda i=i: self.recreate(i)).pack(side="right", padx=2)
            ctk.CTkButton(row, text="⚙", width=26, height=26, corner_radius=8,
                          fg_color=TAB_SEL, hover_color=DARK, border_width=1,
                          border_color=EDGE, text_color=WHITE,
                          command=lambda i=i: GameDialog(self, i)).pack(side="right", padx=2)

    def recreate(self, i):
        self.games[i]["lnk"] = make_shortcut(self.games[i]["path"])
        self.save()
        self.fire(_("shortcut_redone"))

    def remove_game(self, i):
        lnk = self.games[i].get("lnk", "")
        try:
            if lnk and os.path.exists(lnk):
                os.remove(lnk)
        except Exception:
            pass
        del self.games[i]
        self.rebuild_games()
        self.save()
        self.fire(_("removed"))

    def setup_tray(self):
        if not TRAY_OK:
            return
        img = Image.new("RGB", (64, 64), BG)
        d = ImageDraw.Draw(img)
        d.rectangle([10, 14, 54, 50], outline=WHITE, width=4)
        d.line([14, 46, 50, 18], fill=WHITE, width=4)
        menu = pystray.Menu(
            pystray.MenuItem(_("tray_open"), lambda: self.after(0, self.deiconify), default=True),
            pystray.MenuItem(_("tray_strip"), lambda: self.after(0, self.to_borderless)),
            pystray.MenuItem(_("tray_exit"), lambda: self.after(0, self.on_close)),
        )
        self.tray = pystray.Icon("borderless_open", img, APP_TITLE, menu)
        try:
            self.tray.run_detached()
        except Exception:
            self.tray = None

    def on_tray_switch(self):
        self.save()
        if self.tray_var.get():
            self.hide()

    def hide(self):
        if TRAY_OK and self.tray_var.get():
            self.withdraw()
            self.set_status(_("in_tray"))
        else:
            self.iconify()

    def on_autostart(self):
        if not set_autostart(bool(self.auto_var.get())):
            self.set_status(_("autostart_fail"), "#f87171")

    def set_status(self, text, color=OK_COLOR):
        self.status.configure(text=text, text_color=color)

    def tick(self):
        hwnd = u32.GetForegroundWindow()
        title = window_title(hwnd)
        if hwnd in self.engine.original:
            title = f"{title} · {_('borderless')}"
        self.active.configure(text=title[:80] or "—")
        self.after(450, self.tick)

    def pump(self):
        try:
            while True:
                kind, payload = self.engine.events.get_nowait()
                if kind == "hk":
                    self.fire(f"{self.hotkey}: {payload}")
                elif kind == "hk_ok":
                    self.set_status(_("hk_active").format(k=self.hotkey))
                elif kind == "hk_fail":
                    self.set_status(_("hk_busy"), "#f87171")
        except queue.Empty:
            pass
        self.after(120, self.pump)

    def on_close(self):
        self.engine.stop.set()
        try:
            self.save()
        except Exception:
            pass
        try:
            if self.tray:
                self.tray.stop()
                self.tray = None
        except Exception:
            pass
        self.destroy()


class GameDialog(ctk.CTkToplevel):
    def __init__(self, app, index):
        super().__init__(app, fg_color=BG)
        self.app, self.i = app, index
        g = app.games[index]
        self._target = g.get("target", "")
        self.title(os.path.splitext(os.path.basename(g["path"]))[0])
        self.geometry("380x620")
        self.resizable(False, False)
        self.attributes("-topmost", True)

        ctk.CTkFrame(self, height=2, fg_color=TAB_SEL, corner_radius=0).pack(fill="x")

        choices = core_choices()
        labels = [c[0] for c in choices]
        codes = [c[1] for c in choices]
        self.core_codes = dict(zip(labels, codes))
        cur_core = g.get("cores", "all")
        cur_label = labels[codes.index(cur_core)] if cur_core in codes else labels[0]

        ctk.CTkLabel(self, text=_("target_exe"), text_color=SECTION,
                     font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=18, pady=(12, 2))
        trow = ctk.CTkFrame(self, fg_color="transparent")
        trow.pack(fill="x", padx=18, pady=(0, 4))
        self.target_label = ctk.CTkLabel(trow, text=self._target or _("target_none"),
                                         text_color=WHITE if self._target else DIM,
                                         font=ctk.CTkFont(size=12), anchor="w")
        self.target_label.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(trow, text="…", width=34, height=30, corner_radius=8,
                      fg_color=TAB_SEL, hover_color=DARK, text_color=WHITE,
                      command=self.pick_target).pack(side="right")

        ctk.CTkLabel(self, text=_("cores"), text_color=SECTION,
                     font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=18, pady=(8, 2))
        self.cores = app.menu(self, labels)
        self.cores.set(cur_label)
        self.cores.pack(fill="x", padx=18, pady=(0, 4))

        ctk.CTkLabel(self, text=_("priority"), text_color=SECTION,
                     font=ctk.CTkFont(size=12, weight="bold")).pack(anchor="w", padx=18, pady=(8, 2))
        prio_labels = [_("prio_normal"), _("prio_above"), _("prio_high")]
        self.prio_codes = {"normal": prio_labels[0], "above": prio_labels[1], "high": prio_labels[2]}
        self.prio = app.menu(self, prio_labels)
        self.prio.set(self.prio_codes.get(g.get("priority", "normal"), prio_labels[0]))
        self.prio.pack(fill="x", padx=18, pady=(0, 4))

        logical, physical, _c = cpu_topology()
        ctk.CTkLabel(self, text=cpu_name(), text_color=TEXT,
                     font=ctk.CTkFont(size=12, weight="bold"),
                     wraplength=330, justify="left").pack(anchor="w", padx=18, pady=(10, 0))
        ctk.CTkLabel(self, text=_("cpu_phys").format(p=physical, l=logical),
                     text_color=DIM, font=ctk.CTkFont(size=12)).pack(anchor="w", padx=18)

        ctk.CTkLabel(self, text=advice_text(), text_color=DIM, wraplength=330,
                     justify="left", font=ctk.CTkFont(size=11)).pack(anchor="w", padx=18, pady=(6, 0))

        app.primary(self, _("done"), self.commit).pack(fill="x", padx=18, pady=12)

    def pick_target(self):
        from tkinter import filedialog
        path = filedialog.askopenfilename(title=_("target_exe"),
                                         filetypes=[("executable", "*.exe")])
        if not path:
            return
        self._target = os.path.basename(path).lower()
        self.target_label.configure(text=self._target, text_color=WHITE)

    def commit(self):
        g = self.app.games[self.i]
        g["target"] = self._target
        g["cores"] = self.core_codes.get(self.cores.get(), "all")
        for code, label in self.prio_codes.items():
            if label == self.prio.get():
                g["priority"] = code
                break
        self.app.save()
        self.app.rebuild_games()
        self.app.set_status(_("saved"))
        self.destroy()


def main():
    if "--launch" in sys.argv:
        i = sys.argv.index("--launch")
        if len(sys.argv) > i + 1:
            run_launcher(sys.argv[i + 1])
        return

    eng = Engine()
    threading.Thread(target=eng.hotkey_loop, daemon=True).start()
    app = App(eng)
    threading.Thread(target=eng.keepalive_loop,
                     args=(lambda: app.keep_var.get(),), daemon=True).start()
    try:
        app.mainloop()
    finally:
        eng.stop.set()
        try:
            if app.tray:
                app.tray.stop()
        except Exception:
            pass
        os._exit(0)


if __name__ == "__main__":
    main()

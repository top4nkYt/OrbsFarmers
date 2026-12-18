"""
Orb Runner v3 — запуск «фальшивых» процессов игр из базы Discord (detectable apps).

Запуск:  двойной клик по orb_runner.pyw  ИЛИ  собери OrbRunner.exe через build_exe.bat.

Что нового в v3:
  * фиолетово-синяя тема
  * закруглённые кнопки
  * окна-заглушки с аватаркой игры (иконка берётся с CDN Discord), а не с логотипом Python
  * у самой программы своя иконка; сборка в один .exe (build_exe.bat)
  * в собранном .exe заглушкой служит копия самого OrbRunner.exe (Python не нужен)
"""
import base64
import glob
import json
import os
import shutil
import struct
import subprocess
import sys
import threading
import time
import traceback
import urllib.request
from collections import namedtuple

# ------------------------------------------------------------ пути
APP_DIR = os.path.join(os.getenv("APPDATA", "."), "orb_runner")
ICON_DIR = os.path.join(APP_DIR, "icons")
CACHE_FILE = os.path.join(APP_DIR, "apps_cache.json")
CONFIG_FILE = os.path.join(APP_DIR, "config.json")
ERROR_LOG = os.path.join(APP_DIR, "error.log")
APP_ICO = os.path.join(APP_DIR, "app.ico")
WORK_DIR = os.path.join(os.getenv("LOCALAPPDATA", os.getenv("TEMP", ".")), "orb_runner", "games")
API_URL = "https://discord.com/api/v9/applications/detectable"
ICON_URL = "https://cdn.discordapp.com/app-icons/{id}/{hash}.png?size=128"
CACHE_TTL = 24 * 3600
MAX_LIST = 250

os.makedirs(ICON_DIR, exist_ok=True)

# Иконка программы (PNG 128x128, base64)
APP_ICON_B64 = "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"

# Код заглушки: настоящее окно на чистом ctypes (без tkinter) с иконкой-аватаркой игры.
STUB_CODE = r'''
import ctypes, os, sys, time
from ctypes import wintypes

game = sys.argv[1] if len(sys.argv) > 1 else "Game"
icon = sys.argv[2] if len(sys.argv) > 2 else ""
user32 = ctypes.windll.user32
try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("OrbRunner.Stub." + game)
except Exception:
    pass
user32.CreateWindowExW.restype = ctypes.c_void_p
user32.CreateWindowExW.argtypes = [
    wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
]
user32.LoadImageW.restype = ctypes.c_void_p
user32.LoadImageW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR, wintypes.UINT,
                              ctypes.c_int, ctypes.c_int, wintypes.UINT]
user32.SendMessageW.restype = ctypes.c_void_p
user32.SendMessageW.argtypes = [ctypes.c_void_p, wintypes.UINT, ctypes.c_size_t, ctypes.c_void_p]
user32.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]

hwnd = user32.CreateWindowExW(0, "STATIC", game, 0x00CF0000 | 0x10000000 | 1,
                              240, 240, 420, 160, None, None, None, None)
if hwnd:
    if icon and os.path.exists(icon):
        big = user32.LoadImageW(None, icon, 1, 32, 32, 0x10)    # IMAGE_ICON, LR_LOADFROMFILE
        small = user32.LoadImageW(None, icon, 1, 16, 16, 0x10)
        if big:
            user32.SendMessageW(hwnd, 0x80, 1, big)             # WM_SETICON, ICON_BIG
        if small:
            user32.SendMessageW(hwnd, 0x80, 0, small)           # ICON_SMALL
    user32.ShowWindow(hwnd, 7)  # свернуть без активации
    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))
while True:
    time.sleep(3600)
'''

# Режим заглушки (в собранном .exe копия самой программы запускается с --stub)
if len(sys.argv) >= 3 and sys.argv[1] == "--stub":
    sys.argv = [sys.argv[0]] + sys.argv[2:]
    exec(STUB_CODE, {"__name__": "__stub__"})
    sys.exit(0)


def log_error(text: str):
    try:
        with open(ERROR_LOG, "a", encoding="utf-8") as f:
            f.write(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}]\n{text}\n")
    except Exception:
        pass


def png_to_ico(png: bytes) -> bytes:
    """Оборачивает PNG в ICO-контейнер (поддерживается Windows Vista+)."""
    w = int.from_bytes(png[16:20], "big")
    h = int.from_bytes(png[20:24], "big")
    entry = struct.pack("<BBBBHHII", w if w < 256 else 0, h if h < 256 else 0,
                        0, 0, 1, 32, len(png), 22)
    return struct.pack("<HHH", 0, 1, 1) + entry + png


def ensure_app_ico():
    try:
        if not os.path.exists(APP_ICO):
            with open(APP_ICO, "wb") as f:
                f.write(png_to_ico(base64.b64decode(APP_ICON_B64)))
    except Exception:
        log_error(traceback.format_exc())


# ------------------------------------------------------------ скрытие консоли
def hide_console():
    """Скрывает командную строку: перезапуск через pythonw.exe или сворачивание окна консоли."""
    if os.name != "nt" or getattr(sys, "frozen", False):
        return
    try:
        exe = sys.executable
        if os.path.basename(exe).lower() == "python.exe" and not os.environ.get("ORB_RELAUNCHED"):
            pyw = os.path.join(os.path.dirname(exe), "pythonw.exe")
            if os.path.exists(pyw):
                env = dict(os.environ, ORB_RELAUNCHED="1")
                subprocess.Popen(
                    [pyw, os.path.abspath(__file__)], env=env,
                    creationflags=0x00000008 | 0x00000200, close_fds=True)
                sys.exit(0)
        import ctypes
        hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 0)
    except SystemExit:
        raise
    except Exception:
        log_error(traceback.format_exc())


hide_console()

import tkinter as tk  # noqa: E402
import tkinter.font as tkfont  # noqa: E402
from tkinter import messagebox, scrolledtext, ttk  # noqa: E402

# ------------------------------------------------------------ палитра (фиолетово-синяя)
BG_DARK = "#0E0A24"
BG_PANEL = "#181234"
BG_CARD = "#221A4A"
BG_INPUT = "#2A2158"
BG_HOVER = "#3A2F78"
ACCENT = "#7B5CFF"
ACCENT_HOVER = "#6845F0"
ACCENT2 = "#4C8DFF"
DANGER = "#F2546F"
DANGER_HOVER = "#D63E58"
SUCCESS = "#3DDC97"
WARN = "#FFC857"
TEXT_MAIN = "#F1EEFF"
TEXT_MUTED = "#B8B0E6"
TEXT_DIM = "#7F77B3"

FONT = "Segoe UI"

MODES = [
    ("С окном (рекомендуется)", "window"),
    ("Свёрнутая консоль", "console"),
    ("Полностью скрытый", "hidden"),
]
KIND_LABEL = {"pyw": "Окно", "ping_min": "Консоль", "ping_hid": "Скрытый"}

GameApp = namedtuple("GameApp", "name exes app_id icon")


def blend(c1: str, c2: str, t: float) -> str:
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def clean_exe_path(raw: str):
    """Безопасный относительный путь exe или None."""
    p = (raw or "").strip().lstrip(">").replace("\\", "/")
    parts = [x.strip().rstrip(".") for x in p.split("/") if x.strip() not in ("", ".")]
    if not parts or any(x in ("", "..") or any(ch in x for ch in '<>:"|?*') for x in parts):
        return None
    if not parts[-1].lower().endswith(".exe"):
        parts[-1] += ".exe"
    return "/".join(parts)


def fetch_icon(app: GameApp, timeout=5):
    """Скачивает аватарку игры с CDN Discord. Возвращает (png_path, ico_path) или (None, None)."""
    if not app.icon or not app.app_id:
        return None, None
    png = os.path.join(ICON_DIR, f"{app.app_id}.png")
    ico = os.path.join(ICON_DIR, f"{app.app_id}.ico")
    if not os.path.exists(png):
        req = urllib.request.Request(ICON_URL.format(id=app.app_id, hash=app.icon),
                                     headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read()
        if data[:8] != b"\x89PNG\r\n\x1a\n":
            raise ValueError("CDN вернул не PNG")
        with open(png, "wb") as f:
            f.write(data)
    if not os.path.exists(ico):
        with open(png, "rb") as f:
            data = f.read()
        with open(ico, "wb") as f:
            f.write(png_to_ico(data))
    return png, ico


# ------------------------------------------------------------ закруглённая кнопка
class RoundedButton(tk.Canvas):
    PALETTE = {
        "primary": (ACCENT, ACCENT_HOVER),
        "danger": (DANGER, DANGER_HOVER),
        "secondary": (BG_INPUT, BG_HOVER),
    }

    def __init__(self, parent, text, command=None, kind="secondary", radius=14,
                 height=40, state="normal", font=(FONT, 10, "bold")):
        super().__init__(parent, height=height, bg=parent.cget("bg"),
                         highlightthickness=0, bd=0)
        self._bg, self._hover = self.PALETTE[kind]
        self._cmd = command
        self._text = text
        self._radius = radius
        self._state = state
        self._over = False
        self._down = False
        self._font = tkfont.Font(family=font[0], size=font[1], weight=font[2])
        tk.Canvas.configure(self, width=self._font.measure(text) + 44)
        self._apply_cursor()
        self.bind("<Configure>", lambda _e: self._redraw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    def _apply_cursor(self):
        tk.Canvas.configure(self, cursor="hand2" if self._state != "disabled" else "arrow")

    def _rr(self, x1, y1, x2, y2, r, **kw):
        pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
               x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        return self.create_polygon(pts, smooth=True, **kw)

    def _redraw(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 4 or h < 4:
            return
        if self._state == "disabled":
            fill, fg = BG_INPUT, TEXT_DIM
        else:
            fill = self._hover if (self._over or self._down) else self._bg
            fg = TEXT_MAIN
        r = min(self._radius, h // 2)
        self._rr(1, 1, w - 1, h - 1, r, fill=fill, outline="")
        self.create_text(w / 2, h / 2, text=self._text, fill=fg, font=self._font)

    def _on_enter(self, _e):
        self._over = True
        self._redraw()

    def _on_leave(self, _e):
        self._over = False
        self._down = False
        self._redraw()

    def _on_press(self, _e):
        if self._state != "disabled":
            self._down = True
            self._redraw()

    def _on_release(self, _e):
        was_down = self._down
        self._down = False
        self._redraw()
        if was_down and self._over and self._state != "disabled" and self._cmd:
            self._cmd()

    def configure(self, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        redraw = False
        if "text" in kw:
            self._text = kw.pop("text")
            tk.Canvas.configure(self, width=self._font.measure(self._text) + 44)
            redraw = True
        if "state" in kw:
            self._state = kw.pop("state")
            self._apply_cursor()
            redraw = True
        if "command" in kw:
            self._cmd = kw.pop("command")
        if kw:
            tk.Canvas.configure(self, **kw)
        if redraw:
            self._redraw()

    config = configure


# ------------------------------------------------------------ сессия
class Session:
    _counter = 0

    def __init__(self, app: GameApp, exe_rel, minutes):
        Session._counter += 1
        self.id = Session._counter
        self.app = app
        self.exe_rel = exe_rel
        self.proc = None
        self.kind = ""
        self.icon = APP_ICO
        self.img = None
        self.dir = os.path.join(WORK_DIR, f"s{self.id}_{int(time.time())}")
        self.start = time.time()
        self.deadline = self.start + minutes * 60 if minutes > 0 else None
        self.checked = False

    @property
    def key(self):
        return f"{self.app.name}|{self.exe_rel}"


# ------------------------------------------------------------ приложение
class OrbRunnerApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Orb Runner")
        self.root.geometry("1060x860")
        self.root.minsize(940, 780)
        self.root.configure(bg=BG_DARK)
        self.root.report_callback_exception = self._on_tk_error

        ensure_app_ico()
        self.logo = tk.PhotoImage(data=APP_ICON_B64)           # 128px
        self.logo_hdr = self.logo.subsample(3)                  # ~43px
        self.logo_card = self.logo.subsample(2)                 # 64px
        self.logo_row = self.logo.subsample(4)                  # 32px
        try:
            self.root.iconphoto(True, self.logo)
        except Exception:
            pass

        self.config = self._load_config()
        self.all_apps = []
        self.filtered_apps = []
        self.cur_app = None
        self.sessions = {}
        self._photos = {}

        self._setup_styles()
        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        shutil.rmtree(WORK_DIR, ignore_errors=True)  # хвосты прошлых запусков
        self.log("Загружаю базу игр Discord…")
        threading.Thread(target=self.load_apps, daemon=True).start()
        self._tick()

    # ---------------- конфиг
    def _load_config(self):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                cfg = json.load(f)
        except Exception:
            cfg = {}
        cfg.setdefault("favorites", [])
        cfg.setdefault("minutes", 15)
        cfg.setdefault("mode", "window")
        return cfg

    def _save_config(self):
        try:
            self.config["minutes"] = self._get_minutes()
            self.config["mode"] = self._get_mode()
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(self.config, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _on_tk_error(self, exc, val, tb):
        log_error("".join(traceback.format_exception(exc, val, tb)))
        self.log(f"[ОШИБКА] {val}")

    # ---------------- стили
    def _setup_styles(self):
        st = ttk.Style()
        st.theme_use("clam")
        st.configure("TCombobox", fieldbackground=BG_INPUT, background=BG_HOVER,
                     foreground=TEXT_MAIN, arrowcolor=TEXT_MAIN, bordercolor=BG_INPUT,
                     lightcolor=BG_INPUT, darkcolor=BG_INPUT, padding=7)
        st.map("TCombobox", fieldbackground=[("readonly", BG_INPUT)],
               foreground=[("readonly", TEXT_MAIN)], selectbackground=[("readonly", BG_INPUT)],
               selectforeground=[("readonly", TEXT_MAIN)])
        self.root.option_add("*TCombobox*Listbox.background", BG_INPUT)
        self.root.option_add("*TCombobox*Listbox.foreground", TEXT_MAIN)
        self.root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
        self.root.option_add("*TCombobox*Listbox.font", (FONT, 10))

        st.configure("Treeview", background=BG_INPUT, fieldbackground=BG_INPUT,
                     foreground=TEXT_MAIN, borderwidth=0, rowheight=40, font=(FONT, 10),
                     bordercolor=BG_INPUT, lightcolor=BG_INPUT, darkcolor=BG_INPUT)
        st.configure("Treeview.Heading", background=BG_CARD, foreground=TEXT_MUTED,
                     relief="flat", font=(FONT, 9, "bold"), padding=6)
        st.map("Treeview", background=[("selected", ACCENT)])
        st.map("Treeview.Heading", background=[("active", BG_CARD)])

        st.configure("Vertical.TScrollbar", background=BG_HOVER, troughcolor=BG_INPUT,
                     bordercolor=BG_INPUT, lightcolor=BG_HOVER, darkcolor=BG_HOVER,
                     arrowcolor=TEXT_MUTED, relief="flat", gripcount=0)
        st.map("Vertical.TScrollbar", background=[("active", ACCENT)])

    # ---------------- виджеты-хелперы
    def _button(self, parent, text, kind="secondary", command=None, **kw):
        return RoundedButton(parent, text, command=command, kind=kind, **kw)

    def _card(self, parent, title=None):
        outer = tk.Frame(parent, bg=BG_PANEL, padx=16, pady=14)
        if title:
            tk.Label(outer, text=title.upper(), font=(FONT, 8, "bold"),
                     bg=BG_PANEL, fg=TEXT_DIM).pack(anchor="w", pady=(0, 8))
        return outer

    def _field_label(self, parent, text):
        tk.Label(parent, text=text, font=(FONT, 9), bg=BG_PANEL, fg=TEXT_MUTED
                 ).pack(anchor="w", pady=(10, 4))

    def _gradient_bar(self, parent, c1, c2, height=3):
        cv = tk.Canvas(parent, height=height, bg=BG_DARK, highlightthickness=0, bd=0)

        def draw(_e=None):
            cv.delete("all")
            w = max(cv.winfo_width(), 1)
            steps = 80
            for i in range(steps):
                x1 = int(w * i / steps)
                x2 = int(w * (i + 1) / steps) + 1
                cv.create_rectangle(x1, 0, x2, height, outline="", fill=blend(c1, c2, i / (steps - 1)))
        cv.bind("<Configure>", draw)
        return cv

    # ---------------- интерфейс
    def _build_ui(self):
        # шапка
        header = tk.Frame(self.root, bg=BG_DARK, padx=22, pady=14)
        header.pack(fill="x")
        tk.Label(header, image=self.logo_hdr, bg=BG_DARK).pack(side="left", padx=(0, 12))
        title_box = tk.Frame(header, bg=BG_DARK)
        title_box.pack(side="left")
        tk.Label(title_box, text="Orb Runner", font=(FONT, 17, "bold"),
                 bg=BG_DARK, fg=TEXT_MAIN).pack(anchor="w")
        tk.Label(title_box, text="Запуск игр для заданий Discord", font=(FONT, 9),
                 bg=BG_DARK, fg=TEXT_DIM).pack(anchor="w")
        self.status_lbl = tk.Label(header, text="● Загрузка базы…", font=(FONT, 10, "bold"),
                                   bg=BG_PANEL, fg=TEXT_MUTED, padx=16, pady=7)
        self.status_lbl.pack(side="right")
        self._gradient_bar(self.root, ACCENT, ACCENT2).pack(fill="x")

        # тело
        body = tk.Frame(self.root, bg=BG_DARK)
        body.pack(fill="both", expand=True, padx=22, pady=(14, 0))
        body.columnconfigure(0, weight=3, uniform="c")
        body.columnconfigure(1, weight=2, uniform="c")
        body.rowconfigure(0, weight=1)

        # ---- левая карточка
        left = self._card(body, "Игры")
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 12))

        search_row = tk.Frame(left, bg=BG_INPUT)
        search_row.pack(fill="x")
        tk.Label(search_row, text="🔍", bg=BG_INPUT, fg=TEXT_MUTED, font=(FONT, 10)
                 ).pack(side="left", padx=(12, 0))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self.filter_apps())
        tk.Entry(search_row, textvariable=self.search_var, font=(FONT, 11), bg=BG_INPUT,
                 fg=TEXT_MAIN, insertbackground=TEXT_MAIN, relief="flat", bd=0,
                 highlightthickness=0).pack(side="left", fill="x", expand=True, ipady=9, padx=8)

        self.fav_only_var = tk.BooleanVar(value=False)
        tk.Checkbutton(left, text="★ Только избранное", variable=self.fav_only_var,
                       command=self.filter_apps, bg=BG_PANEL, fg=TEXT_MUTED,
                       selectcolor=BG_INPUT, activebackground=BG_PANEL,
                       activeforeground=TEXT_MAIN, font=(FONT, 9), bd=0,
                       highlightthickness=0).pack(anchor="w", pady=(8, 6))

        wrap = tk.Frame(left, bg=BG_PANEL)
        wrap.pack(fill="both", expand=True)
        sc = ttk.Scrollbar(wrap, orient="vertical")
        sc.pack(side="right", fill="y")
        self.app_list = tk.Listbox(
            wrap, bg=BG_INPUT, fg=TEXT_MAIN, selectbackground=ACCENT,
            selectforeground=TEXT_MAIN, font=(FONT, 11), relief="flat", bd=0,
            highlightthickness=0, activestyle="none", exportselection=False,
            yscrollcommand=sc.set)
        self.app_list.pack(side="left", fill="both", expand=True)
        self.app_list.bind("<<ListboxSelect>>", self.on_app_select)
        self.app_list.bind("<Double-Button-1>", lambda _e: self.start_selected())
        sc.config(command=self.app_list.yview)
        self.count_lbl = tk.Label(left, text="", font=(FONT, 8), bg=BG_PANEL, fg=TEXT_DIM)
        self.count_lbl.pack(anchor="w", pady=(6, 0))

        # ---- правая карточка
        right = self._card(body, "Выбранная игра")
        right.grid(row=0, column=1, sticky="nsew")

        btns = tk.Frame(right, bg=BG_PANEL)   # упаковывается первым, чтобы кнопки не обрезались
        btns.pack(side="bottom", fill="x")

        top = tk.Frame(right, bg=BG_PANEL)
        top.pack(fill="x")
        self.avatar_lbl = tk.Label(top, image=self.logo_card, bg=BG_PANEL)
        self.avatar_lbl.image = self.logo_card
        self.avatar_lbl.pack(side="left", padx=(0, 12))
        name_box = tk.Frame(top, bg=BG_PANEL)
        name_box.pack(side="left", fill="x", expand=True)
        self.sel_name = tk.Label(name_box, text="Ничего не выбрано", font=(FONT, 13, "bold"),
                                 bg=BG_PANEL, fg=TEXT_MAIN, wraplength=230, justify="left")
        self.sel_name.pack(anchor="w")
        self.sel_hint = tk.Label(name_box, text="Выбери игру в списке слева", font=(FONT, 9),
                                 bg=BG_PANEL, fg=TEXT_DIM)
        self.sel_hint.pack(anchor="w")

        self._field_label(right, "Процесс (.exe)")
        self.exe_var = tk.StringVar(value="—")
        self.exe_combo = ttk.Combobox(right, textvariable=self.exe_var, state="readonly",
                                      font=(FONT, 10))
        self.exe_combo.pack(fill="x")

        self._field_label(right, "Режим запуска")
        self.mode_var = tk.StringVar()
        self.mode_combo = ttk.Combobox(right, textvariable=self.mode_var, state="readonly",
                                       values=[m[0] for m in MODES], font=(FONT, 10))
        self.mode_combo.pack(fill="x")
        cur = next((m[0] for m in MODES if m[1] == self.config["mode"]), MODES[0][0])
        self.mode_var.set(cur)

        self._field_label(right, "Авто-стоп через (минут, 0 — выключено)")
        self.minutes_var = tk.StringVar(value=str(self.config["minutes"]))
        tk.Spinbox(right, from_=0, to=600, textvariable=self.minutes_var, bg=BG_INPUT,
                   fg=TEXT_MAIN, buttonbackground=BG_HOVER, insertbackground=TEXT_MAIN,
                   relief="flat", bd=0, font=(FONT, 11), highlightthickness=0
                   ).pack(fill="x", ipady=7)

        self.start_btn = self._button(btns, "▶  Запустить", "primary", self.start_selected,
                                      state="disabled", height=46)
        self.start_btn.pack(fill="x", pady=(14, 8))
        row2 = tk.Frame(btns, bg=BG_PANEL)
        row2.pack(fill="x")
        row2.columnconfigure((0, 1), weight=1, uniform="b")
        self.fav_btn = self._button(row2, "★ В избранное", "secondary", self.toggle_favorite,
                                    state="disabled")
        self.fav_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        self._button(row2, "🛠 Диагностика", "secondary", self.show_diagnostics
                     ).grid(row=0, column=1, sticky="ew", padx=(4, 0))

        # ---- сессии
        sessions = self._card(self.root, "Активные сессии")
        sessions.pack(fill="x", padx=22, pady=(12, 0))
        bar = tk.Frame(sessions, bg=BG_PANEL)
        bar.pack(fill="x", pady=(0, 8))
        self._button(bar, "Остановить все", "danger", self.stop_all, height=36
                     ).pack(side="right")
        self._button(bar, "Остановить выбранную", "secondary", self.stop_selected_session,
                     height=36).pack(side="right", padx=(0, 8))

        cols = ("game", "exe", "kind", "elapsed", "left")
        self.tree = ttk.Treeview(sessions, columns=cols, show="tree headings", height=2,
                                 selectmode="extended")
        self.tree.heading("#0", text="")
        self.tree.column("#0", width=56, stretch=False, anchor="center")
        for c, t, w, a in (("game", "Игра", 230, "w"), ("exe", "Процесс", 300, "w"),
                           ("kind", "Тип", 90, "w"), ("elapsed", "Прошло", 80, "center"),
                           ("left", "Осталось", 80, "center")):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, anchor=a)
        self.tree.pack(fill="x")

        # ---- лог
        logf = tk.Frame(self.root, bg=BG_PANEL, padx=16, pady=10)
        logf.pack(fill="x", padx=22, pady=12)
        self.log_box = scrolledtext.ScrolledText(
            logf, height=4, bg=BG_DARK, fg=TEXT_MUTED, font=("Consolas", 9),
            relief="flat", bd=0, state="disabled", highlightthickness=0)
        self.log_box.pack(fill="x")

        # порядок упаковки: лог и сессии прижаты к низу, список игр занимает остальное
        for w in (body, sessions, logf):
            w.pack_forget()
        logf.pack(side="bottom", fill="x", padx=22, pady=12)
        sessions.pack(side="bottom", fill="x", padx=22, pady=(12, 0))
        body.pack(fill="both", expand=True, padx=22, pady=(14, 0))

    # ---------------- утилиты
    def log(self, msg: str):
        line = f"[{time.strftime('%H:%M:%S')}] {msg}\n"

        def _append():
            self.log_box.config(state="normal")
            self.log_box.insert("end", line)
            self.log_box.see("end")
            self.log_box.config(state="disabled")
        self.root.after(0, _append)

    def set_status(self, text, color):
        self.root.after(0, lambda: self.status_lbl.config(text=text, fg=color))

    def _get_minutes(self):
        try:
            return max(0, int(self.minutes_var.get()))
        except ValueError:
            return 0

    def _get_mode(self):
        label = self.mode_var.get()
        return next((m[1] for m in MODES if m[0] == label), "window")

    @staticmethod
    def _fmt(sec):
        sec = max(0, int(sec))
        h, rem = divmod(sec, 3600)
        m, s = divmod(rem, 60)
        return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"

    # ---------------- аватарки
    def _photo(self, app, factor):
        """PhotoImage аватарки игры (из кэша на диске) или None."""
        if app and app.icon:
            key = (app.app_id, factor)
            if key in self._photos:
                return self._photos[key]
            png = os.path.join(ICON_DIR, f"{app.app_id}.png")
            if os.path.exists(png):
                try:
                    img = tk.PhotoImage(file=png)
                    if factor > 1:
                        img = img.subsample(factor)
                    self._photos[key] = img
                    return img
                except tk.TclError:
                    pass
        return None

    def _refresh_avatar(self):
        img = self._photo(self.cur_app, 2) or self.logo_card
        self.avatar_lbl.config(image=img)
        self.avatar_lbl.image = img

    def _prefetch_icon(self, app):
        def work():
            try:
                fetch_icon(app)
                self.root.after(0, lambda: self.cur_app == app and self._refresh_avatar())
            except Exception as e:
                self.log(f"[!] Аватарка «{app.name}» не загрузилась: {e}")
        threading.Thread(target=work, daemon=True).start()

    # ---------------- база игр
    def _fetch_raw(self):
        try:
            if time.time() - os.path.getmtime(CACHE_FILE) < CACHE_TTL:
                with open(CACHE_FILE, "r", encoding="utf-8") as f:
                    self.log("База взята из кэша.")
                    return json.load(f)
        except Exception:
            pass
        req = urllib.request.Request(API_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = resp.read().decode("utf-8")
        try:
            with open(CACHE_FILE, "w", encoding="utf-8") as f:
                f.write(data)
        except Exception:
            pass
        return json.loads(data)

    def load_apps(self):
        try:
            raw = self._fetch_raw()
        except Exception as e:
            try:
                with open(CACHE_FILE, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                self.log(f"Сеть недоступна ({e}), использую старый кэш.")
            except Exception:
                self.set_status("● Ошибка загрузки", DANGER)
                self.log(f"Не удалось загрузить базу Discord: {e}")
                return

        parsed = []
        for app in raw:
            name = (app.get("name") or "").strip()
            exes, seen = [], set()
            for e in app.get("executables", []):
                if e.get("os") not in ("win32", None) or e.get("is_launcher"):
                    continue
                rel = clean_exe_path(e.get("name", ""))
                if rel and rel.lower() not in seen:
                    seen.add(rel.lower())
                    exes.append(rel)
            if name and exes:
                parsed.append(GameApp(name, exes, str(app.get("id") or ""),
                                      app.get("icon_hash") or app.get("icon") or ""))
        parsed.sort(key=lambda x: x.name.lower())
        self.all_apps = parsed
        self.root.after(0, self.filter_apps)
        self.set_status(f"● База готова · {len(parsed)}", SUCCESS)
        self.log(f"Загружено игр с Windows .exe: {len(parsed)}.")

    # ---------------- список
    def filter_apps(self):
        q = self.search_var.get().strip().lower()
        favs = set(self.config["favorites"])
        apps = self.all_apps
        if self.fav_only_var.get():
            apps = [a for a in apps if a.name in favs]
        if q:
            apps = [a for a in apps if q in a.name.lower()]
        apps = sorted(apps, key=lambda a: (a.name not in favs, a.name.lower()))
        total = len(apps)
        self.filtered_apps = apps[:MAX_LIST]

        self.app_list.delete(0, "end")
        for a in self.filtered_apps:
            self.app_list.insert("end", f"{'★ ' if a.name in favs else '    '}{a.name}")
        self.count_lbl.config(text=f"Показано {len(self.filtered_apps)} из {total}")
        self._reset_selection()

    def _reset_selection(self):
        self.cur_app = None
        self.exe_combo["values"] = []
        self.exe_var.set("—")
        self.sel_name.config(text="Ничего не выбрано")
        self.sel_hint.config(text="Выбери игру в списке слева")
        self.avatar_lbl.config(image=self.logo_card)
        self.avatar_lbl.image = self.logo_card
        self.start_btn.config(state="disabled")
        self.fav_btn.config(state="disabled", text="★ В избранное")

    def _selected_app(self):
        return self.cur_app

    def on_app_select(self, _e=None):
        sel = self.app_list.curselection()
        if not sel:
            return
        app = self.filtered_apps[sel[0]]
        self.cur_app = app
        options = list(app.exes)
        if len(app.exes) > 1:
            options.append("ALL (все .exe)")
        self.exe_combo["values"] = options
        self.exe_var.set(options[0])
        self.sel_name.config(text=app.name)
        self.sel_hint.config(text=f"Вариантов процесса: {len(app.exes)}")
        self.start_btn.config(state="normal")
        in_fav = app.name in self.config["favorites"]
        self.fav_btn.config(state="normal",
                            text="☆ Из избранного" if in_fav else "★ В избранное")
        self._refresh_avatar()
        if app.icon and self._photo(app, 2) is None:
            self._prefetch_icon(app)

    def toggle_favorite(self):
        app = self._selected_app()
        if not app:
            return
        favs = self.config["favorites"]
        favs.remove(app.name) if app.name in favs else favs.append(app.name)
        self._save_config()
        self.filter_apps()

    # ---------------- диагностика
    def show_diagnostics(self):
        L = []
        frozen = getattr(sys, "frozen", False)
        L.append(f"Режим: {'собранный .exe' if frozen else 'Python ' + sys.version.split()[0]}")
        L.append(f"Исполняемый файл: {sys.executable}")
        if not frozen:
            base = sys.base_prefix
            L.append(f"base_prefix: {base}")
            L.append("pythonw.exe: " + ("есть" if os.path.exists(os.path.join(base, "pythonw.exe")) else "НЕТ"))
        ping = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "PING.EXE")
        L.append("PING.EXE: " + ("есть" if os.path.exists(ping) else "НЕТ"))
        L.append(f"Папка заглушек: {WORK_DIR}")
        try:
            os.makedirs(WORK_DIR, exist_ok=True)
            t = os.path.join(WORK_DIR, "_t.tmp")
            open(t, "w").close()
            os.remove(t)
            L.append("Запись в папку: OK")
        except Exception as e:
            L.append(f"Запись в папку: ОШИБКА — {type(e).__name__}: {e}")

        app = self._selected_app()
        L.append("")
        if app:
            L.append(f"Игра: {app.name}  (id {app.app_id})")
            have = os.path.exists(os.path.join(ICON_DIR, f"{app.app_id}.png"))
            L.append(f"Аватарка: {'загружена' if have else 'нет'} (hash: {app.icon or '—'})")
            L.append(f"Процессов в базе Discord (win32, не лаунчеры): {len(app.exes)}")
            for x in app.exes:
                full = os.path.join(WORK_DIR, "s0_0000000000", *x.split("/"))
                L.append(f"  • {x}   (длина полного пути: {len(full)})")
        else:
            L.append("Игра не выбрана — выбери её в списке и открой диагностику снова.")

        L.append("")
        L.append("Последние строки error.log:")
        try:
            with open(ERROR_LOG, "r", encoding="utf-8") as f:
                L.extend("  " + ln.rstrip() for ln in f.readlines()[-20:])
        except Exception:
            L.append("  (пусто)")
        text = "\n".join(L)

        win = tk.Toplevel(self.root)
        win.title("Диагностика")
        win.geometry("740x500")
        win.configure(bg=BG_DARK)
        try:
            win.iconphoto(False, self.logo)
        except Exception:
            pass
        box = scrolledtext.ScrolledText(win, bg=BG_PANEL, fg=TEXT_MAIN, font=("Consolas", 9),
                                        relief="flat", bd=0, highlightthickness=0)
        box.pack(fill="both", expand=True, padx=14, pady=(14, 8))
        box.insert("end", text)

        def copy():
            win.clipboard_clear()
            win.clipboard_append(text)
            self.log("Диагностика скопирована в буфер обмена.")

        self._button(win, "Копировать", "primary", copy).pack(pady=(0, 14))

    # ---------------- запуск процессов
    def start_selected(self):
        if os.name != "nt":
            messagebox.showerror("Ошибка", "Программа работает только на Windows.")
            return
        app = self._selected_app()
        if not app:
            self.log("[!] Сначала выбери игру в списке.")
            return
        choice = self.exe_var.get()
        targets = app.exes if choice.startswith("ALL") else [choice]

        source_bin = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                                  "System32", "PING.EXE")
        if not os.path.exists(source_bin):
            self.log(f"Не найден системный файл: {source_bin}")
            return

        minutes = self._get_minutes()
        mode = self._get_mode()
        self._save_config()

        for exe_rel in targets:
            if any(s.key == f"{app.name}|{exe_rel}" for s in self.sessions.values()):
                self.log(f"[!] {exe_rel} уже запущен для «{app.name}».")
                continue
            self._launch(app, exe_rel, mode, source_bin, minutes)

    def _spawn(self, s: Session, kind: str, source_bin: str):
        """Создаёт exe-заглушку в папке сессии и запускает её."""
        shutil.rmtree(s.dir, ignore_errors=True)
        target = os.path.join(s.dir, *s.exe_rel.split("/"))
        tdir = os.path.dirname(target)
        os.makedirs(tdir, exist_ok=True)
        s.kind = kind
        quiet = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        if kind == "pyw":
            if getattr(sys, "frozen", False):
                # Собранный .exe: копия самой программы работает как заглушка с аватаркой.
                shutil.copy2(sys.executable, target)
                env = {k: v for k, v in os.environ.items() if not k.startswith(("_MEI", "_PYI"))}
                env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
                return subprocess.Popen([target, "--stub", s.app.name, s.icon], env=env,
                                        cwd=tdir, creationflags=subprocess.CREATE_NO_WINDOW,
                                        **quiet)
            base = sys.base_prefix
            src = os.path.join(base, "pythonw.exe")
            if not os.path.exists(src):
                raise RuntimeError("pythonw.exe не найден")
            shutil.copy2(src, target)
            for pat in ("python3*.dll", "vcruntime*.dll"):
                for f in glob.glob(os.path.join(base, pat)):
                    shutil.copy2(f, tdir)
            with open(os.path.join(tdir, "pyvenv.cfg"), "w", encoding="utf-8") as f:
                f.write(f"home = {base}\ninclude-system-site-packages = false\n")
            stub = os.path.join(s.dir, "stub.py")
            with open(stub, "w", encoding="utf-8") as f:
                f.write(STUB_CODE)
            env = {k: v for k, v in os.environ.items() if k not in ("PYTHONHOME", "PYTHONPATH")}
            return subprocess.Popen([target, stub, s.app.name, s.icon], env=env, cwd=tdir, **quiet)

        shutil.copy2(source_bin, target)
        if kind == "ping_min":
            si = subprocess.STARTUPINFO()
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            si.wShowWindow = 7  # SW_SHOWMINNOACTIVE
            return subprocess.Popen([target, "-t", "127.0.0.1"], cwd=tdir, startupinfo=si,
                                    creationflags=subprocess.CREATE_NEW_CONSOLE, **quiet)
        return subprocess.Popen([target, "-t", "127.0.0.1"], cwd=tdir,
                                creationflags=subprocess.CREATE_NO_WINDOW, **quiet)

    def _launch(self, app: GameApp, exe_rel, mode, source_bin, minutes):
        s = Session(app, exe_rel, minutes)
        # аватарка игры (обычно уже скачана при выборе)
        try:
            _png, ico = fetch_icon(app, timeout=4)
            if ico:
                s.icon = ico
        except Exception as e:
            self.log(f"[!] Аватарка не загрузилась ({e}), использую иконку программы.")

        kind = {"window": "pyw", "console": "ping_min"}.get(mode, "ping_hid")
        try:
            s.proc = self._spawn(s, kind, source_bin)
        except Exception as e:
            log_error(traceback.format_exc())
            if kind == "pyw":
                self.log(f"[!] Режим с окном недоступен ({type(e).__name__}: {e}), "
                         f"запускаю свёрнутую консоль.")
                try:
                    s.proc = self._spawn(s, "ping_min", source_bin)
                except Exception as e2:
                    self.log(f"[ОШИБКА] {exe_rel}: {type(e2).__name__}: {e2}")
                    shutil.rmtree(s.dir, ignore_errors=True)
                    return
            else:
                self.log(f"[ОШИБКА] {exe_rel}: {type(e).__name__}: {e}")
                shutil.rmtree(s.dir, ignore_errors=True)
                return

        self.sessions[s.id] = s
        s.img = self._photo(app, 4) or self.logo_row
        self.tree.insert("", "end", iid=str(s.id), image=s.img, values=(
            app.name, exe_rel, KIND_LABEL[s.kind], "00:00",
            self._fmt(minutes * 60) if minutes else "∞"))
        self.log(f"[OK] «{app.name}» → {exe_rel} · {KIND_LABEL[s.kind]} (PID {s.proc.pid})")
        self._update_status()
        self.root.after(1800, lambda sid=s.id, sb=source_bin: self._check_alive(sid, sb))

    def _check_alive(self, sid, source_bin):
        s = self.sessions.get(sid)
        if not s:
            return
        if s.proc.poll() is not None:
            if s.kind == "pyw":
                self.log("[!] Окно-заглушка не запустилось, перехожу на свёрнутую консоль.")
                try:
                    s.proc = self._spawn(s, "ping_min", source_bin)
                    if self.tree.exists(str(sid)):
                        self.tree.set(str(sid), "kind", KIND_LABEL[s.kind])
                    self.root.after(1200, lambda: self._check_alive(sid, source_bin))
                    return
                except Exception as e:
                    self.log(f"[ОШИБКА] фолбэк не удался: {e}")
            self.log(f"[!] {s.exe_rel} завершился сразу (код {s.proc.returncode}).")
            s.checked = True
            self.stop_session(sid)
            return
        s.checked = True

    def _kill(self, s: Session):
        p = s.proc
        if p and p.poll() is None:
            try:  # убиваем всё дерево процессов (у onefile-exe есть дочерний процесс)
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                               creationflags=subprocess.CREATE_NO_WINDOW, timeout=6)
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass
            try:
                p.wait(timeout=3)
            except Exception:
                pass
        for _ in range(4):
            shutil.rmtree(s.dir, ignore_errors=True)
            if not os.path.exists(s.dir):
                break
            time.sleep(0.2)

    def stop_session(self, sid, reason=""):
        s = self.sessions.pop(sid, None)
        if not s:
            return
        self._kill(s)
        if self.tree.exists(str(sid)):
            self.tree.delete(str(sid))
        self.log(f"Остановлено: «{s.app.name}» / {s.exe_rel}{(' — ' + reason) if reason else ''}")
        self._update_status()

    def stop_selected_session(self):
        for iid in self.tree.selection():
            self.stop_session(int(iid))

    def stop_all(self):
        for sid in list(self.sessions):
            self.stop_session(sid)

    def _update_status(self):
        n = len(self.sessions)
        if n:
            self.set_status(f"● Работает: {n}", SUCCESS)
        else:
            self.set_status(f"● База готова · {len(self.all_apps)}", TEXT_MUTED)

    def _tick(self):
        now = time.time()
        for sid, s in list(self.sessions.items()):
            if s.checked and s.proc.poll() is not None:
                self.stop_session(sid, "процесс завершился")
                continue
            if s.deadline and now >= s.deadline:
                self.stop_session(sid, "время вышло")
                continue
            if self.tree.exists(str(sid)):
                left = self._fmt(s.deadline - now) if s.deadline else "∞"
                self.tree.item(str(sid), values=(
                    s.app.name, s.exe_rel, KIND_LABEL[s.kind], self._fmt(now - s.start), left))
        self.root.after(1000, self._tick)

    def on_close(self):
        self.stop_all()
        self._save_config()
        shutil.rmtree(WORK_DIR, ignore_errors=True)
        self.root.destroy()


def main():
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # чёткий текст на HiDPI
    except Exception:
        pass
    try:
        import ctypes
        # свой AppUserModelID: в панели задач будет иконка программы, а не Python
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("OrbRunner.App")
    except Exception:
        pass
    root = tk.Tk()
    OrbRunnerApp(root)
    root.mainloop()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log_error(traceback.format_exc())
        try:
            messagebox.showerror("Orb Runner", f"Критическая ошибка. Подробности:\n{ERROR_LOG}")
        except Exception:
            pass

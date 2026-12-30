"""win-try.py OUT LABEL=EXE... : a try with real key and mouse events (SendInput) on Windows, each build with a new profile and the same made-up mailbox.
Alt+Tab away and back, both Shift keys, wheel over list and message, dragging by the title bar, a start in the tray and opening it there, typing right
after coming back. Then the wakeups of the app while the mouse moves beside its window. A picture for each step, compared between the first build and the others."""
import collections, ctypes, datetime, importlib.util, json, os, random, shutil, sqlite3, subprocess, sys, threading, time, traceback, winreg, zlib
from ctypes import wintypes as w
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import demo_server as ds
import winproc as p
OUT = Path(sys.argv[1]).resolve(); OUT.mkdir(parents=True, exist_ok=True); BUILDS = [a.split("=", 1) for a in sys.argv[2:]]
DATA, CACHE = Path(os.environ["APPDATA"]) / "flectar-mail", Path(os.environ["LOCALAPPDATA"]) / "flectar-mail"
PORT, NAME, WORD = 14143, "testuser", "made-up"; BEGAN = time.monotonic(); RESULT = {}; SHOTS = collections.defaultdict(dict); u, k, g = p.u, p.k, p.g
def say(*a): print(f"{time.monotonic() - BEGAN:6.1f}", *a, flush=True)
winmm = ctypes.WinDLL("winmm"); winmm.timeBeginPeriod(1)

# --- input
class MI(ctypes.Structure): _fields_ = [("dx", w.LONG), ("dy", w.LONG), ("data", w.DWORD), ("flags", w.DWORD), ("time", w.DWORD), ("extra", ctypes.c_size_t)]
class KI(ctypes.Structure): _fields_ = [("vk", w.WORD), ("scan", w.WORD), ("flags", w.DWORD), ("time", w.DWORD), ("extra", ctypes.c_size_t)]
class U(ctypes.Union): _fields_ = [("m", MI), ("k", KI)]
class INPUT(ctypes.Structure): _fields_ = [("type", w.DWORD), ("u", U)]
u.SendInput.argtypes = [w.UINT, ctypes.POINTER(INPUT), ctypes.c_int]; u.GetForegroundWindow.restype = w.HWND
def send(i):
    if u.SendInput(1, ctypes.byref(i), ctypes.sizeof(INPUT)) != 1: raise OSError("SendInput", ctypes.get_last_error())
def mouse(flags, x=None, y=None, data=0):
    i = INPUT(type=0); i.u.m.flags = flags; i.u.m.data = data & 0xFFFFFFFF
    if x is not None: i.u.m.flags |= 0x8001; i.u.m.dx = (x * 65536 + 32768) // W; i.u.m.dy = (y * 65536 + 32768) // H
    send(i)
SCAN = {0xA0: 0x2A, 0xA1: 0x36}; EXT = {0x25, 0x26, 0x27, 0x28}
def key(vk, down): i = INPUT(type=1); i.u.k.vk = vk; i.u.k.scan = SCAN.get(vk) or u.MapVirtualKeyW(vk, 0); i.u.k.flags = (0 if down else 2) | (1 if vk in EXT else 0); send(i)
def tap(vk): key(vk, True); time.sleep(.03); key(vk, False); time.sleep(.05)
def typ(text): [tap(ord(c.upper())) for c in text]
ALT, TAB, LS, RS, CTRL = 0xA4, 9, 0xA0, 0xA1, 0xA2
W, H = 1920, 1080

# --- window
u.ClientToScreen.argtypes = [w.HWND, ctypes.POINTER(w.POINT)]; u.GetWindowRect.argtypes = [w.HWND, ctypes.POINTER(w.RECT)]; u.IsZoomed.argtypes = [w.HWND]; u.ShowWindow.argtypes = [w.HWND, ctypes.c_int]
u.GetClassNameW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]; u.FindWindowExW.argtypes = [w.HWND, w.HWND, w.LPCWSTR, w.LPCWSTR]; u.FindWindowExW.restype = w.HWND; u.GetWindowTextW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
def pid_of(h): q = w.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(q)); return q.value
def cls(h): t = ctypes.create_unicode_buffer(200); u.GetClassNameW(h, t, 200); return t.value
def shown():
    out = []
    def one(h, _):
        if u.IsWindowVisible(h) and not u.GetWindow(h, 4):
            r = w.RECT(); u.GetWindowRect(h, ctypes.byref(r)); t = ctypes.create_unicode_buffer(100); u.GetWindowTextW(h, t, 100)
            if r.right > r.left and r.bottom > r.top: out.append((h, pid_of(h), cls(h), t.value))
        return True
    u.EnumWindows(p.ENUM(one), 0); return out
def tidy(*keep):
    for h, q, c, t in shown():
        if q not in keep and c not in ("Shell_TrayWnd", "Shell_SecondaryTrayWnd", "Progman", "WorkerW"): u.ShowWindow(h, 0); say("hidden:", c, t)
def grab():
    for f in (u.GetDC, g.CreateCompatibleDC, g.CreateDIBSection, g.SelectObject): f.restype = w.HANDLE
    s = w.HANDLE(u.GetDC(None)); m = w.HANDLE(g.CreateCompatibleDC(s)); head = (ctypes.c_int * 10)(40, W, -H, 1 | 32 << 16); bits = p.PTR()
    d = w.HANDLE(g.CreateDIBSection(s, head, 0, ctypes.byref(bits), None, 0)); old = w.HANDLE(g.SelectObject(m, d)); g.BitBlt(m, 0, 0, W, H, s, 0, 0, 0x40CC0020); g.GdiFlush()
    b = ctypes.string_at(bits, W * H * 4); g.SelectObject(m, old); g.DeleteObject(d); g.DeleteDC(m); u.ReleaseDC(None, s); return b
def cut(b, x, y, cw, ch): return b"".join(b[(r * W + x) * 4:(r * W + x + cw) * 4] for r in range(max(0, y), min(H, y + ch)))
def differ(a, b): return 0 if a == b else sum(a[i:i + 3] != b[i:i + 3] for i in range(0, min(len(a), len(b)), 4)) + abs(len(a) - len(b)) // 4
def png(file, width, height, px):
    import struct
    rgb = bytearray(width * height * 3); rgb[0::3], rgb[1::3], rgb[2::3] = px[2::4], px[1::4], px[0::4]
    rows = b"".join(b"\0" + rgb[y * width * 3:(y + 1) * width * 3] for y in range(height)); part = lambda n, x: struct.pack(">I", len(x)) + n + x + struct.pack(">I", zlib.crc32(n + x))
    Path(file).write_bytes(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(rows, 6)) + part(b"IEND", b""))

# --- mailbox
class Live(ds.Session):
    def do_idle(self, rest, by_uid): self.say("+ idling"); self.rfile.readline()
def mailbox():
    spec = importlib.util.spec_from_file_location("made", HERE / "generate-benchmark-mailbox.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    random.seed(20261103); make = m.Generator(20261103, time.time() - 86400 * 3); boxes = {"Drafts": [], "Trash": [], "Junk": []}; at = 0
    for name, count in (("INBOX", 160), ("Archive", 30), ("Sent", 10)):
        mails = sorted((make.message(i) for i in range(at, at + count)), key=lambda x: x[0]); at += count
        boxes[name] = [ds.Message(uid, raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"), datetime.datetime.fromtimestamp(sent).astimezone(), ["\\Seen"]) for uid, (sent, raw, flags) in enumerate(mails, 1)]
    s = ds.Server(PORT, {NAME: boxes}, {"Sent": r"\Sent", "Archive": r"\Archive", "Junk": r"\Junk", "Trash": r"\Trash", "Drafts": r"\Drafts"}, WORD, str(OUT / "server.log")); s.RequestHandlerClass = Live; s.start()
def account(background):
    settings = {"mailHistory": "all", "download": "messages", "security": {"signingFingerprint": "", "signByDefault": False, "requireEncryption": False, "recipientKeys": {}},
                "connection": {"incomingSecurity": "none", "smtpSecurity": "none", "trustedCertificatePem": "", "certificateExceptions": [], "proxy": {"use": "app"}, "incomingLogin": "automatic", "smtpLogin": "automatic"}}
    c = sqlite3.connect(DATA / "flectar-mail.db"); c.execute("PRAGMA foreign_keys = ON")
    c.execute("INSERT OR IGNORE INTO accounts (id, email, name, display_name, provider, auth_kind, mail_protocol, username, incoming_host, incoming_port, smtp_host, smtp_port, created_at, settings_json, sort_order)"
              " VALUES (1, 'testuser@flectar.test', 'Test', 'Test User', 'generic', 'password', 'imap', ?, '127.0.0.1', ?, '127.0.0.1', ?, ?, ?, 0)", (NAME, PORT, PORT + 1, int(time.time() * 1000), json.dumps(settings)))
    c.execute("INSERT OR REPLACE INTO app_settings VALUES ('settings', ?)", (json.dumps({"theme": "light", "undoSendSeconds": 10, "loadRemoteImages": False, "keepRunningOnClose": True, "showTrayIcon": True, "startInBackground": background}),)); c.commit(); c.close()
def ask(sql):
    try:
        c = sqlite3.connect(f"file:{DATA / 'flectar-mail.db'}?mode=ro", uri=True, timeout=5)
        try: return c.execute(sql).fetchall()
        finally: c.close()
    except sqlite3.Error: return []
def promote():  # Windows keeps new tray icons in the overflow. This is the switch in its settings that puts them on the taskbar.
    n = 0
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\NotifyIconSettings") as top:
            for i in range(winreg.QueryInfoKey(top)[0]):
                with winreg.OpenKey(top, winreg.EnumKey(top, i), 0, winreg.KEY_ALL_ACCESS) as one:
                    try: path = winreg.QueryValueEx(one, "ExecutablePath")[0]
                    except OSError: path = ""
                    if "flectar" in path.lower(): winreg.SetValueEx(one, "IsPromoted", 0, winreg.REG_DWORD, 1); n += 1
    except OSError as e: say("tray settings:", repr(e))
    say("tray icons put on the taskbar:", n)

class App:
    def __init__(self, exe, *args):
        ready = threading.Event(); self.exe = exe; self.p = subprocess.Popen([exe, *args], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, env=dict(os.environ, FLECTAR_STARTUP_METRICS="1"))
        def read():
            for l in iter(self.p.stderr.readline, b""):
                t = l.decode("utf-8", "replace").rstrip()
                if "core_ready_frame" in t: ready.set()
                if "Presenting" in t or "panic" in t or "rror" in t: say("   app:", t[:200])
        threading.Thread(target=read, daemon=True).start(); self.ready = ready; self.h = k.OpenProcess(0x1F0FFF, False, self.p.pid)
    def hwnd(self): return p.window(self.p.pid)[0]
    def end(self): subprocess.run(["taskkill", "/F", "/PID", str(self.p.pid)], capture_output=True); self.p.wait(20); time.sleep(1.5)

def run(label, exe):
    R = RESULT.setdefault(label, collections.OrderedDict()); note = lambda n, v: (R.__setitem__(n, v), say(f"{label}: {n}: {v}"))
    for d in (DATA, CACHE): shutil.rmtree(d, ignore_errors=True)
    CACHE.mkdir(parents=True); looked = json.dumps({"checked_at": int(time.time() * 1000), "newest": None, "dismissed": None}); (CACHE / "update-check.json").write_text(looked)
    a = App(exe); a.ready.wait(60); end = time.monotonic() + 40
    while not ask("SELECT 1 FROM labels") and time.monotonic() < end: time.sleep(.3)
    time.sleep(2); a.end(); account(False); p.password(json.loads((DATA / "keyring.json").read_text())["service"], "1:password", WORD)
    a = App(exe); end = time.monotonic() + 120; n = 0
    while n < 200 and time.monotonic() < end: time.sleep(1); n = (ask("SELECT count(*) FROM messages WHERE body_state = 'cached'") or [(0,)])[0][0]
    note("mails fetched", n); time.sleep(3); promote(); a.end(); (DATA / "tabs.json").unlink(missing_ok=True)

    typed = OUT / f"{label}-other.txt"; other = subprocess.Popen([sys.executable, "-I", str(HERE / "other.py"), str(typed)]); time.sleep(2); a = None
    try:
        for tray in (False, True):
            pre = "tray " if tray else ""
            if tray: account(True)
            a = App(exe, *(["--background"] if tray else [])); a.ready.wait(60); time.sleep(4)
            if tray:
                note("tray: window shown after the start", bool(a.hwnd())); tidy(a.p.pid, other.pid); measure(R, note, a, "in the tray, never opened"); opened(note, a)
            h = a.hwnd(); end = time.monotonic() + 20
            while not h and time.monotonic() < end: time.sleep(.3); h = a.hwnd()
            if not h: note(pre + "window", "none"); continue
            note(pre + "in front right after the start", u.GetForegroundWindow() == h)
            tidy(a.p.pid, other.pid)
            if u.IsZoomed(h): u.ShowWindow(h, 9); time.sleep(.5)
            r, c = w.RECT(), w.RECT(); u.SetWindowPos(h, None, 60, 40, 1320, 800, 0x14); time.sleep(.6); u.GetWindowRect(h, ctypes.byref(r)); u.GetClientRect(h, ctypes.byref(c))
            u.SetWindowPos(h, None, 60, 40, 1320 + (r.right - r.left - c.right), 800 + (r.bottom - r.top - c.bottom), 0x14); time.sleep(1); u.GetClientRect(h, ctypes.byref(c)); note(pre + "inside of the window", (c.right, c.bottom))
            def org(): q = w.POINT(0, 0); u.ClientToScreen(h, ctypes.byref(q)); return q.x, q.y
            def look(): return cut(grab(), *org(), c.right, c.bottom)
            def settle(least=.5, most=4):
                time.sleep(least); b = look(); quiet = time.monotonic(); end = time.monotonic() + most
                while time.monotonic() < end and time.monotonic() - quiet < .7:
                    time.sleep(.1); n = look()
                    if n != b: b, quiet = n, time.monotonic()
                return b
            def shot(name): b = settle(); SHOTS[pre + name][label] = b; png(OUT / f"{label}-{(pre + name).replace(' ', '-')}.png", c.right, c.bottom, b); return b
            def at(x, y): ox, oy = org(); mouse(0, ox + x, oy + y); time.sleep(.08)
            def click(x, y): at(x, y); mouse(2); time.sleep(.04); mouse(4); settle()
            def wheel(x, y, n, d): at(x, y); [(mouse(0x800, data=d * 120), time.sleep(.05)) for _ in range(n)]
            def did(name, act): b = look(); act(); note(pre + name, f"{differ(b, shot(name))} pixels changed")
            def front(): f = u.GetForegroundWindow(); return "app" if f == h else "other" if f and pid_of(f) == other.pid else f"{cls(f) if f else None}"
            def alttab(): key(ALT, True); time.sleep(.1); tap(TAB); time.sleep(.25); key(ALT, False); time.sleep(.9)
            text = lambda: typed.read_text() if typed.exists() else ""
            # The other program was in front last, then ours, so that Alt+Tab goes between the two.
            oh = next((x[0] for x in shown() if x[1] == other.pid), None); r = w.RECT(); u.GetWindowRect(oh, ctypes.byref(r)); mouse(0, r.left + 200, r.top + 150); time.sleep(.1); mouse(2); mouse(4); time.sleep(.5); say("after a click on the other:", front())
            click(700, 10); note(pre + "in front after a click on the title bar", front())
            click(480, 160); at(700, 20); shot("open"); did("click on row 2", lambda: click(480, 256))
            did("wheel over the list down", lambda: wheel(480, 400, 6, -1)); did("wheel over the list up", lambda: wheel(480, 400, 6, 1))
            click(450, 76); typ("ab"); time.sleep(.3); t0 = text(); alttab(); note(pre + "after Alt+Tab", front()); tap(ord("X")); tap(LS); tap(RS); time.sleep(.4); note(pre + "typed in the other program", text()[len(t0):])
            alttab(); note(pre + "after Alt+Tab back", front())
            typ("c"); shot("typed right after coming back")  # abc
            key(LS, True); typ("d"); key(LS, False); typ("e"); key(RS, True); typ("f"); key(RS, False); typ("g"); shot("both Shift keys")  # abcDeFg
            key(RS, True); tap(0x25); tap(0x25); key(RS, False); shot("marked with the right Shift"); tap(8); key(LS, True); tap(0x25); key(LS, False); shot("marked with the left Shift"); tap(0x27)  # abcDe
            key(LS, True); alttab(); say("with Shift held:", front()); key(LS, False); time.sleep(.2)
            if front() != "app": alttab()
            note(pre + "in front after Shift was let go elsewhere", front()); typ("h"); shot("after Shift was let go elsewhere")  # abcDeh
            key(CTRL, True); tap(ord("A")); key(CTRL, False); tap(8); tap(0x1B); settle(); click(480, 256)
            u.SetWindowPos(h, None, 60, 40, r_w(h) - 320, r_h(h) - 160, 0x14); time.sleep(1); u.GetClientRect(h, ctypes.byref(c)); shot("small")
            x0, y0 = org(); at(700, 12); mouse(2); time.sleep(.15); [(mouse(0, x0 + 700 + 8 * i, y0 + 12 + 5 * i), time.sleep(.02)) for i in range(1, 21)]; time.sleep(.1); mouse(4); time.sleep(.8); x1, y1 = org(); note(pre + "dragged by the title bar by, asked for 160 and 100", (x1 - x0, y1 - y0)); shot("dragged")
            did("click on row 3 after the drag", lambda: click(480, 352)); did("wheel over the message down", lambda: wheel(840, 500, 6, -1)); did("wheel over the message up", lambda: wheel(840, 500, 6, 1))
            if not tray:
                u.SetWindowPos(h, None, 60, 40, r_w(h) + 320, r_h(h) + 160, 0x14); time.sleep(1); click(700, 10); measure(R, note, a, f"in front ({front()}), mouse beside the window")
                alttab(); measure(R, note, a, f"another window in front ({front()})")
            note(pre + "still running", a.p.poll() is None); a.end(); a = None
    finally:
        for v in (ALT, LS, RS, CTRL): key(v, False)
        if a: a.end()
        other.kill()

def r_w(h): r = w.RECT(); u.GetWindowRect(h, ctypes.byref(r)); return r.right - r.left
def r_h(h): r = w.RECT(); u.GetWindowRect(h, ctypes.byref(r)); return r.bottom - r.top
class NID(ctypes.Structure): _fields_ = [("cb", w.DWORD), ("hwnd", w.HWND), ("id", w.UINT), ("guid", ctypes.c_byte * 16)]
def opened(note, a):
    """Opens the app at its icon: a click with the mouse where Windows says it is, else the message the taskbar would send for one."""
    sh = ctypes.WinDLL("shell32"); sh.Shell_NotifyIconGetRect.argtypes = [ctypes.POINTER(NID), ctypes.POINTER(w.RECT)]; sh.Shell_NotifyIconGetRect.restype = ctypes.c_long; t = None
    while True:
        t = u.FindWindowExW(None, t, "SlintSystemTrayWindow", None)
        if not t or pid_of(t) == a.p.pid: break
    r = w.RECT(); code = sh.Shell_NotifyIconGetRect(ctypes.byref(NID(cb=ctypes.sizeof(NID), hwnd=t, id=1)), ctypes.byref(r)); note("tray: icon", f"window {bool(t)}, code {code & 0xFFFFFFFF:#x}, at {r.left},{r.top} to {r.right},{r.bottom}"); p.picture(OUT / f"tray-{a.p.pid}.png")
    if code == 0 and r.right > r.left:
        mouse(0, (r.left + r.right) // 2, (r.top + r.bottom) // 2); time.sleep(.4); mouse(2); time.sleep(.05); mouse(4); time.sleep(3)
    if a.hwnd(): note("tray: opened by", "a click on the icon"); return
    if t: u.PostMessageW(t, 0x8001, 1, 0x202); time.sleep(3)
    note("tray: opened by", "the taskbar's message" if a.hwnd() else "nothing")

def measure(R, note, a, state, secs=4):
    """Context switches of all the app's threads and its processor time a second while the mouse moves from 1450 to 1850, where no window of the app is."""
    for what, hz in (("nothing", 0), ("125 moves", 125), ("1000 moves", 1000)):
        mouse(0, 1450, 700); time.sleep(1.5); s0, c0, t0 = p.threads(a.p.pid), p.cpu(a.h), time.perf_counter(); n = 0
        while (t := time.perf_counter()) - t0 < secs:
            if hz and int((t - t0) * hz) >= n: i = n % 400; mouse(0, 1450 + (i if i < 200 else 400 - i) * 2, 700); n += 1
            else: time.sleep(.0004 if hz else .05)
        t = time.perf_counter() - t0; s1, c1 = p.threads(a.p.pid), p.cpu(a.h); by = collections.Counter()
        for i, v in s1.items():
            if v - s0.get(i, 0) > 0: by[p.thread_name(a.h, i)] += v - s0.get(i, 0)
        note(f"{state}, {what} a second", f"wakeups {sum(by.values()) / t:.1f} a second, processor {(c1 - c0) / t:.1f} ms a second, sent {n / t:.0f}, {[(x, round(y / t, 1)) for x, y in by.most_common(3)]}")

p.screen(W, H); say("screen", u.GetSystemMetrics(0), u.GetSystemMetrics(1), "windows", shown()); mailbox(); bad = 0
for label, exe in BUILDS:
    try: run(label, str(Path(exe).resolve()))
    except Exception: bad = 1; traceback.print_exc(); p.picture(OUT / f"{label}-failed.png")
print("\n== the steps, each build")
for n in dict.fromkeys(n for r in RESULT.values() for n in r): print(f"{n}\n" + "\n".join(f"     {l:8} {r.get(n)}" for l, r in RESULT.items()))
print("\n== pixels that differ from the first build")
for n, s in SHOTS.items():
    first = s.get(BUILDS[0][0]); print(f"{n[:50]:50}", {l: (differ(first, b) if first and len(first) == len(b) else "another size") for l, b in s.items() if l != BUILDS[0][0]})
(OUT / "report.json").write_text(json.dumps(RESULT, indent=1)); sys.exit(bad)

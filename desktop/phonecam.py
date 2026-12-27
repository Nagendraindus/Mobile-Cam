import io, json, os, re, socket, sys, threading, time, urllib.request
from pathlib import Path
import customtkinter as ctk
import numpy as np
import pyvirtualcam
from PIL import Image, ImageDraw, ImageEnhance, ImageOps

CONFIG = Path(os.environ.get("APPDATA", Path.home())) / "phonecam.json"
status, color, latest = "Ready", "gray", None
stop, worker = threading.Event(), None
found, opts = None, {"mirror": False, "rotate": 0}

DEFAULTS = {"auto": False, "brightness": 1.0, "contrast": 1.0, "saturation": 1.0,
            "warmth": 0.0, "sharpness": 1.0}
fx = dict(DEFAULTS)

def enhance(img):  # effects left at their default are skipped
    if fx["auto"]:
        img = ImageOps.autocontrast(img, cutoff=1, preserve_tone=True)
    for name, tool in (("brightness", ImageEnhance.Brightness), ("contrast", ImageEnhance.Contrast),
                       ("saturation", ImageEnhance.Color), ("sharpness", ImageEnhance.Sharpness)):
        if abs(fx[name] - 1) > 0.02:
            img = tool(img).enhance(fx[name])
    warm = fx["warmth"]
    if abs(warm) > 0.01:
        r, g, b = img.split()
        r = r.point(lambda v: min(255, int(v * (1 + warm))))
        b = b.point(lambda v: min(255, int(v * (1 - warm))))
        img = Image.merge("RGB", (r, g, b))
    return img

note = ""

def capture(mode, host, code):
    global note
    try:
        if mode == "Snapshot":
            if latest is None:
                note = "Start the webcam first"
                return
            img = latest.copy()
        else:
            note = "Taking photo..."
            with urllib.request.urlopen(f"http://{host}:8080/photo?pin={code}", timeout=15) as r:
                if r.headers.get("Content-Type") != "image/jpeg":
                    note = "Wrong PIN or old phone app"
                    return
                img = ImageOps.exif_transpose(Image.open(io.BytesIO(r.read()))).convert("RGB")
            img = enhance(img)
            if opts["rotate"]:
                img = img.rotate(-opts["rotate"], expand=True)
            if opts["mirror"]:
                img = ImageOps.mirror(img)
        folder = Path.home() / "Pictures" / "PhoneCam"
        folder.mkdir(parents=True, exist_ok=True)
        name = f"PhoneCam_{time.strftime('%Y%m%d_%H%M%S')}_{time.time_ns() % 1000000}.jpg"
        img.save(folder / name, quality=95)
        note = "Saved to Pictures\\PhoneCam"
    except Exception as e:
        note = f"Capture failed: {e}"

def load():
    try:
        return json.loads(CONFIG.read_text())
    except Exception:
        return {}

def save(**values):
    CONFIG.write_text(json.dumps({**load(), **values}))

def discover():
    global found, status, color
    status, color = "Searching for phone...", "orange"
    try:
        hosts = socket.gethostbyname_ex(socket.gethostname())[2]
        for local in hosts:  # try every network adapter
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
                s.settimeout(1.5)
                try:
                    s.bind((local, 0))
                    s.sendto(b"PHONECAM?", ("255.255.255.255", 8765))
                    data, addr = s.recvfrom(64)
                    if data == b"PHONECAM!":
                        found, status, color = addr[0], "Phone found", "green"
                        return
                except OSError:
                    pass
        status, color = "Phone not found. Open the phone app or type the IP", "gray"
    except OSError as e:
        status, color = f"Search failed: {e}", "red"

def search():
    if not (worker and worker.is_alive()):
        threading.Thread(target=discover, daemon=True).start()

def clean_ip(text):
    text = re.sub(r"^\s*https?://", "", text.strip(), flags=re.I)
    return re.split(r"[:/?]", text)[0]

def open_camera():
    try:  # Unity Capture, which can be installed as "PhoneCam"
        return pyvirtualcam.Camera(width=1280, height=720, fps=30, backend="unitycapture")
    except Exception:  # otherwise OBS Virtual Camera
        return pyvirtualcam.Camera(width=1280, height=720, fps=30)

def run(host, code):
    global status, color, latest
    try:
        status, color = "Connecting...", "orange"
        with urllib.request.urlopen(f"http://{host}:8080/video?pin={code}", timeout=10) as r:
            if not r.headers.get("Content-Type", "").startswith("multipart"):
                status, color = "Wrong PIN", "red"
                return
            save(ip=host, pin=code)
            with open_camera() as cam:
                status, color = f"Live on: {cam.device}", "green"
                while not stop.is_set():
                    line = r.readline()
                    if not line:
                        raise ConnectionError("phone disconnected")
                    if line.startswith(b"Content-Length:"):
                        size = int(line.split(b":")[1])
                        r.readline()
                        img = Image.open(io.BytesIO(r.read(size))).convert("RGB")
                        img = enhance(img)
                        if opts["rotate"]:
                            img = img.rotate(-opts["rotate"], expand=True)
                        if opts["mirror"]:
                            img = ImageOps.mirror(img)
                        latest = ImageOps.pad(img, (1280, 720))
                        cam.send(np.array(latest))
        status, color = "Stopped", "gray"
    except Exception as e:
        status, color = f"Error: {e}", "red"
    finally:
        latest = None

def toggle():
    global worker, status, color
    if worker and worker.is_alive():
        stop.set()
        return
    host, code = clean_ip(ip.get()), pin.get().strip()
    if not host or not code:
        status, color = "Enter the IP and PIN", "red"
        return
    stop.clear()
    worker = threading.Thread(target=run, args=(host, code), daemon=True)
    worker.start()

ctk.set_appearance_mode("dark")
app = ctk.CTk()
app.title("PhoneCam")
icon = Path(getattr(sys, "_MEIPASS", Path(__file__).parent)) / "phonecam.ico"
app.after(300, lambda: app.iconbitmap(str(icon)))
app.geometry("820x740")
app.resizable(False, False)

side = ctk.CTkFrame(app, width=260, corner_radius=0)
side.pack(side="left", fill="y")
side.pack_propagate(False)
ctk.CTkLabel(side, text="PhoneCam", font=("Segoe UI", 26, "bold")).pack(pady=(28, 4))
ctk.CTkLabel(side, text="Your phone as a webcam", text_color="gray").pack(pady=(0, 24))
ip = ctk.CTkEntry(side, placeholder_text="Phone IP", width=210, height=38)
ip.pack(pady=6)
pin = ctk.CTkEntry(side, placeholder_text="PIN", width=210, height=38)
pin.pack(pady=6)
button = ctk.CTkButton(side, text="Start webcam", width=210, height=42, command=toggle)
button.pack(pady=18)
label = ctk.CTkLabel(side, wraplength=220)
label.pack(pady=4)
view = ctk.CTkLabel(app, text="Preview", width=528, height=297, fg_color="black", corner_radius=12)
view.pack(side="right", padx=16)

ctk.CTkButton(side, text="Find phone", width=210, fg_color="#374151", command=search).pack(before=ip, pady=(0, 6))
cfg = load()
ip.insert(0, cfg.get("ip", ""))
pin.insert(0, cfg.get("pin", ""))
opts.update(mirror=cfg.get("mirror", False), rotate=cfg.get("rotate", 0))

fx.update(cfg.get("fx", {}))
panel = None

def set_fx(name, value):
    fx[name] = value
    save(fx=fx)

def reset_fx():
    global panel
    fx.update(DEFAULTS)
    save(fx=fx)
    panel.destroy()
    panel = None
    open_enhance()

def open_enhance():
    global panel
    if panel is not None and panel.winfo_exists():
        panel.focus()
        return
    panel = ctk.CTkToplevel(app)
    panel.title("Enhance")
    panel.geometry("300x470")
    panel.resizable(False, False)
    panel.attributes("-topmost", True)
    auto = ctk.CTkSwitch(panel, text="Auto-enhance", command=lambda: set_fx("auto", bool(auto.get())))
    auto.pack(pady=(20, 8))
    if fx["auto"]:
        auto.select()
    for name, low, high in (("brightness", 0.5, 1.5), ("contrast", 0.5, 1.5), ("saturation", 0.0, 2.0),
                            ("warmth", -0.25, 0.25), ("sharpness", 0.0, 3.0)):
        ctk.CTkLabel(panel, text=name.title()).pack(pady=(8, 0))
        slider = ctk.CTkSlider(panel, from_=low, to=high, width=240, command=lambda v, n=name: set_fx(n, v))
        slider.set(fx[name])
        slider.pack()
    ctk.CTkButton(panel, text="Reset", command=reset_fx).pack(pady=20)

ctk.CTkButton(side, text="Enhance", width=210, fg_color="#374151", command=open_enhance).pack(pady=(8, 4))

def shutter_icon():
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((8, 8, 248, 248), outline="white", width=14)
    d.ellipse((40, 40, 216, 216), fill="white")
    return ctk.CTkImage(im, size=(56, 56))

def shoot():
    args = (mode.get(), clean_ip(ip.get()), pin.get().strip())
    threading.Thread(target=capture, args=args, daemon=True).start()

mode = ctk.CTkSegmentedButton(side, values=["Snapshot", "Camera"], width=210)
mode.set("Snapshot")
mode.pack(pady=(8, 4))
ctk.CTkButton(side, text="", image=shutter_icon(), width=64, height=64, corner_radius=32,
              fg_color="transparent", hover_color="#374151", command=shoot).pack()
shot = ctk.CTkLabel(side, text="", wraplength=220, height=20)
shot.pack()

def set_option(key, value):
    opts[key] = value
    save(**{key: value})

def show_preview():
    on = bool(preview_on.get())
    if on:
        view.pack(side="right", padx=16)
    else:
        view.pack_forget()
    app.geometry("820x740" if on else "260x740")
    save(preview=on)

mirror = ctk.CTkSwitch(side, text="Mirror", command=lambda: set_option("mirror", bool(mirror.get())))
mirror.pack(pady=4)
if opts["mirror"]:
    mirror.select()
turn = ctk.CTkOptionMenu(side, values=["Rotate 0°", "Rotate 90°", "Rotate 180°", "Rotate 270°"], width=210,
                         command=lambda v: set_option("rotate", int(re.sub(r"\D", "", v))))
turn.set(f"Rotate {opts['rotate']}°")
turn.pack(pady=4)
preview_on = ctk.CTkSwitch(side, text="Show preview", command=show_preview)
preview_on.pack(pady=4)
if cfg.get("preview", True):
    preview_on.select()
app.bind("<Return>", lambda e: toggle())

shown = None
def refresh():
    global shown, found
    if found:
        ip.delete(0, "end")
        ip.insert(0, found)
        found = None
    label.configure(text=status, text_color=color)
    shot.configure(text=note)
    busy = worker is not None and worker.is_alive()
    button.configure(text="Stop" if busy else "Start webcam")
    if latest is not shown:
        shown = latest
        if shown is None:
            view.configure(image=ctk.CTkImage(Image.new("RGB", (16, 9)), size=(528, 297)), text="Preview")
        else:
            view.configure(image=ctk.CTkImage(shown, size=(528, 297)), text="")
    app.after(66, refresh)

show_preview()
search()
refresh()
app.mainloop()

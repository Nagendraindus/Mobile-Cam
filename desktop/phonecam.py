import io, json, os, re, threading, urllib.request
from pathlib import Path
import customtkinter as ctk
import numpy as np
import pyvirtualcam
from PIL import Image, ImageOps

CONFIG = Path(os.environ.get("APPDATA", Path.home())) / "phonecam.json"
status, color, latest = "Ready", "gray", None
stop, worker = threading.Event(), None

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
            CONFIG.write_text(json.dumps({"ip": host}))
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
app.geometry("820x420")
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

try:
    ip.insert(0, json.loads(CONFIG.read_text())["ip"])
except Exception:
    pass
app.bind("<Return>", lambda e: toggle())

shown = None
def refresh():
    global shown
    label.configure(text=status, text_color=color)
    busy = worker is not None and worker.is_alive()
    button.configure(text="Stop" if busy else "Start webcam")
    if latest is not shown:
        shown = latest
        if shown is None:
            view.configure(image=ctk.CTkImage(Image.new("RGB", (16, 9)), size=(528, 297)), text="Preview")
        else:
            view.configure(image=ctk.CTkImage(shown, size=(528, 297)), text="")
    app.after(66, refresh)

refresh()
app.mainloop()
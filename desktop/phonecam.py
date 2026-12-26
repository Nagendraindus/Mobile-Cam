import io, threading, urllib.request
import tkinter as tk
import numpy as np
import pyvirtualcam
from PIL import Image, ImageOps

status, stop, worker = "Enter the address and PIN shown on your phone", threading.Event(), None

def run(ip, pin):
    global status
    try:
        status = "Connecting..."
        with urllib.request.urlopen(f"http://{ip}:8080/video?pin={pin}", timeout=10) as r:
            if not r.headers.get("Content-Type", "").startswith("multipart"):
                status = "Wrong PIN"
                return
            with pyvirtualcam.Camera(width=1280, height=720, fps=30) as cam:
                status = f"Live. In your call app pick: {cam.device}"
                while not stop.is_set():
                    line = r.readline()
                    if not line:
                        raise ConnectionError("phone disconnected")
                    if line.startswith(b"Content-Length:"):
                        size = int(line.split(b":")[1])
                        r.readline()
                        img = Image.open(io.BytesIO(r.read(size))).convert("RGB")
                        cam.send(np.array(ImageOps.pad(img, (1280, 720))))
        status = "Stopped"
    except Exception as e:
        status = f"Error: {e}"

def start():
    global worker
    if worker and worker.is_alive():
        return
    stop.clear()
    worker = threading.Thread(target=run, args=(ip.get().strip(), pin.get().strip()), daemon=True)
    worker.start()

root = tk.Tk()
root.title("PhoneCam Desktop")
root.geometry("380x260")
tk.Label(root, text="Phone IP (e.g. 192.168.1.5)").pack(pady=(16, 0))
ip = tk.Entry(root, justify="center"); ip.pack()
tk.Label(root, text="PIN").pack(pady=(8, 0))
pin = tk.Entry(root, justify="center"); pin.pack()
tk.Button(root, text="Start webcam", command=start).pack(pady=(12, 4))
tk.Button(root, text="Stop", command=stop.set).pack()
label = tk.Label(root, wraplength=350); label.pack(pady=8)

def refresh():
    label.config(text=status)
    root.after(300, refresh)

refresh()
root.mainloop()

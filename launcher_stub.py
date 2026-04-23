"""
SWF Launcher Stub ULTRA PRO
===========================
Aşırı gelişmiş başlatıcı: MP4/GIF Splash, Pürüzsüz Geçişler, 
Dinamik Pencere Başlığı Değiştirme ve Takip Eden Filigran.
"""

import os
import sys
import struct
import tempfile
import subprocess
import shutil
import zlib
import json
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import time
import threading
import ctypes
from ctypes import wintypes

MAGIC = b"SWFPRO01"

# --- Windows API Helpers (ctypes) ---
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

def get_hwnds_for_pid(pid):
    hwnds = []
    def callback(hwnd, lParam):
        if user32.IsWindowVisible(hwnd) and user32.IsWindowEnabled(hwnd):
            _, found_pid = wintypes.DWORD(), wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(found_pid))
            if found_pid.value == pid:
                hwnds.append(hwnd)
        return True
    cb = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)(callback)
    user32.EnumWindows(cb, 0)
    return hwnds

def set_window_title(hwnd, title):
    user32.SetWindowTextW(hwnd, title)

def get_window_rect(hwnd):
    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    return (rect.left, rect.top, rect.right, rect.bottom)

# --- Data Loading ---
def load_embedded_data(exe_path):
    with open(exe_path, "rb") as f:
        data = f.read()
    if data[-8:] != MAGIC: return None
    meta_start = len(data) - 24
    cfg_sz, play_sz, swf_sz, splash_sz = struct.unpack("<IIII", data[meta_start:meta_start+16])
    ptr = meta_start - splash_sz
    splash_data = data[ptr:ptr+splash_sz]
    ptr -= swf_sz
    swf_data = data[ptr:ptr+swf_sz]
    ptr -= play_sz
    player_comp = data[ptr:ptr+play_sz]
    ptr -= cfg_sz
    config_raw = data[ptr:ptr+cfg_sz]
    return {
        "config": json.loads(config_raw.decode('utf-8')),
        "player": zlib.decompress(player_comp),
        "swf": swf_data,
        "splash": splash_data
    }

# --- Splash Screen ---
class SplashWindow:
    def __init__(self, config, splash_data):
        self.root = tk.Tk()
        self.config = config
        self.splash_data = splash_data
        
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.0) # Start transparent for fade-in
        
        self.mode = config.get("splash_mode", "color")
        self.duration = float(config.get("splash_duration", 3))
        
        self.cv2_cap = None
        
        if self.mode == "video" and splash_data:
            self._setup_video()
        elif self.mode == "image" and splash_data:
            self._setup_image()
        else:
            self._setup_text()
            
        # Center Window
        self.root.update_idletasks()
        w, h = self.root.winfo_width(), self.root.winfo_height()
        x = (self.root.winfo_screenwidth() - w) // 2
        y = (self.root.winfo_screenheight() - h) // 2
        self.root.geometry(f"+{x}+{y}")
        
    def _setup_video(self):
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as tmp:
            tmp.write(self.splash_data)
            self.vid_path = tmp.name
            
        try:
            import cv2
            self.cv2_cap = cv2.VideoCapture(self.vid_path)
            w = int(self.cv2_cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            h = int(self.cv2_cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            # Scale down if too large
            if w > 800:
                scale = 800 / w
                w, h = int(w * scale), int(h * scale)
                
            self.canvas = tk.Canvas(self.root, width=w, height=h, highlightthickness=0, bg="black")
            self.canvas.pack()
            self._play_video_frame(w, h)
        except ImportError:
            self._setup_text("Video Splash Requires OpenCV (cv2)!\nFalling back to text.")
            
    def _play_video_frame(self, w, h):
        if not self.cv2_cap: return
        ret, frame = self.cv2_cap.read()
        if ret:
            import cv2
            frame = cv2.resize(frame, (w, h))
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(frame)
            self.photo = ImageTk.PhotoImage(image=img)
            self.canvas.create_image(0, 0, image=self.photo, anchor="nw")
            # Calculate delay based on FPS
            fps = self.cv2_cap.get(cv2.CAP_PROP_FPS)
            delay = int(1000 / fps) if fps > 0 else 30
            self.root.after(delay, self._play_video_frame, w, h)
        else:
            # Video ended, close early or loop? We'll let duration handle it.
            pass

    def _setup_image(self):
        with tempfile.NamedTemporaryFile(delete=False, suffix=".img") as tmp:
            tmp.write(self.splash_data)
            tmp_path = tmp.name
        img = Image.open(tmp_path)
        if img.width > 800 or img.height > 800:
            img.thumbnail((800, 800))
        self.photo = ImageTk.PhotoImage(img)
        tk.Label(self.root, image=self.photo, bg="black", bd=0).pack()
        os.remove(tmp_path)

    def _setup_text(self, fallback_txt=None):
        bg = self.config.get("splash_bg", "#1a1a2e")
        fg = self.config.get("splash_fg", "#e94560")
        text = fallback_txt or self.config.get("splash_text", "Yükleniyor...")
        self.root.configure(bg=bg)
        tk.Label(self.root, text=text, font=("Segoe UI", 24, "bold"), fg=fg, bg=bg, padx=60, pady=40).pack()

    def run(self):
        # Fade In
        for i in range(1, 11):
            self.root.attributes("-alpha", i / 10.0)
            self.root.update()
            time.sleep(0.02)
            
        # Wait Duration
        self.root.after(int(self.duration * 1000), self._fade_out)
        self.root.mainloop()
        
    def _fade_out(self):
        for i in range(9, -1, -1):
            self.root.attributes("-alpha", i / 10.0)
            self.root.update()
            time.sleep(0.02)
        if self.cv2_cap:
            self.cv2_cap.release()
            try: os.remove(self.vid_path)
            except: pass
        self.root.destroy()

# --- Watermark Tracker ---
def watermark_thread(pid, config):
    # Wait for window to appear
    hwnds = []
    for _ in range(50): # wait up to 5 seconds
        hwnds = get_hwnds_for_pid(pid)
        if hwnds: break
        time.sleep(0.1)
        
    if not hwnds: return
    main_hwnd = hwnds[0]
    
    # Change Title
    custom_title = config.get("app_title", "")
    if custom_title:
        set_window_title(main_hwnd, custom_title)
        
    # Setup Watermark Overlay
    if not config.get("show_watermark", False): return
    
    wm = tk.Tk()
    wm.overrideredirect(True)
    wm.attributes("-topmost", True)
    
    # Transparent background (Windows specific)
    wm.config(bg="magenta")
    wm.attributes("-transparentcolor", "magenta")
    
    pos = config.get("wm_pos", "bottom-right")
    text = config.get("wm_text", "Pro SWF")
    color = config.get("wm_color", "#ffffff")
    
    # Text with slight shadow for visibility
    font = ("Arial", 12, "bold")
    lbl_shadow = tk.Label(wm, text=text, fg="black", bg="magenta", font=font)
    lbl_shadow.place(x=2, y=2)
    lbl = tk.Label(wm, text=text, fg=color, bg="magenta", font=font)
    lbl.place(x=0, y=0)
    
    # Size the window to fit text
    wm.update_idletasks()
    req_w, req_h = lbl.winfo_reqwidth() + 5, lbl.winfo_reqheight() + 5
    wm.geometry(f"{req_w}x{req_h}")
    
    # Tracking Loop
    def update_pos():
        try:
            if not user32.IsWindow(main_hwnd):
                wm.destroy()
                return
            
            # Check if minimized
            if user32.IsIconic(main_hwnd):
                wm.attributes("-alpha", 0.0)
            else:
                wm.attributes("-alpha", 1.0)
                l, t, r, b = get_window_rect(main_hwnd)
                w, h = r - l, b - t
                
                margin_x, margin_y = 15, 15
                if "bottom" in pos: wm_y = b - req_h - margin_y
                else: wm_y = t + 35 + margin_y # Account for title bar roughly
                
                if "right" in pos: wm_x = r - req_w - margin_x
                else: wm_x = l + margin_x
                
                wm.geometry(f"+{wm_x}+{wm_y}")
                # Ensure topmost over the player
                user32.SetWindowPos(wm.winfo_id(), -1, 0, 0, 0, 0, 3) 
                
        except Exception:
            pass
        wm.after(16, update_pos) # ~60fps tracking
        
    update_pos()
    wm.mainloop()

# --- Main ---
def main():
    exe_path = sys.executable if getattr(sys, 'frozen', False) else os.path.abspath(__file__)
    data = load_embedded_data(exe_path)
    
    if not data:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("Hata", "Bu dosya derlenmiş bir SWF içermiyor.")
        return

    config = data["config"]
    
    # 1. Splash Screen
    if config.get("show_splash", True):
        SplashWindow(config, data["splash"]).run()

    # 2. Extract
    temp_dir = tempfile.mkdtemp(prefix="swf_pro_")
    player_path = os.path.join(temp_dir, "player.exe")
    swf_path = os.path.join(temp_dir, "content.swf")
    
    try:
        with open(player_path, "wb") as f: f.write(data["player"])
        with open(swf_path, "wb") as f: f.write(data["swf"])
        
        # 3. Execute
        process = subprocess.Popen([player_path, swf_path])
        
        # 4. Watermark & Title Tracking Thread
        threading.Thread(target=watermark_thread, args=(process.pid, config), daemon=True).start()
        
        process.wait()
        
    except Exception as e:
        messagebox.showerror("Çalışma Hatası", str(e))
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

if __name__ == "__main__":
    main()

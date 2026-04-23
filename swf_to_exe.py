"""
SWF to EXE Professional - Bilingual & Advanced Features
======================================================
"""

import os
import sys
import struct
import json
import zlib
import tkinter as tk
from tkinter import filedialog, messagebox, ttk, colorchooser
import threading
import time
import subprocess
import tempfile

# ─── Sabitler ────────────────────────────────────────────────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECTOR_NAME = "flashplayer_32_sa.exe"
STUB_NAME = "swf_stub.exe"
PLAYER_PATH = os.path.join(SCRIPT_DIR, PROJECTOR_NAME)
STUB_PATH = os.path.join(SCRIPT_DIR, STUB_NAME)
MAGIC = b"SWFPRO01"

COLORS = {
    "bg_dark": "#0f0f1a", "bg_card": "#1a1a2e", "bg_input": "#16213e",
    "accent": "#e94560", "accent_hover": "#ff6b81", "accent_dark": "#c23152",
    "text": "#eaeaea", "text_dim": "#8892a4", "text_muted": "#5a6275",
    "success": "#00d2a0", "warning": "#ffc107", "border": "#2a2a4a",
    "border_focus": "#e94560", "progress_bg": "#1e1e3a",
}

LANGUAGES = {
    "TR": {
        "title": "SWF -> EXE Profesyonel",
        "subtitle": "Aşırı Gelişmiş Splash, MP4 Video, Logo ve Filigran Yöneticisi",
        "ready": "Hazır", "missing": "Eksik", "browse": "Gözat", "convert": "DÖNÜŞTÜR",
        "swf_file": "SWF Dosyası", "output_file": "Çıkış Dosyası (EXE)", "icon_file": "Özel Simge (.ico) - YAVAŞ!",
        "splash_tab": "Splash Ekranı", "wm_tab": "Filigran & Başlık", "general_tab": "Genel Ayarlar",
        "show_splash": "Splash Ekranı Göster", "splash_mode": "Mod:", "splash_img": "Splash Resmi / Video",
        "duration": "Süre (sn):", "splash_text": "Metin:", "bg_color": "Arkaplan:", "fg_color": "Yazı Rengi:",
        "show_wm": "Filigran Göster (Overlay)", "wm_text": "Filigran Metni:", "wm_pos": "Konum:", "wm_color": "Renk:",
        "app_title": "Oyun/Uygulama Başlığı (Title):",
        "success_msg": "Mükemmel! EXE başarıyla oluşturuldu!\nKlasörü açmak ister misiniz?", 
        "error_no_swf": "Lütfen önce bir SWF seçin!",
        "converting": "İşleniyor...", "status_icon": "Simge için Stub yeniden derleniyor (Lütfen Bekleyin)...",
        "status_final": "Veriler birleştiriliyor...", "done": "Tamamlandı!"
    },
    "EN": {
        "title": "SWF -> EXE Professional",
        "subtitle": "Ultra Advanced Splash, MP4 Video, Logo and Watermark Manager",
        "ready": "Ready", "missing": "Missing", "browse": "Browse", "convert": "CONVERT",
        "swf_file": "SWF File", "output_file": "Output File (EXE)", "icon_file": "Custom Icon (.ico) - SLOW!",
        "splash_tab": "Splash Screen", "wm_tab": "Watermark & Title", "general_tab": "General Settings",
        "show_splash": "Show Splash Screen", "splash_mode": "Mode:", "splash_img": "Splash Image / Video",
        "duration": "Duration (sec):", "splash_text": "Text:", "bg_color": "Background:", "fg_color": "Text Color:",
        "show_wm": "Show Watermark (Overlay)", "wm_text": "Watermark Text:", "wm_pos": "Position:", "wm_color": "Color:",
        "app_title": "Game/App Title Bar Name:",
        "success_msg": "Perfect! EXE successfully created!\nDo you want to open the folder?", 
        "error_no_swf": "Please select a SWF file first!",
        "converting": "Processing...", "status_icon": "Re-compiling Stub for Icon (Please Wait)...",
        "status_final": "Merging data...", "done": "Done!"
    }
}

def convert_swf_to_exe(swf_path, exe_path, config, icon_path=None, splash_img_path=None, progress_callback=None, lang="TR"):
    t = LANGUAGES[lang]
    try:
        if progress_callback: progress_callback(10, t["converting"])
        
        # 0. Icon Check & Dynamic Stub Compilation
        current_stub = STUB_PATH
        if icon_path and os.path.exists(icon_path):
            if progress_callback: progress_callback(20, t["status_icon"])
            # Recompile launcher_stub.py with PyInstaller to inject the icon perfectly
            custom_stub = os.path.join(tempfile.gettempdir(), "custom_swf_stub.exe")
            cmd = [
                "pyinstaller", "--onefile", "--noconsole", 
                f"--name={os.path.basename(custom_stub).replace('.exe', '')}",
                f"--distpath={os.path.dirname(custom_stub)}",
                "--clean", "--noconfirm",
                f"--icon={icon_path}",
                os.path.join(SCRIPT_DIR, "launcher_stub.py")
            ]
            # Run without showing window
            creationflags = 0
            if os.name == 'nt':
                creationflags = subprocess.CREATE_NO_WINDOW
            subprocess.run(cmd, creationflags=creationflags, check=True)
            current_stub = custom_stub
            
        if not os.path.exists(current_stub):
            return False, f"Stub not found: {current_stub}"

        # 1. Base Data
        with open(current_stub, "rb") as f: stub_data = bytearray(f.read())
        with open(PLAYER_PATH, "rb") as f: player_data = zlib.compress(f.read())
        with open(swf_path, "rb") as f: swf_data = f.read()
        
        splash_data = b""
        if splash_img_path and os.path.exists(splash_img_path):
            with open(splash_img_path, "rb") as f: splash_data = f.read()
            
        # 2. Config
        cfg_bytes = json.dumps(config).encode('utf-8')
            
        if progress_callback: progress_callback(70, t["status_final"])
        
        # 3. Assembly
        with open(exe_path, "wb") as f:
            f.write(stub_data)
            f.write(cfg_bytes)
            f.write(player_data)
            f.write(swf_data)
            f.write(splash_data)
            f.write(struct.pack("<IIII", len(cfg_bytes), len(player_data), len(swf_data), len(splash_data)))
            f.write(MAGIC)
            
        if progress_callback: progress_callback(100, t["done"])
        
        # Clean up custom stub if we made one
        if current_stub != STUB_PATH:
            try: os.remove(current_stub)
            except: pass
            
        return True, t["success_msg"]
    except Exception as e:
        return False, str(e)

# ─── GUI ───────────────────────────────────────────────────────────────────
class SwfProApp:
    def __init__(self):
        self.root = tk.Tk()
        self.lang = "TR"
        self.root.geometry("800x820")
        self.root.configure(bg=COLORS["bg_dark"])
        
        self.vars = {
            "swf": tk.StringVar(), "exe": tk.StringVar(), "icon": tk.StringVar(),
            "show_splash": tk.BooleanVar(value=True), "splash_mode": tk.StringVar(value="color"),
            "splash_img": tk.StringVar(), "splash_duration": tk.DoubleVar(value=3.0),
            "splash_text": tk.StringVar(value="Yükleniyor / Loading..."),
            "splash_bg": tk.StringVar(value="#1a1a2e"), "splash_fg": tk.StringVar(value="#e94560"),
            "show_wm": tk.BooleanVar(value=False), "wm_text": tk.StringVar(value="Oyun Portalı"),
            "wm_pos": tk.StringVar(value="bottom-right"), "wm_color": tk.StringVar(value="#ffffff"),
            "app_title": tk.StringVar(value="")
        }
        
        self.widgets = {} # For dynamic translations
        
        self._setup_styles()
        self._build_ui()
        self._update_lang()
        self.root.mainloop()

    def _setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background=COLORS["bg_dark"], borderwidth=0)
        style.configure("TNotebook.Tab", background=COLORS["bg_card"], foreground="white", padding=[15, 5], font=("Segoe UI", 10))
        style.map("TNotebook.Tab", background=[("selected", COLORS["accent"])])
        
    def _update_lang(self):
        t = LANGUAGES[self.lang]
        self.root.title(t["title"])
        self.lbl_title.config(text=t["title"])
        self.lbl_sub.config(text=t["subtitle"])
        self.btn_lang.config(text=f" {self.lang} ")
        self.btn_convert.config(text=t["convert"])
        
        self.notebook.tab(0, text=t["general_tab"])
        self.notebook.tab(1, text=t["splash_tab"])
        self.notebook.tab(2, text=t["wm_tab"])
        
        for name, lbl in self.widgets.items():
            if name in t: lbl.config(text=t[name])

    def _build_ui(self):
        # Header
        hdr = tk.Frame(self.root, bg=COLORS["bg_dark"], padx=20, pady=10)
        hdr.pack(fill="x")
        self.lbl_title = tk.Label(hdr, font=("Segoe UI", 24, "bold"), fg=COLORS["accent"], bg=COLORS["bg_dark"])
        self.lbl_title.pack(side="left")
        self.btn_lang = tk.Button(hdr, bg=COLORS["bg_card"], fg="white", font=("Segoe UI", 10, "bold"), relief="flat", command=self._toggle_lang)
        self.btn_lang.pack(side="right")
        self.lbl_sub = tk.Label(self.root, font=("Segoe UI", 10), fg=COLORS["text_dim"], bg=COLORS["bg_dark"])
        self.lbl_sub.pack(anchor="w", padx=25)

        # Tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=20, pady=10)
        
        # General Tab
        gen = tk.Frame(self.notebook, bg=COLORS["bg_dark"], padx=10, pady=10)
        self.notebook.add(gen, text=" Genel Ayarlar ")
        self._add_input(gen, "swf", "swf_file")
        self._add_input(gen, "exe", "output_file")
        self._add_input(gen, "icon", "icon_file")
        
        # Splash Tab
        spl = tk.Frame(self.notebook, bg=COLORS["bg_dark"], padx=10, pady=10)
        self.notebook.add(spl, text=" Splash Ekranı ")
        
        chk = tk.Checkbutton(spl, variable=self.vars["show_splash"], bg=COLORS["bg_dark"], fg="white", selectcolor="black")
        chk.pack(anchor="w")
        self.widgets["show_splash"] = chk
        
        mode_frame = tk.Frame(spl, bg=COLORS["bg_dark"])
        mode_frame.pack(fill="x", pady=10)
        lbl = tk.Label(mode_frame, bg=COLORS["bg_dark"], fg="white", font=("Segoe UI", 10, "bold"))
        lbl.pack(side="left", padx=(0, 10))
        self.widgets["splash_mode"] = lbl
        
        tk.Radiobutton(mode_frame, text="Renk/Metin", variable=self.vars["splash_mode"], value="color", bg=COLORS["bg_dark"], fg="white", selectcolor="black").pack(side="left")
        tk.Radiobutton(mode_frame, text="Resim", variable=self.vars["splash_mode"], value="image", bg=COLORS["bg_dark"], fg="white", selectcolor="black").pack(side="left")
        tk.Radiobutton(mode_frame, text="Video (MP4)", variable=self.vars["splash_mode"], value="video", bg=COLORS["bg_dark"], fg="white", selectcolor="black").pack(side="left")
        
        self._add_input(spl, "splash_img", "splash_img")
        self._add_input(spl, "splash_text", "splash_text")
        self._add_input(spl, "splash_duration", "duration")
        self._add_color(spl, "splash_bg", "bg_color")
        self._add_color(spl, "splash_fg", "fg_color")
        
        # Watermark Tab
        wm = tk.Frame(self.notebook, bg=COLORS["bg_dark"], padx=10, pady=10)
        self.notebook.add(wm, text=" Filigran & Başlık ")
        
        self._add_input(wm, "app_title", "app_title")
        
        tk.Frame(wm, bg=COLORS["accent"], height=1).pack(fill="x", pady=15)
        
        chk2 = tk.Checkbutton(wm, variable=self.vars["show_wm"], bg=COLORS["bg_dark"], fg="white", selectcolor="black")
        chk2.pack(anchor="w", pady=(0, 10))
        self.widgets["show_wm"] = chk2
        
        self._add_input(wm, "wm_text", "wm_text")
        
        pos_frame = tk.Frame(wm, bg=COLORS["bg_dark"])
        pos_frame.pack(fill="x", pady=10)
        lbl_pos = tk.Label(pos_frame, bg=COLORS["bg_dark"], fg="white")
        lbl_pos.pack(side="left", padx=(0, 10))
        self.widgets["wm_pos"] = lbl_pos
        
        vals = ["top-left", "top-right", "bottom-left", "bottom-right"]
        cb = ttk.Combobox(pos_frame, textvariable=self.vars["wm_pos"], values=vals, state="readonly", width=15)
        cb.pack(side="left")
        
        self._add_color(wm, "wm_color", "wm_color")

        # Convert Button & Progress
        self.btn_convert = tk.Button(self.root, font=("Segoe UI", 16, "bold"), bg=COLORS["accent"], fg="white", relief="flat", cursor="hand2", command=self._start)
        self.btn_convert.pack(fill="x", padx=20, pady=10, ipady=12)
        
        self.prog = ttk.Progressbar(self.root, mode="determinate")
        self.prog.pack(fill="x", padx=20, pady=5)
        
        self.status = tk.Label(self.root, text="Ready", fg=COLORS["text_dim"], bg=COLORS["bg_dark"], font=("Consolas", 10))
        self.status.pack(pady=(10, 5))
        
        # Footer / Developer Info
        footer_frame = tk.Frame(self.root, bg=COLORS["bg_dark"])
        footer_frame.pack(side="bottom", fill="x", pady=10)
        
        dev_lbl = tk.Label(footer_frame, text="Developed with ❤️ by ", font=("Segoe UI", 9), fg=COLORS["text_dim"], bg=COLORS["bg_dark"])
        dev_lbl.pack(side="left", padx=(20, 0))
        
        link_lbl = tk.Label(footer_frame, text="AniLLL3734 (GitHub)", font=("Segoe UI", 9, "bold", "underline"), fg=COLORS["accent"], bg=COLORS["bg_dark"], cursor="hand2")
        link_lbl.pack(side="left")
        
        import webbrowser
        link_lbl.bind("<Button-1>", lambda e: webbrowser.open_new("https://github.com/AniLLL3734"))

    def _add_input(self, parent, var_name, lang_key):
        f = tk.Frame(parent, bg=COLORS["bg_card"], pady=5, padx=8, highlightbackground=COLORS["border"], highlightthickness=1)
        f.pack(fill="x", pady=4)
        lbl = tk.Label(f, bg=COLORS["bg_card"], fg="white", font=("Segoe UI", 10, "bold"))
        lbl.pack(anchor="w")
        self.widgets[lang_key] = lbl
        
        row = tk.Frame(f, bg=COLORS["bg_card"])
        row.pack(fill="x", pady=(4, 0))
        tk.Entry(row, textvariable=self.vars[var_name], bg=COLORS["bg_input"], fg="white", relief="flat", font=("Segoe UI", 10)).pack(side="left", fill="x", expand=True, ipady=4)
        
        if var_name in ["swf", "exe", "icon", "splash_img"]:
            btn = tk.Button(row, text="...", bg=COLORS["accent"], fg="white", relief="flat", command=lambda: self._browse(var_name))
            btn.pack(side="right", padx=4, ipady=2, ipadx=5)

    def _add_color(self, parent, var_name, lang_key):
        f = tk.Frame(parent, bg=COLORS["bg_dark"])
        f.pack(fill="x", pady=5)
        lbl = tk.Label(f, bg=COLORS["bg_dark"], fg="white", width=15, anchor="w")
        lbl.pack(side="left")
        self.widgets[lang_key] = lbl
        
        btn = tk.Button(f, width=10, bg=self.vars[var_name].get(), relief="flat")
        btn.pack(side="left")
        
        def choose():
            c = colorchooser.askcolor(initialcolor=self.vars[var_name].get())[1]
            if c:
                self.vars[var_name].set(c)
                btn.config(bg=c)
        btn.config(command=choose)

    def _browse(self, name):
        if name == "swf": p = filedialog.askopenfilename(filetypes=[("SWF", "*.swf")])
        elif name == "exe": p = filedialog.asksaveasfilename(defaultextension=".exe")
        elif name == "icon": p = filedialog.askopenfilename(filetypes=[("Icon", "*.ico")])
        elif name == "splash_img": p = filedialog.askopenfilename(filetypes=[("Media", "*.png *.jpg *.jpeg *.mp4 *.gif")])
        else: return
        if p: self.vars[name].set(p)
        if name == "swf" and not self.vars["exe"].get():
            self.vars["exe"].set(os.path.splitext(p)[0] + ".exe")

    def _toggle_lang(self):
        self.lang = "EN" if self.lang == "TR" else "TR"
        self._update_lang()

    def _start(self):
        config = {
            "show_splash": self.vars["show_splash"].get(),
            "splash_mode": self.vars["splash_mode"].get(),
            "splash_text": self.vars["splash_text"].get(),
            "splash_duration": self.vars["splash_duration"].get(),
            "splash_bg": self.vars["splash_bg"].get(),
            "splash_fg": self.vars["splash_fg"].get(),
            "show_watermark": self.vars["show_wm"].get(),
            "wm_text": self.vars["wm_text"].get(),
            "wm_pos": self.vars["wm_pos"].get(),
            "wm_color": self.vars["wm_color"].get(),
            "app_title": self.vars["app_title"].get()
        }
        
        swf = self.vars["swf"].get()
        exe = self.vars["exe"].get()
        if not swf: return messagebox.showwarning("Hata", LANGUAGES[self.lang]["error_no_swf"])
        
        self.btn_convert.config(state="disabled")
        
        def task():
            def cb(v, m): 
                self.root.after(0, lambda: self.prog.configure(value=v))
                self.root.after(0, lambda: self.status.config(text=m))

            import tempfile # ensure loaded
            success, msg = convert_swf_to_exe(swf, exe, config, self.vars["icon"].get(), self.vars["splash_img"].get(), cb, self.lang)
            
            def finalize():
                self.btn_convert.config(state="normal")
                if success:
                    if messagebox.askyesno("Tamamlandı / Success", msg):
                        os.startfile(os.path.dirname(os.path.abspath(exe)))
                else:
                    messagebox.showerror("Hata / Error", msg)
            self.root.after(0, finalize)
            
        threading.Thread(target=task, daemon=True).start()

if __name__ == "__main__":
    SwfProApp()

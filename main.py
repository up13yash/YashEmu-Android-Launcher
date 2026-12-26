import threading
from pathlib import Path
from tkinter import filedialog
import customtkinter as ctk

from config import ensure_dirs, load_config, save_config
from core.adb_bridge import AdbBridge
from core.yash_runner import YashRunner

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# BlueStacks 5 Inspired Dark Palette
BG_WINDOW = "#0c0f16"
TOPBAR_BG = "#141923"
SIDEBAR_BG = "#141923"
STAGE_BG = "#080a0f"
CARD_BG = "#161b26"
BORDER = "#242c3d"
BTN_HOVER = "#232d42"
ACCENT = "#ff5c00"       # BlueStacks signature orange/coral accent
ACCENT_HOVER = "#e05000"
PRIMARY_BLUE = "#2563eb"
PRIMARY_BLUE_HOVER = "#1d4ed8"
DANGER = "#dc2626"
DANGER_HOVER = "#b91c1c"
TEXT_MAIN = "#f1f5f9"
TEXT_MUTED = "#94a3b8"


class DroidCoreApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        ensure_dirs()
        self.cfg = load_config()
        self.runner = YashRunner(self.cfg)
        self.adb = AdbBridge(self.cfg["adb_path"], self.cfg["adb_port"])

        self.title("YashEmu — Android Player")
        self.geometry("1040x620")
        self.minsize(920, 560)
        self.configure(fg_color=BG_WINDOW)

        # Optional subtle translucency (keep high for crisp BlueStacks colors)
        self.attributes("-alpha", 0.98)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._build_topbar()
        self._build_body()
        self._build_right_toolbar()

        self._refresh_status()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ---------------- TOP BAR (BlueStacks Tabs) ----------------
    def _build_topbar(self):
        topbar = ctk.CTkFrame(
            self,
            height=46,
            corner_radius=0,
            fg_color=TOPBAR_BG,
            border_width=1,
            border_color=BORDER,
        )
        topbar.grid(row=0, column=0, columnspan=2, sticky="ew")
        topbar.grid_propagate(False)

        # Brand badge
        brand = ctk.CTkLabel(
            topbar,
            text="  YashEmu  ",
            font=("", 14, "bold"),
            text_color="#ffffff",
            fg_color=ACCENT,
            corner_radius=6,
            height=28,
        )
        brand.pack(side="left", padx=(12, 10), pady=9)

        # Fake Instance Tab like BlueStacks
        tab_home = ctk.CTkButton(
            topbar,
            text="Bliss OS 16.9",
            width=120,
            height=30,
            corner_radius=6,
            fg_color="#1f2738",
            hover_color=BTN_HOVER,
            text_color=TEXT_MAIN,
            font=("", 12, "bold"),
        )
        tab_home.pack(side="left", padx=4)

        # Status badge on right
        self.status_badge = ctk.CTkLabel(
            topbar,
            text="● Stopped",
            font=("", 12, "bold"),
            text_color="#ef4444",
            padx=12,
        )
        self.status_badge.pack(side="right", padx=(8, 12))

        # Top Action Buttons
        self.btn_stop = ctk.CTkButton(
            topbar,
            text="Stop",
            width=70,
            height=28,
            corner_radius=6,
            fg_color=DANGER,
            hover_color=DANGER_HOVER,
            font=("", 12, "bold"),
            command=self._stop_emu,
        )
        self.btn_stop.pack(side="right", padx=4)

        self.btn_start = ctk.CTkButton(
            topbar,
            text="▶  Start",
            width=86,
            height=28,
            corner_radius=6,
            fg_color=PRIMARY_BLUE,
            hover_color=PRIMARY_BLUE_HOVER,
            font=("", 12, "bold"),
            command=lambda: self._start_emu(False),
        )
        self.btn_start.pack(side="right", padx=4)

    # ---------------- CENTER STAGE ----------------
    def _build_body(self):
        body = ctk.CTkFrame(self, fg_color=STAGE_BG, corner_radius=0)
        body.grid(row=1, column=0, sticky="nsew", padx=(8, 4), pady=8)
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)

        # Hero Banner / Launch Strip
        hero = ctk.CTkFrame(
            body,
            corner_radius=12,
            fg_color=CARD_BG,
            border_width=1,
            border_color=BORDER,
        )
        hero.grid(row=0, column=0, sticky="ew", padx=10, pady=(10, 8))
        hero.grid_columnconfigure(1, weight=1)

        left_info = ctk.CTkFrame(hero, fg_color="transparent")
        left_info.grid(row=0, column=0, sticky="w", padx=18, pady=14)

        ctk.CTkLabel(
            left_info,
            text="Android x86_64 Engine",
            font=("", 18, "bold"),
            text_color=TEXT_MAIN,
        ).pack(anchor="w")
        ctk.CTkLabel(
            left_info,
            text="QEMU + WHPX Hardware Acceleration  •  ADB Ready",
            font=("", 12),
            text_color=TEXT_MUTED,
        ).pack(anchor="w", pady=(2, 0))

        action_row = ctk.CTkFrame(hero, fg_color="transparent")
        action_row.grid(row=0, column=2, sticky="e", padx=18, pady=14)

        ctk.CTkButton(
            action_row,
            text="Boot from ISO",
            width=120,
            height=34,
            corner_radius=8,
            fg_color="#1f2738",
            hover_color=BTN_HOVER,
            border_width=1,
            border_color=BORDER,
            command=lambda: self._start_emu(True),
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            action_row,
            text="Create 32GB Disk",
            width=130,
            height=34,
            corner_radius=8,
            fg_color="transparent",
            hover_color=BTN_HOVER,
            border_width=1,
            border_color=BORDER,
            command=self._create_disk,
        ).pack(side="left")

        # Middle Split: Hardware Settings (left) + Live Console (right)
        mid = ctk.CTkFrame(body, fg_color="transparent")
        mid.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 10))
        mid.grid_columnconfigure(0, weight=0)
        mid.grid_columnconfigure(1, weight=1)
        mid.grid_rowconfigure(0, weight=1)

        # Hardware Card
        cfg_box = ctk.CTkFrame(
            mid,
            width=330,
            corner_radius=12,
            fg_color=CARD_BG,
            border_width=1,
            border_color=BORDER,
        )
        cfg_box.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        cfg_box.grid_propagate(False)
        cfg_box.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            cfg_box,
            text="Engine Settings",
            font=("", 14, "bold"),
            text_color=TEXT_MAIN,
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=16, pady=(16, 12))

        ctk.CTkLabel(cfg_box, text="RAM (MB)", text_color=TEXT_MUTED).grid(
            row=1, column=0, sticky="w", padx=16, pady=8
        )
        self.ram_var = ctk.StringVar(value=str(self.cfg["ram_mb"]))
        ctk.CTkOptionMenu(
            cfg_box,
            values=["2048", "4096", "6144", "8192"],
            variable=self.ram_var,
            fg_color="#1f2738",
            button_color=BORDER,
            button_hover_color=BTN_HOVER,
            command=lambda _: self._save_settings(),
        ).grid(row=1, column=1, sticky="ew", padx=(8, 16))

        ctk.CTkLabel(cfg_box, text="CPU Cores", text_color=TEXT_MUTED).grid(
            row=2, column=0, sticky="w", padx=16, pady=8
        )
        self.cpu_var = ctk.StringVar(value=str(self.cfg["cpu_cores"]))
        ctk.CTkOptionMenu(
            cfg_box,
            values=["2", "4", "6", "8"],
            variable=self.cpu_var,
            fg_color="#1f2738",
            button_color=BORDER,
            button_hover_color=BTN_HOVER,
            command=lambda _: self._save_settings(),
        ).grid(row=2, column=1, sticky="ew", padx=(8, 16))

        ctk.CTkLabel(cfg_box, text="ISO Image", text_color=TEXT_MUTED).grid(
            row=3, column=0, columnspan=2, sticky="w", padx=16, pady=(14, 4)
        )
        self.iso_entry = ctk.CTkEntry(
            cfg_box,
            placeholder_text="Select Android ISO",
            fg_color="#0c0f16",
            border_color=BORDER,
        )
        self.iso_entry.grid(row=4, column=0, columnspan=2, sticky="ew", padx=16, pady=(0, 8))
        if self.cfg.get("iso_image"):
            self.iso_entry.insert(0, self.cfg["iso_image"])

        ctk.CTkButton(
            cfg_box,
            text="Browse ISO",
            height=32,
            fg_color="#1f2738",
            hover_color=BTN_HOVER,
            border_width=1,
            border_color=BORDER,
            command=self._browse_iso,
        ).grid(row=5, column=0, columnspan=2, sticky="ew", padx=16, pady=(0, 12))

        ctk.CTkFrame(cfg_box, height=1, fg_color=BORDER).grid(
            row=6, column=0, columnspan=2, sticky="ew", padx=16, pady=10
        )

        ctk.CTkButton(
            cfg_box,
            text="Connect ADB",
            height=36,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            font=("", 13, "bold"),
            command=self._connect_adb,
        ).grid(row=7, column=0, columnspan=2, sticky="ew", padx=16, pady=(4, 8))

        ctk.CTkButton(
            cfg_box,
            text="Install APK",
            height=34,
            fg_color="transparent",
            hover_color=BTN_HOVER,
            border_width=1,
            border_color=BORDER,
            command=self._install_apk,
        ).grid(row=8, column=0, columnspan=2, sticky="ew", padx=16, pady=(0, 16))

        # Live Activity Console Card
        log_box = ctk.CTkFrame(
            mid,
            corner_radius=12,
            fg_color=CARD_BG,
            border_width=1,
            border_color=BORDER,
        )
        log_box.grid(row=0, column=1, sticky="nsew")
        log_box.grid_columnconfigure(0, weight=1)
        log_box.grid_rowconfigure(1, weight=1)

        log_header = ctk.CTkFrame(log_box, fg_color="transparent")
        log_header.grid(row=0, column=0, sticky="ew", padx=16, pady=(12, 6))

        ctk.CTkLabel(
            log_header,
            text="Console & Activity Log",
            font=("", 14, "bold"),
            text_color=TEXT_MAIN,
        ).pack(side="left")

        ctk.CTkButton(
            log_header,
            text="Clear",
            width=60,
            height=24,
            corner_radius=6,
            fg_color="#1f2738",
            hover_color=BTN_HOVER,
            font=("", 11),
            command=self._clear_log,
        ).pack(side="right")

        self.log_view = ctk.CTkTextbox(
            log_box,
            corner_radius=8,
            fg_color="#0a0d13",
            border_width=1,
            border_color=BORDER,
            text_color="#cbd5e1",
            font=("Consolas", 12),
        )
        self.log_view.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 14))
        self.log_view.configure(state="disabled")
        self._log("YashEmu ready. Click 'Start' to launch Android.")

    # ---------------- SLIM RIGHT TOOLBAR (BlueStacks Signature) ----------------
    def _build_right_toolbar(self):
        bar = ctk.CTkFrame(
            self,
            width=54,
            corner_radius=0,
            fg_color=SIDEBAR_BG,
            border_width=1,
            border_color=BORDER,
        )
        bar.grid(row=1, column=1, sticky="ns", pady=(8, 8), padx=(0, 6))
        bar.grid_propagate(False)

        tools = [
            ("⌂", "Home", lambda: self._adb_btn(self.adb.home, "Home")),
            ("◁", "Back", lambda: self._adb_btn(self.adb.back, "Back")),
            ("▢", "Recents", lambda: self._adb_btn(self.adb.recents, "Recents")),
            ("+", "Vol +", lambda: self._adb_btn(self.adb.volume_up, "Vol +")),
            ("−", "Vol -", lambda: self._adb_btn(self.adb.volume_down, "Vol -")),
            ("APK", "Install APK", self._install_apk),
            ("ADB", "Connect ADB", self._connect_adb),
        ]

        for icon, _tip, cmd in tools:
            btn = ctk.CTkButton(
                bar,
                text=icon,
                width=40,
                height=38,
                corner_radius=8,
                fg_color="transparent",
                hover_color=BTN_HOVER,
                text_color=TEXT_MAIN,
                font=("", 12 if len(icon) > 1 else 16, "bold"),
                command=cmd,
            )
            btn.pack(pady=5, padx=6)

    # ---------------- LOGIC ----------------
    def _log(self, msg: str):
        self.log_view.configure(state="normal")
        self.log_view.insert("end", f"> {msg}\n")
        self.log_view.see("end")
        self.log_view.configure(state="disabled")

    def _clear_log(self):
        self.log_view.configure(state="normal")
        self.log_view.delete("1.0", "end")
        self.log_view.configure(state="disabled")

    def _save_settings(self):
        self.cfg["ram_mb"] = int(self.ram_var.get())
        self.cfg["cpu_cores"] = int(self.cpu_var.get())
        self.cfg["iso_image"] = self.iso_entry.get().strip()
        save_config(self.cfg)
        self._log(f"Saved: {self.cfg['ram_mb']}MB RAM, {self.cfg['cpu_cores']} cores.")

    def _browse_iso(self):
        path = filedialog.askopenfilename(title="Select Android ISO", filetypes=[("ISO", "*.iso"), ("All", "*.*")])
        if path:
            self.iso_entry.delete(0, "end")
            self.iso_entry.insert(0, path)
            self._save_settings()

    def _create_disk(self):
        self._log("Creating 32GB disk...")
        threading.Thread(
            target=lambda: self.after(0, lambda: self._log(self.runner.create_disk(32)[1])),
            daemon=True,
        ).start()

    def _start_emu(self, boot_from_iso: bool):
        self._save_settings()
        _, msg = self.runner.start(boot_from_iso=boot_from_iso)
        self._log(msg)
        self._refresh_status()

    def _stop_emu(self):
        _, msg = self.runner.stop()
        self._log(msg)
        self._refresh_status()

    def _connect_adb(self):
        self._log("Connecting ADB...")
        threading.Thread(
            target=lambda: self.after(0, lambda: self._log(self.adb.connect()[1])),
            daemon=True,
        ).start()

    def _install_apk(self):
        apk = filedialog.askopenfilename(title="Select APK", filetypes=[("APK", "*.apk")])
        if not apk:
            return
        self._log(f"Installing {Path(apk).name}...")
        threading.Thread(
            target=lambda: self.after(0, lambda: self._log(f"APK: {self.adb.install_apk(apk)[1]}")),
            daemon=True,
        ).start()

    def _adb_btn(self, fn, name: str):
        def task():
            ok, msg = fn()
            if not ok:
                self.after(0, lambda: self._log(f"{name} failed: {msg}"))
        threading.Thread(target=task, daemon=True).start()

    def _refresh_status(self):
        if self.runner.is_running():
            self.status_badge.configure(text="● Running", text_color="#22c55e")
        else:
            self.status_badge.configure(text="● Stopped", text_color="#ef4444")
        self.after(1500, self._refresh_status)

    def _on_close(self):
        if self.runner.is_running():
            self.runner.stop()
        self.destroy()


if __name__ == "__main__":
    app = DroidCoreApp()
    app.mainloop()
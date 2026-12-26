import ctypes
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path


class YashRunner:
    def __init__(self, config: dict):
        self.config = config
        self.process: subprocess.Popen | None = None

    def is_running(self) -> bool:
        return self.process is not None and self.process.poll() is None

    def _rebrand_window_bg(self):
        if os.name != "nt":
            return

        user32 = ctypes.windll.user32
        GWL_STYLE = -16
        WS_CAPTION = 0x00C00000
        WS_THICKFRAME = 0x00040000
        SWP_NOMOVE = 0x0002
        SWP_NOSIZE = 0x0001
        SWP_NOZORDER = 0x0004
        SWP_FRAMECHANGED = 0x0020

        # Icon constants
        WM_SETICON = 0x0080
        ICON_SMALL = 0
        ICON_BIG = 1
        IMAGE_ICON = 1
        LR_LOADFROMFILE = 0x0010

        # Apni .ico file ka exact path (same folder mein hai toh Path(__file__).parent)
        icon_path = str(Path(__file__).parent / "yashemu.ico")
        hicon = 0
        if os.path.exists(icon_path):
            hicon = user32.LoadImageW(None, icon_path, IMAGE_ICON, 0, 0, LR_LOADFROMFILE)

        hwnd = 0
        style_applied = False
        icon_applied = False

        while self.is_running():
            if not hwnd or not user32.IsWindow(hwnd):
                found = user32.FindWindowW(None, "QEMU (YashEmu Tablet-0)")
                if not found:
                    found = user32.FindWindowW(
                        None,
                        "QEMU (YashEmu Tablet-0) - Press Ctrl-Alt-G to exit grab",
                    )
                if found:
                    hwnd = found
                    style_applied = False
                    icon_applied = False
                else:
                    time.sleep(0.01)  # Window banne tak super-fast check (10ms)
                    continue
            # ... baaki title, style aur icon wala code yahan ...
            time.sleep(0.3)  # Window milne ke baad safe aur light check (300ms)

            if hwnd and user32.IsWindow(hwnd):
                # 1. Title check
                buf = ctypes.create_unicode_buffer(256)
                user32.GetWindowTextW(hwnd, buf, 256)
                if "QEMU" in buf.value:
                    user32.SetWindowTextW(hwnd, "YashEmu Tablet")

                # 2. Borderless style (sirf ek baar)
                style = user32.GetWindowLongW(hwnd, GWL_STYLE)
                new_style = style & ~WS_CAPTION & ~WS_THICKFRAME
                if style != new_style and not style_applied:
                    user32.SetWindowLongW(hwnd, GWL_STYLE, new_style)
                    user32.SetWindowPos(
                        hwnd, 0, 0, 0, 0, 0,
                        SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_FRAMECHANGED,
                    )
                    style_applied = True

                # 3. Taskbar aur Preview popup ka QEMU icon hatakar apna lagao
                if hicon and not icon_applied:
                    user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, hicon)
                    user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, hicon)
                    icon_applied = True

            time.sleep(0.3)

    def create_disk(self, size_gb: int = 32) -> tuple[bool, str]:
        qemu_exe = Path(self.config["qemu_path"])
        qemu_img = qemu_exe.parent / "qemu-img.exe"
        disk_path = Path(self.config["disk_image"])

        if not qemu_img.exists():
            return False, f"qemu-img.exe nahi mila: {qemu_img}"

        if disk_path.exists():
            return True, "Virtual disk pehle se maujood hai."

        os.makedirs(disk_path.parent, exist_ok=True)
        cmd = [str(qemu_img), "create", "-f", "qcow2", str(disk_path), f"{size_gb}G"]

        try:
            subprocess.run(cmd, check=True, capture_output=True, text=True)
            return True, f"Virtual disk ready: {disk_path.name} ({size_gb}GB)"
        except subprocess.CalledProcessError as e:
            return False, f"Disk banane mein error: {e.stderr.strip()}"

    def start(self, boot_from_iso: bool = False) -> tuple[bool, str]:
        if self.is_running():
            return False, "Emulator pehle se chal raha hai."

        qemu_exe = Path(self.config["qemu_path"])
        disk_path = Path(self.config["disk_image"])
        iso_path = self.config.get("iso_image", "").strip()
        uefi_code = qemu_exe.parent / "share" / "edk2-x86_64-code.fd"
        uefi_vars_template = qemu_exe.parent / "share" / "edk2-x86_64-vars.fd"
        uefi_vars = disk_path.parent / "edk2-vars.fd"

        if not qemu_exe.exists():
            return False, f"QEMU binary nahi mila: {qemu_exe}"

        if not disk_path.exists():
            return False, "Virtual disk nahi mili. Pehle disk create karein."

        ram = str(self.config.get("ram_mb", 4096))
        cores = str(self.config.get("cpu_cores", 4))
        port = str(self.config.get("adb_port", 5555))

        cmd = [
            str(qemu_exe),
            "-accel", "whpx",
            "-cpu", "host",
            "-m", ram,
            "-smp", cores,
            "-hda", str(disk_path),
            "-net", "nic,model=virtio",
            "-net", "user,hostfwd=tcp::5556-:5555",
            "-vga", "vmware",
            "-device", "virtio-tablet-pci",
            "-audiodev", "dsound,id=snd0,out.buffer-length=200000,out.frequency=48000",
            "-device", "intel-hda",
            "-device", "hda-duplex,audiodev=snd0",
            "-name", "YashEmu Tablet",
            "-display", "sdl,window-close=on,show-cursor=off",
        ]

        if uefi_code.exists():
            cmd.extend([
                "-drive", f"if=pflash,format=raw,readonly=on,file={uefi_code}"
            ])
            if uefi_vars_template.exists():
                if not uefi_vars.exists():
                    shutil.copy2(uefi_vars_template, uefi_vars)
                cmd.extend([
                    "-drive", f"if=pflash,format=raw,file={uefi_vars}"
                ])

        if boot_from_iso:
            if not iso_path or not Path(iso_path).exists():
                return False, "Valid ISO file select karein."
            cmd.extend([
                "-drive", f"file={iso_path},media=cdrom,readonly=on,if=none,id=cdrom0",
                "-device", "ide-cd,drive=cdrom0,bootindex=1",
            ])

        try:
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            )

            # Background thread jo turant QEMU window hide karke YashEmu Tablet banayega
            threading.Thread(target=self._rebrand_window_bg, daemon=True).start()

            time.sleep(0.8)
            if self.process.poll() is not None:
                err = self.process.stderr.read().strip() if self.process.stderr else "Unknown error"
                self.process = None
                return False, f"QEMU crash ho gaya: {err}"
            return True, "YashEmu Tablet launch ho gaya."
        except OSError as e:
            return False, f"Launch failed: {e}"

    def stop(self) -> tuple[bool, str]:
        if not self.is_running():
            return True, "Emulator band hai."
        try:
            self.process.terminate()
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()
        finally:
            self.process = None
        return True, "Emulator band kar diya gaya."
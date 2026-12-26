import os
import subprocess
from pathlib import Path


class AdbBridge:
    def __init__(self, adb_path: str, port: int = 5555):
        self.adb_path = adb_path
        self.target = f"127.0.0.1:5556"

    def _run(self, args: list[str], timeout: int = 20) -> tuple[bool, str]:
        if not Path(self.adb_path).exists():
            return False, f"adb.exe nahi mila: {self.adb_path}"

        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        try:
            result = subprocess.run(
                [self.adb_path] + args,
                capture_output=True,
                text=True,
                timeout=timeout,
                creationflags=flags
            )
            output = (result.stdout or result.stderr).strip()
            return result.returncode == 0, output
        except subprocess.TimeoutExpired:
            return False, "ADB command timeout ho gaya."
        except OSError as e:
            return False, str(e)

    def connect(self) -> tuple[bool, str]:
        ok, out = self._run(["connect", self.target], timeout=10)
        if ok and ("connected" in out.lower() or "already connected" in out.lower()):
            return True, out
        return False, out or "Connection failed."

    def install_apk(self, apk_path: str) -> tuple[bool, str]:
        if not Path(apk_path).exists():
            return False, "APK file nahi mili."
        self.connect()
        return self._run(["-s", self.target, "install", "-r", apk_path], timeout=120)

    def keyevent(self, code: int) -> tuple[bool, str]:
        return self._run(["-s", self.target, "shell", "input", "keyevent", str(code)], timeout=5)

    def home(self) -> tuple[bool, str]:
        return self.keyevent(3)

    def back(self) -> tuple[bool, str]:
        return self.keyevent(4)

    def recents(self) -> tuple[bool, str]:
        return self.keyevent(187)

    def volume_up(self) -> tuple[bool, str]:
        return self.keyevent(24)

    def volume_down(self) -> tuple[bool, str]:
        return self.keyevent(25)
"""Small, local Windows tray listener that launches JARVIS on 'Hey Jarvis'."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import psutil
import sounddevice as sd
from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QStyle

from core.wake_word import WakeWordDetector, is_ready
from memory.config_manager import get_wake_word_enabled

BASE = Path(__file__).resolve().parent
PID_FILE = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Jarvis" / "wake_listener.pid"
APP_SCRIPT = BASE / "main.py"
RATE = 16000
BLOCK = 1024


class _Bridge(QObject):
    detected = pyqtSignal()


def main() -> int:
    try:
        PID_FILE.parent.mkdir(parents=True, exist_ok=True)
        PID_FILE.write_text(str(os.getpid()), encoding="ascii")
    except OSError:
        pass
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    bridge = _Bridge()
    tray = QSystemTrayIcon(app.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon), app)
    tray.setToolTip("JARVIS — detetor local Hey Jarvis")
    menu = QMenu()
    status = QAction("A iniciar…", menu)
    status.setEnabled(False)
    menu.addAction(status)
    menu.addSeparator()
    quit_action = QAction("Sair do detetor", menu)
    quit_action.triggered.connect(app.quit)
    menu.addAction(quit_action)
    tray.setContextMenu(menu)
    tray.show()

    import threading
    stop_event = threading.Event()
    detector: WakeWordDetector | None = None
    stream = None
    child: subprocess.Popen | None = None
    state = {"busy": False, "last_status": ""}

    def set_status(msg: str):
        if state["last_status"] != msg:
            state["last_status"] = msg
            status.setText(msg)
            tray.setToolTip("JARVIS — " + msg)

    def project_running() -> bool:
        for proc in psutil.process_iter(["pid", "cmdline"]):
            try:
                if proc.pid == os.getpid():
                    continue
                cmd = proc.info.get("cmdline") or []
                if any(Path(part).name.lower() == "main.py" for part in cmd if part):
                    if any(str(BASE).lower() in str(part).lower() for part in cmd if part):
                        return True
                    try:
                        if Path(proc.cwd()).resolve() == BASE.resolve():
                            return True
                    except Exception:
                        return True
            except (psutil.NoSuchProcess, psutil.AccessDenied, OSError):
                pass
        return False

    def stop_capture():
        nonlocal stream, detector
        if stream is not None:
            try:
                stream.stop()
                stream.close()
            except Exception:
                pass
            stream = None
        if detector is not None:
            detector.stop()
            detector = None

    def detected():
        nonlocal child
        if state["busy"] or stop_event.is_set():
            return
        state["busy"] = True
        stop_capture()
        env = os.environ.copy()
        env["JARVIS_WAKE_TRIGGERED"] = "1"
        pythonw = Path(sys.executable).with_name("pythonw.exe")
        executable = str(pythonw if pythonw.exists() else Path(sys.executable))
        try:
            try:
                import winsound
                winsound.Beep(1200, 100)
                winsound.Beep(1800, 150)
            except Exception:
                pass
            tray.showMessage("JARVIS", "Voz detetada! A abrir o JARVIS…",
                             QSystemTrayIcon.MessageIcon.Information, 2500)
            child = subprocess.Popen([executable, str(APP_SCRIPT)], cwd=str(BASE), env=env)
            set_status("JARVIS aberto; microfone do detetor em pausa")
        except Exception:
            state["busy"] = False
            set_status("Falha ao abrir JARVIS")

    bridge.detected.connect(detected)

    def audio_callback(indata, _frames, _time_info, _status):
        if detector is not None:
            detector.feed(indata)

    def tick():
        nonlocal detector, stream, child
        if stop_event.is_set():
            return
        if child is not None:
            if child.poll() is None:
                set_status("JARVIS aberto; microfone do detetor em pausa")
                return
            child = None
            state["busy"] = False
        if project_running():
            stop_capture()
            set_status("JARVIS aberto; detetor em pausa")
            return
        if not get_wake_word_enabled():
            stop_capture()
            set_status("Ativa WAKE WORD nas definições do JARVIS")
            return
        if not is_ready():
            stop_capture()
            set_status("Instala o modelo WAKE WORD nas definições")
            return
        if stream is not None:
            return
        detector = WakeWordDetector(bridge.detected.emit, logger=lambda _m: None)
        if not detector.start():
            detector = None
            set_status("Modelo de voz indisponível")
            return
        try:
            stream = sd.InputStream(samplerate=RATE, channels=1, dtype="int16",
                                    blocksize=BLOCK, callback=audio_callback)
            stream.start()
            set_status("A ouvir localmente: Hey Jarvis")
        except Exception:
            stop_capture()
            set_status("Microfone indisponível")

    def cleanup():
        stop_event.set()
        stop_capture()
        try:
            if PID_FILE.read_text(encoding="ascii").strip() == str(os.getpid()):
                PID_FILE.unlink(missing_ok=True)
        except OSError:
            pass

    app.aboutToQuit.connect(cleanup)
    timer = QTimer()
    timer.timeout.connect(tick)
    timer.start(2000)
    tick()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

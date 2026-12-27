"""
Configures JARVIS Wake Word background listener to start automatically with Windows.
Creates a shortcut in the user's Startup folder (shell:startup) and registers in the Registry.
"""
import os
import sys
import subprocess
from pathlib import Path

BASE = Path(__file__).resolve().parent
WAKE_LISTENER = BASE / "wake_listener.py"
ICON = BASE / "config" / "jarvis.ico"

def get_pythonw():
    p311 = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Python" / "Python311" / "pythonw.exe"
    if p311.exists():
        return str(p311)
    pyw = Path(sys.executable).with_name("pythonw.exe")
    if pyw.exists():
        return str(pyw)
    return sys.executable

def setup_startup_shortcut():
    pyw = get_pythonw()
    ps_cmd = (
        f"$w = New-Object -ComObject WScript.Shell; "
        f"$p = [Environment]::GetFolderPath('Startup') + '\\JARVIS_WakeListener.lnk'; "
        f"$s = $w.CreateShortcut($p); "
        f"$s.TargetPath = '{pyw}'; "
        f"$s.Arguments = '\"{str(WAKE_LISTENER)}\"'; "
        f"$s.WorkingDirectory = '{str(BASE)}'; "
        f"$s.IconLocation = '{str(ICON)},0'; "
        f"$s.Description = 'JARVIS - Hey Jarvis Background Listener'; "
        f"$s.WindowStyle = 7; "
        f"$s.Save(); "
        f"Write-Host 'Created at:' $p"
    )
    res = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_cmd],
                         capture_output=True, text=True)
    if res.returncode == 0:
        print("Startup shortcut created:", res.stdout.strip())
        return True
    else:
        print("Error creating startup shortcut:", res.stderr)
        return False

def setup_registry():
    try:
        import winreg
        pyw = get_pythonw()
        reg = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                             r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_ALL_ACCESS)
        winreg.SetValueEx(reg, "JARVIS_AI", 0, winreg.REG_SZ, f'"{pyw}" "{WAKE_LISTENER}"')
        winreg.CloseKey(reg)
        print("Registered in Windows Registry: HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run -> JARVIS_AI")
        return True
    except Exception as e:
        print("Registry registration note:", e)
        return False

def start_listener_now():
    """Starts wake_listener.py in background if not already running."""
    import psutil
    for proc in psutil.process_iter(["pid", "cmdline"]):
        try:
            if proc.pid == os.getpid():
                continue
            cmd = proc.info.get("cmdline") or []
            if any(Path(c).name.lower() == "wake_listener.py" for c in cmd if c):
                print(f"wake_listener.py is already running (PID: {proc.pid})")
                return
        except Exception:
            pass
    pyw = get_pythonw()
    ps_cmd = f"Start-Process -FilePath '{pyw}' -ArgumentList '\"{str(WAKE_LISTENER)}\"' -WorkingDirectory '{str(BASE)}'"
    subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_cmd],
                   capture_output=True, text=True)
    print("Started wake_listener.py in background!")

if __name__ == "__main__":
    print("--- Configuring JARVIS Autostart & Wake Listener ---")
    s_ok = setup_startup_shortcut()
    r_ok = setup_registry()
    start_listener_now()
    print("Done! Autostart configured successfully.")

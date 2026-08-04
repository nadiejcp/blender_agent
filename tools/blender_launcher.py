"""
Helper module to check if live Blender socket bridge is running, and auto-start Blender background server loading character.blend.
"""

import socket
import subprocess
import time
import os
import sys
import glob
import shutil
from typing import Dict, Any, Optional

_blender_process = None

def find_blender_executable(override_path: Optional[str] = None) -> str:
    """
    Finds the Blender executable path automatically.
    1. If override_path is provided and exists on disk, returns it.
    2. Checks if 'blender' or 'blender.exe' is available in system PATH.
    3. Searches standard installation directories per OS, returning the highest version found.
    4. Falls back to override_path or 'blender'.
    """
    if override_path and os.path.exists(override_path):
        return os.path.abspath(override_path)

    # 1. Check system PATH
    which_path = shutil.which("blender") or shutil.which("blender.exe")
    if which_path:
        return which_path

    # 2. Check standard installation locations per platform
    candidates = []

    if sys.platform == "win32":
        search_dirs = [
            r"C:\Program Files\Blender Foundation",
            r"C:\Program Files (x86)\Blender Foundation",
            os.path.expandvars(r"%LOCALAPPDATA%\Programs\Blender Foundation"),
            r"C:\Program Files (x86)\Steam\steamapps\common\Blender",
            r"C:\Program Files\Steam\steamapps\common\Blender",
        ]
        for base in search_dirs:
            if os.path.exists(base):
                found = glob.glob(os.path.join(base, "*", "blender.exe")) + glob.glob(os.path.join(base, "blender.exe"))
                candidates.extend(found)
    elif sys.platform == "darwin":
        mac_paths = [
            "/Applications/Blender.app/Contents/MacOS/Blender",
            os.path.expanduser("~/Applications/Blender.app/Contents/MacOS/Blender"),
        ]
        for p in mac_paths:
            if os.path.exists(p):
                candidates.append(p)
    else:  # Linux / Unix
        linux_paths = [
            "/usr/bin/blender",
            "/usr/local/bin/blender",
            "/snap/bin/blender",
            os.path.expanduser("~/.local/bin/blender"),
        ]
        for p in linux_paths:
            if os.path.exists(p):
                candidates.append(p)

    if candidates:
        candidates.sort(reverse=True)
        return os.path.abspath(candidates[0])

    return override_path or "blender"

def is_bridge_alive(host: str = "127.0.0.1", port: int = 9876, timeout: float = 1.0) -> bool:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(timeout)
            s.connect((host, port))
            return True
    except (ConnectionRefusedError, socket.timeout, OSError):
        return False

def ensure_blend_file_exists(blend_filepath: str, blender_exe: Optional[str] = None) -> str:
    """Check if target blend file exists, create empty blend file if missing."""
    if not blend_filepath:
        return ""
    blender_exe = find_blender_executable(blender_exe)
    abs_path = os.path.abspath(blend_filepath)
    if not os.path.exists(abs_path):
        print(f"[Launcher] Target blend file '{blend_filepath}' not found. Creating initial file at {abs_path}...")
        escaped_path = abs_path.replace("\\", "\\\\")
        cmd = [
            blender_exe,
            "--background",
            "--python-expr",
            f"import bpy; bpy.ops.wm.save_as_mainfile(filepath=r'{escaped_path}')"
        ]
        try:
            creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=30, creationflags=creationflags)
            if os.path.exists(abs_path):
                print(f"[Launcher] Successfully created initial blend file: '{abs_path}'.")
            else:
                print(f"[Launcher] Failed to create blend file. Output: {res.stdout[-200:]}")
        except Exception as e:
            print(f"[Launcher] Exception while creating blend file: {e}")
    return abs_path

def ensure_blender_running(config: Dict[str, Any]) -> bool:
    global _blender_process
    bridge_cfg = config.get("bridge", {})
    host = bridge_cfg.get("host", "127.0.0.1")
    port = bridge_cfg.get("port", 9876)
    blender_exe = find_blender_executable(bridge_cfg.get("blender_executable"))
    default_blend = bridge_cfg.get("default_blend_file", "character.blend")

    # Always ensure character.blend exists on disk before launching
    blend_path = ensure_blend_file_exists(default_blend, blender_exe)

    if is_bridge_alive(host, port):
        if blend_path and os.path.exists(blend_path):
            try:
                import json
                payload = json.dumps({"action": "open_file", "filepath": blend_path})
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                    s.settimeout(3.0)
                    s.connect((host, port))
                    s.sendall(payload.encode("utf-8"))
                    s.recv(65536)
            except Exception:
                pass
        return True

    print(f"[Launcher] Blender bridge socket ({host}:{port}) not detected. Auto-launching Blender in background...")

    os.makedirs("scripts", exist_ok=True)
    bridge_script = os.path.abspath(os.path.join("scripts", "start_bridge.py"))
    root_dir = os.path.abspath(".")
    blend_path_escaped = blend_path.replace("\\", "\\\\")

    script_content = f"""import sys
import os
import time

sys.path.insert(0, r"{root_dir}")

import bpy
from blender_addon.bridge_server import start_server, _task_queue, execute_payload

if r"{blend_path_escaped}" and os.path.exists(r"{blend_path_escaped}"):
    try:
        bpy.ops.wm.open_mainfile(filepath=r"{blend_path_escaped}")
        print(f"[Blender Background Bridge] Opened blend file: r'{blend_path_escaped}'")
    except Exception as e:
        print(f"[Blender Background Bridge] Warning loading blend file: {{e}}")

msg = start_server(host="{host}", port={port})
print(f"[Blender Background Bridge] {{msg}}")

while True:
    while not _task_queue.empty():
        task_id, payload = _task_queue.get()
        from blender_addon.bridge_server import _response_data, _response_events
        result = execute_payload(payload)
        _response_data[task_id] = result
        if task_id in _response_events:
            _response_events[task_id].set()
    time.sleep(0.05)
"""
    with open(bridge_script, "w", encoding="utf-8") as f:
        f.write(script_content)

    cmd = [blender_exe]
    if blend_path and os.path.exists(blend_path):
        cmd.append(blend_path)
    cmd.extend(["--background", "--python", bridge_script])

    try:
        creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        _blender_process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            creationflags=creationflags
        )
        for _ in range(30):
            time.sleep(0.2)
            if is_bridge_alive(host, port):
                print(f"[Launcher] Blender background bridge successfully started on {host}:{port} with '{default_blend}'.")
                return True
        print("[Launcher] Warning: Blender background process launched, waiting for socket...")
        return is_bridge_alive(host, port)
    except Exception as e:
        print(f"[Launcher] Failed to auto-launch Blender process: {e}")
        return False

"""
Helper module to check if live Blender socket bridge is running, and auto-start Blender background server loading character.blend.
"""

import socket
import subprocess
import time
import os
import sys
from typing import Dict, Any

_blender_process = None

def is_bridge_alive(host: str = "127.0.0.1", port: int = 9876, timeout: float = 1.0) -> bool:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(timeout)
            s.connect((host, port))
            return True
    except (ConnectionRefusedError, socket.timeout, OSError):
        return False

def ensure_blender_running(config: Dict[str, Any]) -> bool:
    global _blender_process
    bridge_cfg = config.get("bridge", {})
    host = bridge_cfg.get("host", "127.0.0.1")
    port = bridge_cfg.get("port", 9876)
    blender_exe = bridge_cfg.get("blender_executable", "blender")
    default_blend = bridge_cfg.get("default_blend_file", "character.blend")

    if is_bridge_alive(host, port):
        return True

    print(f"[Launcher] Blender bridge socket ({host}:{port}) not detected. Auto-launching Blender in background...")

    os.makedirs("scripts", exist_ok=True)
    bridge_script = os.path.abspath(os.path.join("scripts", "start_bridge.py"))
    root_dir = os.path.abspath(".")
    blend_path = os.path.abspath(default_blend) if default_blend else ""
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

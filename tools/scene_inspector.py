"""
Scene Inspector Tool: Requests scene tree, materials, and object data from Blender.
"""

import json
import socket
import subprocess
import os
from typing import Dict, Any

class SceneInspector:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        bridge_cfg = config.get("bridge", {})
        self.host = bridge_cfg.get("host", "127.0.0.1")
        self.port = bridge_cfg.get("port", 9876)
        self.timeout = bridge_cfg.get("timeout", 10)
        self.blender_exe = bridge_cfg.get("blender_executable", "blender")
        self.default_blend = bridge_cfg.get("default_blend_file", "")

    def inspect(self) -> str:
        """Inspect the current scene via live socket bridge or CLI fallback."""
        payload = json.dumps({"action": "inspect_scene"})
        
        # Try live socket bridge
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(self.timeout)
                s.connect((self.host, self.port))
                s.sendall(payload.encode("utf-8"))
                response = s.recv(65536).decode("utf-8")
                return response
        except (ConnectionRefusedError, socket.timeout, OSError):
            pass

        # Subprocess CLI fallback
        return self._inspect_fallback()

    def _inspect_fallback(self) -> str:
        script_path = os.path.join("scripts", "describe_scene.py")
        if not os.path.exists(script_path):
            return "Error: describe_scene.py script not found for fallback."

        cmd = [self.blender_exe]
        if self.default_blend and os.path.exists(self.default_blend):
            cmd.append(self.default_blend)
        cmd.extend(["--background", "--python", script_path])

        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            stdout = res.stdout
            if "SCENE_JSON_START" in stdout and "SCENE_JSON_END" in stdout:
                start = stdout.index("SCENE_JSON_START") + len("SCENE_JSON_START")
                end = stdout.index("SCENE_JSON_END")
                return stdout[start:end].strip()
            return stdout or "Empty scene output from fallback."
        except Exception as e:
            return f"Error executing fallback scene inspection: {str(e)}"

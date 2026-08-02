"""
Vision Tool: Requests viewport renders from Blender for visual feedback.
Includes automatic Blender background launcher (loading character.blend) and CLI render fallback.
"""

import json
import socket
import subprocess
import os
from typing import Dict, Any
from tools.blender_launcher import ensure_blender_running, is_bridge_alive

class VisionTool:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        bridge_cfg = config.get("bridge", {})
        self.host = bridge_cfg.get("host", "127.0.0.1")
        self.port = bridge_cfg.get("port", 9876)
        self.timeout = bridge_cfg.get("timeout", 15)
        self.blender_exe = bridge_cfg.get("blender_executable", "blender")
        self.default_blend = bridge_cfg.get("default_blend_file", "character.blend")

    def capture_viewport(self, output_filename: str = "viewport_render.png") -> str:
        """Request rendering of current viewport with auto-launch and CLI fallback."""
        os.makedirs("logs", exist_ok=True)
        output_path = os.path.abspath(os.path.join("logs", output_filename))

        # Ensure Blender is running or auto-started with character.blend
        if not is_bridge_alive(self.host, self.port):
            ensure_blender_running(self.config)

        payload = json.dumps({"action": "capture_vision", "filepath": output_path})

        # Attempt live socket bridge capture
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(self.timeout)
                s.connect((self.host, self.port))
                s.sendall(payload.encode("utf-8"))
                response = s.recv(65536).decode("utf-8")
                return response
        except Exception:
            pass

        # Fallback: Headless background CLI render loading character.blend
        return self._render_fallback(output_path)

    def _render_fallback(self, output_path: str) -> str:
        """Fallback method: Renders frame via headless Blender CLI loading character.blend."""
        blend_path = os.path.abspath(self.default_blend) if self.default_blend else ""
        cmd = [self.blender_exe]
        if blend_path and os.path.exists(blend_path):
            cmd.append(blend_path)

        escaped_output = output_path.replace("\\", "\\\\")
        escaped_blend = blend_path.replace("\\", "\\\\")
        
        python_expr = (
            f"import os, bpy; "
            f"(os.path.exists(r'{escaped_blend}') and bpy.ops.wm.open_mainfile(filepath=r'{escaped_blend}')); "
            f"bpy.context.scene.render.filepath = r'{escaped_output}'; "
            f"bpy.ops.render.render(write_still=True)"
        )
        cmd.extend(["--background", "--python-expr", python_expr])

        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            if os.path.exists(output_path):
                return f"Viewport snapshot rendered via CLI fallback for '{self.default_blend}' to {output_path}"
            else:
                return f"CLI render completed but output file missing.\nOutput: {res.stdout[-300:]}"
        except Exception as e:
            return f"CLI fallback render error: {str(e)}"

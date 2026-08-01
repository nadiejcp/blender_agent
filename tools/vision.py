"""
Vision Tool: Requests viewport renders from Blender for visual feedback.
"""

import json
import socket
import os
from typing import Dict, Any

class VisionTool:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        bridge_cfg = config.get("bridge", {})
        self.host = bridge_cfg.get("host", "127.0.0.1")
        self.port = bridge_cfg.get("port", 9876)
        self.timeout = bridge_cfg.get("timeout", 15)

    def capture_viewport(self, output_filename: str = "viewport_render.png") -> str:
        """Request rendering of current viewport."""
        os.makedirs("logs", exist_ok=True)
        output_path = os.path.abspath(os.path.join("logs", output_filename))
        payload = json.dumps({"action": "capture_vision", "filepath": output_path})

        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(self.timeout)
                s.connect((self.host, self.port))
                s.sendall(payload.encode("utf-8"))
                response = s.recv(65536).decode("utf-8")
                return response
        except Exception as e:
            return f"Failed to capture viewport via bridge: {str(e)}"

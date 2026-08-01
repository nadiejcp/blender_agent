"""
Code Executor Tool: Pre-processes and sends python code to Blender.
"""

import json
import socket
import subprocess
import os
import re
from typing import Dict, Any, Optional

FORBIDDEN_KEYWORDS = ["import os", "import sys", "import subprocess", "import shutil", "import pathlib", "open(", "eval(", "exec("]

class CodeExecutor:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        bridge_cfg = config.get("bridge", {})
        self.host = bridge_cfg.get("host", "127.0.0.1")
        self.port = bridge_cfg.get("port", 9876)
        self.timeout = bridge_cfg.get("timeout", 15)
        self.blender_exe = bridge_cfg.get("blender_executable", "blender")
        self.default_blend = bridge_cfg.get("default_blend_file", "")

    def validate_code(self, code: str) -> Optional[str]:
        """Check code for forbidden unsafe statements."""
        for kw in FORBIDDEN_KEYWORDS:
            if kw in code:
                return f"Safety Violation: Use of forbidden keyword '{kw}' is prohibited."
        return None

    def execute(self, code: str) -> str:
        """Execute Python code string in Blender."""
        safety_error = self.validate_code(code)
        if safety_error:
            return safety_error

        payload = json.dumps({"action": "execute_code", "code": code})

        # Try socket bridge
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
        return self._execute_fallback(code)

    def _execute_fallback(self, code: str) -> str:
        os.makedirs("scripts", exist_ok=True)
        runner_path = os.path.join("scripts", "runner.py")
        
        # Format code into runner.py
        runner_template = f"""import bpy

# === GENERATED CODE START ===
{code}
# === GENERATED CODE END ===

def main():
    if 'build' in globals():
        build(bpy)
    bpy.ops.wm.save_mainfile()

if __name__ == '__main__':
    main()
"""
        with open(runner_path, "w", encoding="utf-8") as f:
            f.write(runner_template)

        cmd = [self.blender_exe]
        if self.default_blend and os.path.exists(self.default_blend):
            cmd.append(self.default_blend)
        cmd.extend(["--background", "--python", runner_path])

        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            if res.returncode == 0:
                return f"Execution successful.\nOutput:\n{res.stdout[-500:]}"
            else:
                return f"Execution failed.\nError:\n{res.stderr or res.stdout}"
        except Exception as e:
            return f"Subprocess execution error: {str(e)}"

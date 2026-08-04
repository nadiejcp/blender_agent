"""
Code Executor Tool: Pre-processes and sends python code to Blender.
"""

import json
import socket
import subprocess
import os
import re
from typing import Dict, Any, Optional
from tools.blender_launcher import ensure_blend_file_exists

FORBIDDEN_KEYWORDS = ["os.remove", "os.system", "import sys", "import subprocess", "import shutil", "import pathlib", "open(", "eval(", "exec("]

def sanitize_code_payload(code: str) -> str:
    """Extract clean Python code from raw LLM output, removing markdown fences and trailing text."""
    if not code:
        return ""
    
    # 1. Try extracting content inside <CODE> ... </CODE>
    code_match = re.search(r"<CODE>(.*?)</CODE>", code, re.DOTALL)
    if code_match:
        code = code_match.group(1)
    else:
        # 2. Try extracting content inside ```python ... ``` or ``` ... ```
        md_match = re.search(r"```(?:python)?\s*(.*?)\s*```", code, re.DOTALL)
        if md_match:
            code = md_match.group(1)

    # 3. Strip any stray ``` markers
    code = re.sub(r"^```(?:python)?", "", code, flags=re.MULTILINE)
    code = re.sub(r"```$", "", code, flags=re.MULTILINE)

    # 4. If def build(bpy) exists, strip any unindented non-python prose trailing after the code block
    if "def build(" in code:
        lines = code.split("\n")
        start_idx = 0
        for i, l in enumerate(lines):
            stripped = l.strip()
            if stripped.startswith("import ") or stripped.startswith("from ") or stripped.startswith("def build("):
                start_idx = i
                break
        
        clean_lines = []
        for l in lines[start_idx:]:
            stripped = l.strip()
            # If line is non-empty, unindented, and not a python construct or comment, stop capturing
            if clean_lines and stripped and not l.startswith(" ") and not l.startswith("\t"):
                if not (stripped.startswith("#") or stripped.startswith("def ") or stripped.startswith("class ") or stripped.startswith("import ") or stripped.startswith("from ") or stripped.startswith("try:") or stripped.startswith("except") or stripped.startswith("finally:") or stripped.startswith("if __name__")):
                    break
            clean_lines.append(l)
        code = "\n".join(clean_lines)

    return code.strip()


class CodeExecutor:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        bridge_cfg = config.get("bridge", {})
        self.host = bridge_cfg.get("host", "127.0.0.1")
        self.port = bridge_cfg.get("port", 9876)
        self.timeout = bridge_cfg.get("timeout", 15)
        self.blender_exe = bridge_cfg.get("blender_executable", "blender")
        self.default_blend = bridge_cfg.get("default_blend_file", "character.blend")

    def validate_code(self, code: str) -> Optional[str]:
        """Check code for forbidden unsafe statements."""
        for kw in FORBIDDEN_KEYWORDS:
            if kw in code:
                return f"Safety Violation: Use of forbidden keyword '{kw}' is prohibited."
        return None

    def execute(self, code: str) -> str:
        """Execute Python code string in Blender."""
        code = sanitize_code_payload(code)
        safety_error = self.validate_code(code)
        if safety_error:
            return safety_error

        payload = json.dumps({"action": "execute_code", "code": code, "default_blend": self.default_blend})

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
        blend_path = ensure_blend_file_exists(self.default_blend, self.blender_exe)
        
        default_blend_escaped = os.path.abspath(self.default_blend).replace("\\", "\\\\")
        # Format code into runner.py
        runner_template = f"""import bpy
import os

# === GENERATED CODE START ===
{code}
# === GENERATED CODE END ===

def main():
    if 'build' in globals():
        build(bpy)
    try:
        target_path = bpy.data.filepath if bpy.data.filepath else r"{default_blend_escaped}"
        bpy.ops.wm.save_as_mainfile(filepath=target_path)
    except Exception as e:
        print(f"Auto-save error: {{e}}")

if __name__ == '__main__':
    main()
"""
        with open(runner_path, "w", encoding="utf-8") as f:
            f.write(runner_template)

        cmd = [self.blender_exe]
        if blend_path and os.path.exists(blend_path):
            cmd.append(blend_path)
        cmd.extend(["--background", "--python", runner_path])

        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            if res.returncode == 0:
                return f"Execution successful.\nOutput:\n{res.stdout[-500:]}"
            else:
                return f"Execution failed.\nError:\n{res.stderr or res.stdout}"
        except Exception as e:
            return f"Subprocess execution error: {str(e)}"

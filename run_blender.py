import subprocess
import os

BLENDER_FILE = "character.blend"

def run_blender(script_path):
    """Runs blender with a python script"""

    if os.path.exists(BLENDER_FILE):
        cmd = [
            "blender",
            "--background",
            BLENDER_FILE,
            "--python",
            script_path
        ]
    else:
        # first run: no scene yet
        cmd = [
            "blender",
            "--background",
            "--python",
            script_path
        ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.stdout

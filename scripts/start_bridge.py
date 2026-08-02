import sys
import os
import time

sys.path.insert(0, r"C:\Users\jairo\Documents\GitHub\blender_agent")

import bpy
from blender_addon.bridge_server import start_server, _task_queue, execute_payload

if r"C:\\Users\\jairo\\Documents\\GitHub\\blender_agent\\character.blend" and os.path.exists(r"C:\\Users\\jairo\\Documents\\GitHub\\blender_agent\\character.blend"):
    try:
        bpy.ops.wm.open_mainfile(filepath=r"C:\\Users\\jairo\\Documents\\GitHub\\blender_agent\\character.blend")
        print(f"[Blender Background Bridge] Opened blend file: r'C:\\Users\\jairo\\Documents\\GitHub\\blender_agent\\character.blend'")
    except Exception as e:
        print(f"[Blender Background Bridge] Warning loading blend file: {e}")

msg = start_server(host="127.0.0.1", port=9876)
print(f"[Blender Background Bridge] {msg}")

while True:
    while not _task_queue.empty():
        task_id, payload = _task_queue.get()
        from blender_addon.bridge_server import _response_data, _response_events
        result = execute_payload(payload)
        _response_data[task_id] = result
        if task_id in _response_events:
            _response_events[task_id].set()
    time.sleep(0.05)

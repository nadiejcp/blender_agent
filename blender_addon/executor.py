"""
Main-thread safe code runner for Blender AI Agent using bpy.app.timers.
"""

import bpy
import io
import sys
import traceback
from blender_addon.scene_utils import get_scene_summary, render_viewport_snapshot

def execute_payload(payload):
    """Executes incoming JSON action payload on Blender's main thread."""
    action = payload.get("action")
    
    if action == "inspect_scene":
        return get_scene_summary()
    
    elif action == "capture_vision":
        filepath = payload.get("filepath", "viewport_render.png")
        return render_viewport_snapshot(filepath)
    
    elif action == "execute_code":
        code = payload.get("code", "")
        stdout_capture = io.StringIO()
        old_stdout = sys.stdout
        sys.stdout = stdout_capture

        try:
            # Ensure Blender is in OBJECT mode before executing code
            if bpy.context.object and bpy.context.object.mode != 'OBJECT':
                bpy.ops.object.mode_set(mode='OBJECT')

            # Prepare execution global scope with bpy
            exec_globals = {"bpy": bpy}
            exec(code, exec_globals)

            if "build" in exec_globals and callable(exec_globals["build"]):
                exec_globals["build"](bpy)

            # Return to OBJECT mode after execution
            if bpy.context.object and bpy.context.object.mode != 'OBJECT':
                bpy.ops.object.mode_set(mode='OBJECT')

            # Auto-save changes to active blend file (character.blend)
            try:
                if bpy.data.filepath:
                    bpy.ops.wm.save_mainfile()
            except Exception as save_err:
                print(f"Auto-save mainfile warning: {save_err}")

            sys.stdout = old_stdout
            captured = stdout_capture.getvalue()
            return f"Code executed successfully.\nOutput: {captured}"

        except Exception as e:
            # Always revert to OBJECT mode on error so scene remains interactable
            try:
                if bpy.context.object and bpy.context.object.mode != 'OBJECT':
                    bpy.ops.object.mode_set(mode='OBJECT')
            except Exception:
                pass

            sys.stdout = old_stdout
            err_msg = traceback.format_exc()
            return f"Execution Error: {str(e)}\nTraceback:\n{err_msg}"

    else:
        return f"Unknown action: {action}"

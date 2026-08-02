"""
Helper functions for extracting scene tree metadata and viewport renders inside Blender context.
"""

import bpy
import json

def get_scene_summary():
    """Extract object metadata, transform, materials, hierarchy from active scene."""
    objects_data = []
    for obj in bpy.context.scene.objects:
        materials = [mat.name for mat in obj.data.materials if mat] if hasattr(obj, "data") and hasattr(obj.data, "materials") else []
        obj_info = {
            "name": obj.name,
            "type": obj.type,
            "location": [round(v, 3) for v in obj.location],
            "rotation_euler": [round(v, 3) for v in obj.rotation_euler],
            "scale": [round(v, 3) for v in obj.scale],
            "dimensions": [round(v, 3) for v in obj.dimensions] if hasattr(obj, "dimensions") else [],
            "parent": obj.parent.name if obj.parent else None,
            "materials": materials
        }
        objects_data.append(obj_info)
    
    summary = {
        "active_object": bpy.context.active_object.name if bpy.context.active_object else None,
        "object_count": len(objects_data),
        "objects": objects_data
    }
    return json.dumps(summary, indent=2)

def render_viewport_snapshot(filepath="viewport_render.png"):
    """Render viewport snapshot using OpenGL in GUI mode or fallback to camera render."""
    try:
        scene = bpy.context.scene
        original_filepath = scene.render.filepath
        scene.render.filepath = filepath

        rendered = False

        # If in GUI mode, try fast OpenGL viewport render first
        if not bpy.app.background:
            try:
                override_area = None
                if hasattr(bpy.context, "window_manager") and bpy.context.window_manager:
                    for window in bpy.context.window_manager.windows:
                        for area in window.screen.areas:
                            if area.type == 'VIEW_3D':
                                override_area = area
                                break

                if override_area:
                    override_ctx = {'window': bpy.context.window, 'area': override_area, 'scene': scene}
                    bpy.ops.render.opengl(override_ctx, write_still=True)
                else:
                    bpy.ops.render.opengl(write_still=True)
                rendered = True
            except Exception as opengl_err:
                print(f"[SceneUtils] OpenGL viewport render unavailable ({opengl_err}). Falling back to camera render...")

        # Fallback to standard camera render if OpenGL was unavailable or failed
        if not rendered:
            if not scene.camera:
                for obj in scene.objects:
                    if obj.type == 'CAMERA':
                        scene.camera = obj
                        break
            if not scene.camera:
                bpy.ops.object.camera_add(location=(7, -7, 5), rotation=(1.1, 0, 0.78))
                scene.camera = bpy.context.object

            bpy.ops.render.render(write_still=True)

        scene.render.filepath = original_filepath
        return f"Viewport image saved to {filepath}"
    except Exception as e:
        return f"Viewport snapshot failed: {str(e)}"

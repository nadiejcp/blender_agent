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
    """Render viewport snapshot using OpenGL."""
    try:
        scene = bpy.context.scene
        original_filepath = scene.render.filepath
        scene.render.filepath = filepath
        bpy.ops.render.opengl(write_still=True)
        scene.render.filepath = original_filepath
        return f"Viewport image saved to {filepath}"
    except Exception as e:
        return f"Viewport snapshot failed: {str(e)}"

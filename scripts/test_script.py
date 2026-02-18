import bpy
import os

# create head
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.2, location=(0, 0, 1.6))
head = bpy.context.active_object
head.name = "Head"

# absolute path
project_path = os.getcwd()
blend_path = os.path.join(project_path, "character.blend")

# THIS is the correct save function
bpy.data.libraries.write(blend_path, {bpy.context.scene})

print("Saved to:", blend_path)

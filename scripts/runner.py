import bpy
import os

# === GENERATED CODE START ===
def build(bpy):
    # Create a new mesh object for the head
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=(0.0, 0.0, 0.0))
    head_mesh = bpy.context.object

    # Rename the new mesh object to 'EditableHead'
    head_mesh.name = 'EditableHead'

    # Select the new mesh object
    bpy.ops.object.select_all(action='DESELECT')
    head_mesh.select_set(True)
    bpy.context.view_layer.objects.active = head_mesh

    # Ensure the new mesh is editable
    bpy.ops.object.mode_set(mode='EDIT')

    return "EditableHead created and selected."
# === GENERATED CODE END ===

def main():
    if 'build' in globals():
        build(bpy)
    try:
        target_path = bpy.data.filepath if bpy.data.filepath else os.path.abspath("character.blend")
        bpy.ops.wm.save_as_mainfile(filepath=target_path)
    except Exception as e:
        print(f"Auto-save error: {e}")

if __name__ == '__main__':
    main()

import bpy

# === GENERATED CODE START ===
def build(bpy):
    # Create a new material for the head
    mat = bpy.data.materials.new(name="HeadMaterial")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    # Clear default nodes
    nodes.clear()

    # Create Principled BSDF node
    principled_bsdf = nodes.new(type='ShaderNodeBsdfPrincipled')
    principled_bsdf.location = (0, 0)

    # Create Diffuse Texture node
    diffuse_texture = nodes.new(type='ShaderNodeTexImage')
    diffuse_texture.location = (-200, 0)
    diffuse_texture.image = bpy.data.images.load("C:/path/to/your/diffuse_texture.jpg")  # Provide a valid path to your image file

    # Link nodes
    links.new(diffuse_texture.outputs['Color'], principled_bsdf.inputs['Base Color'])
    mat.node_tree.links.new(principled_bsdf.outputs['BSDF'], mat.node_tree.nodes['Material Output'].inputs['Surface'])

    # Assign material to the head object
    bpy.data.objects["Head"].data.materials.append(mat)
# === GENERATED CODE END ===

def main():
    if 'build' in globals():
        build(bpy)
    bpy.ops.wm.save_mainfile()

if __name__ == '__main__':
    main()

"""
BPY Generator Module (Phase 3)
Converts a resolved ComponentPlan into standardized, executable Blender Python code.
"""

import json
import math
from typing import Dict, Any, List
from core.decomposer import ComponentPlan, Component, Modifier

class BPYGenerator:
    def __init__(self, default_blend_file: str = "character.blend"):
        self.default_blend_file = default_blend_file

    def generate_code(self, plan: ComponentPlan) -> str:
        """Generate a standalone Python script containing def build(bpy) based on ComponentPlan."""
        lines = []
        lines.append("import bpy")
        lines.append("import math")
        lines.append("import os")
        lines.append("")
        lines.append("# === GENERATED 3D RAG SCENE ASSEMBLY CODE ===")
        lines.append("def build(bpy):")
        lines.append("    # Ensure Blender is in OBJECT mode")
        lines.append("    if bpy.context.object and bpy.context.object.mode != 'OBJECT':")
        lines.append("        bpy.ops.object.mode_set(mode='OBJECT')")
        lines.append("")
        lines.append("    # Step 1: Clean existing default mesh objects from scene")
        lines.append("    bpy.ops.object.select_all(action='DESELECT')")
        lines.append("    for obj in bpy.context.scene.collection.objects:")
        lines.append("        if obj.type == 'MESH':")
        lines.append("            obj.select_set(True)")
        lines.append("    bpy.ops.object.delete()")
        lines.append("")
        lines.append(f"    # Step 2: Create root object container")
        lines.append(f"    root_name = '{plan.root_object}'")
        lines.append(f"    root_empty = bpy.data.objects.new(root_name, None)")
        lines.append(f"    bpy.context.scene.collection.objects.link(root_empty)")
        lines.append(f"    root_empty.location = ({plan.root_location[0]}, {plan.root_location[1]}, {plan.root_location[2]})")
        lines.append(f"    root_empty.rotation_euler = (math.radians({plan.root_rotation[0]}), math.radians({plan.root_rotation[1]}), math.radians({plan.root_rotation[2]}))")
        lines.append(f"    root_empty.scale = ({plan.root_scale[0]}, {plan.root_scale[1]}, {plan.root_scale[2]})")
        lines.append("")
        lines.append("    created_objects = {'" + plan.root_object + "': root_empty}")
        lines.append("")
        lines.append("    # Step 3: Instantiate components")

        for comp in plan.components:
            lines.extend(self._generate_component_code(comp, plan.root_object))

        lines.append("    return f'Assembled {len(created_objects)} objects into scene.'")
        lines.append("")
        lines.append("def main():")
        lines.append("    if 'build' in globals():")
        lines.append("        build(bpy)")
        lines.append("    try:")
        lines.append(f"        target_path = bpy.data.filepath if bpy.data.filepath else os.path.abspath('{self.default_blend_file}')")
        lines.append("        bpy.ops.wm.save_as_mainfile(filepath=target_path)")
        lines.append("    except Exception as e:")
        lines.append("        print(f'Auto-save error: {e}')")
        lines.append("")
        lines.append("if __name__ == '__main__':")
        lines.append("    main()")

        return "\n".join(lines)

    def _generate_component_code(self, comp: Component, root_name: str) -> List[str]:
        lines = []
        comp_name = comp.name.replace(" ", "_")
        lines.append(f"    # --- Component: {comp_name} ---")

        # Check if resolved asset path is stored in suggested_query
        asset_info = None
        if comp.type == "retrieved_asset" and comp.suggested_query:
            try:
                asset_info = json.loads(comp.suggested_query)
            except Exception:
                asset_info = None

        if asset_info and isinstance(asset_info, dict) and asset_info.get("file_path"):
            file_path = str(asset_info["file_path"]).replace("\\", "\\\\")
            obj_name = asset_info.get("object_name", "")
            lines.append(f"    # Append retrieved asset from {file_path}")
            lines.append(f"    asset_filepath = r'{file_path}'")
            lines.append(f"    asset_obj_name = '{obj_name}'")
            lines.append(f"    if os.path.exists(asset_filepath) and asset_filepath.endswith('.blend'):")
            lines.append(f"        with bpy.data.libraries.load(asset_filepath) as (data_from, data_to):")
            lines.append(f"            if asset_obj_name in data_from.objects:")
            lines.append(f"                data_to.objects.append(asset_obj_name)")
            lines.append(f"            elif data_from.objects:")
            lines.append(f"                data_to.objects.append(data_from.objects[0])")
            lines.append(f"        if data_to.objects:")
            lines.append(f"            obj = data_to.objects[0]")
            lines.append(f"            obj.name = '{comp_name}'")
            lines.append(f"            bpy.context.scene.collection.objects.link(obj)")
            lines.append(f"        else:")
            lines.append(f"            bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0)")
            lines.append(f"            obj = bpy.context.view_layer.objects.active")
            lines.append(f"            obj.name = '{comp_name}'")
            lines.append(f"    else:")
            lines.append(f"        bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0)")
            lines.append(f"        obj = bpy.context.view_layer.objects.active")
            lines.append(f"        obj.name = '{comp_name}'")
        else:
            # Procedural Primitive Generation
            prim_type = (comp.primitive_type or "SPHERE").upper()
            if prim_type == "CUBE":
                lines.append("    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(0, 0, 0))")
            elif prim_type == "CYLINDER":
                lines.append("    bpy.ops.mesh.primitive_cylinder_add(radius=1.0, depth=2.0, location=(0, 0, 0))")
            elif prim_type == "CONE":
                lines.append("    bpy.ops.mesh.primitive_cone_add(radius1=1.0, depth=2.0, location=(0, 0, 0))")
            elif prim_type == "TORUS":
                lines.append("    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.2, location=(0, 0, 0))")
            elif prim_type == "MONKEY":
                lines.append("    bpy.ops.mesh.primitive_monkey_add(size=2.0, location=(0, 0, 0))")
            else:
                lines.append("    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=(0, 0, 0))")

            lines.append("    obj = bpy.context.view_layer.objects.active")
            lines.append(f"    obj.name = '{comp_name}'")

        # Set Transforms
        loc = comp.relative_location
        rot = comp.relative_rotation
        scl = comp.relative_scale
        lines.append(f"    obj.location = ({loc[0]}, {loc[1]}, {loc[2]})")
        lines.append(f"    obj.rotation_euler = (math.radians({rot[0]}), math.radians({rot[1]}), math.radians({rot[2]}))")
        lines.append(f"    obj.scale = ({scl[0]}, {scl[1]}, {scl[2]})")

        # Set Parent
        parent_target = comp.parent or root_name
        lines.append(f"    parent_name = '{parent_target}'")
        lines.append(f"    if parent_name in created_objects:")
        lines.append(f"        obj.parent = created_objects[parent_name]")
        lines.append(f"    created_objects['{comp_name}'] = obj")

        # Apply Modifiers
        for mod in comp.modifiers:
            mod_name = mod.name.replace(" ", "_")
            mod_type = mod.type.upper()
            lines.append(f"    mod_{mod_name} = obj.modifiers.new(name='{mod_name}', type='{mod_type}')")
            if mod_type == "SUBSURF":
                levels = mod.properties.get("levels", 2)
                lines.append(f"    mod_{mod_name}.levels = {levels}")
                lines.append(f"    mod_{mod_name}.render_levels = {levels}")
            elif mod_type == "MIRROR":
                use_x = mod.properties.get("use_axis_x", True)
                lines.append(f"    mod_{mod_name}.use_axis[0] = {use_x}")
            elif mod_type == "BEVEL":
                width = mod.properties.get("width", 0.02)
                lines.append(f"    mod_{mod_name}.width = {width}")

        # Material Assignment
        r, g, b, a = comp.color
        lines.append(f"    mat_{comp_name} = bpy.data.materials.new(name='{comp_name}_Material')")
        lines.append(f"    mat_{comp_name}.use_nodes = True")
        lines.append(f"    nodes = mat_{comp_name}.node_tree.nodes")
        lines.append(f"    bsdf = nodes.get('Principled BSDF')")
        lines.append(f"    if bsdf:")
        lines.append(f"        bsdf.inputs['Base Color'].default_value = ({r}, {g}, {b}, {a})")
        lines.append(f"    obj.data.materials.append(mat_{comp_name})")
        lines.append("")

        return lines

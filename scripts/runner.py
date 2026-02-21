import os
import bpy
import argparse

# === GENERATED CODE START ===
def build(bpy):
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 1))
    cube = bpy.context.object
    bpy.ops.object.modifier_add(type='SUBSURF')
    modifier = cube.modifiers['Subdivision']
    modifier.levels = 2
# === GENERATED CODE END ===

def main():
  build(bpy)
  bpy.ops.wm.save_mainfile()

if __name__ == "__main__":
  main()

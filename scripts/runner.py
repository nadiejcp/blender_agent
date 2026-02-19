import os
import bpy
import argparse

def builder(bpy):
    # === GENERATED CODE START ===
    pass
    # === GENERATED CODE END ===

def main():
  parser = argparse.ArgumentParser(description="Blender Character Creation Python Execution")
  parser.add_argument("-f", "--filename", type=str, help="Create object (head, body)")
  args = parser.parse_args()
  if not args.filename:
    raise Exception("No filename provided")
  if os.path.exists(args.filename):
    bpy.ops.wm.open_mainfile(filepath=args.filename)
  builder(bpy)
  bpy.ops.wm.save_mainfile(filepath=args.filename)

if __name__ == "__main__":
  main()

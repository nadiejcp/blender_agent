import argparse
import json
from run_blender import run_blender


def get_scene():
    """Ask Blender to describe the current scene"""
    output = run_blender("scripts/describe_scene.py")

    start = output.find("SCENE_JSON_START")
    end = output.find("SCENE_JSON_END")

    if start == -1 or end == -1:
        print("ERROR: Could not read scene from Blender")
        print(output)
        return None

    json_text = output[start+16:end].strip()
    scene = json.loads(json_text)
    return scene


def describe_scene():
    scene = get_scene()
    if scene is None:
        return

    print("\nScene objects:\n")
    for obj in scene:
        print(f"Name: {obj['name']}")
        print(f"Location: {obj['location']}")
        print(f"Size: {obj['dimensions']}")
        print("-" * 30)


def create_object():
    """Calls a Blender creation script"""
    result = run_blender("scripts/test_script.py")
    print(result)


def main():
    parser = argparse.ArgumentParser(description="Blender Character Agent")

    parser.add_argument("-d", "--describe", action="store_true", help="Describe the current scene")
    parser.add_argument("-c", "--create", type=str, help="Create object (head, body)")

    args = parser.parse_args()

    if args.describe:
        describe_scene()

    elif args.create:
        create_object()

    else:
        print("No action specified. Use -d or -c")


if __name__ == "__main__":
    main()

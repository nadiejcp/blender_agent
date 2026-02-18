import bpy
import json

scene_data = []

for obj in bpy.data.objects:
    if obj.type == 'MESH':
        scene_data.append({
            "name": obj.name,
            "location": list(obj.location),
            "dimensions": list(obj.dimensions)
        })

print("SCENE_JSON_START")
print(json.dumps(scene_data))
print("SCENE_JSON_END")

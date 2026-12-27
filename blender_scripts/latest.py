import bpy

print(f"Blender version: {bpy.app.version_string}")
print(f"Scene: {bpy.context.scene.name}")
print(f"Objects ({len(bpy.data.objects)}):")
for obj in bpy.data.objects:
    loc = tuple(round(v, 3) for v in obj.location)
    print(f"  - {obj.name} ({obj.type}) @ {loc}")

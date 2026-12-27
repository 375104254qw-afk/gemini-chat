import bpy

# Create a glossy metallic cyan sphere floating neatly above the origin (non-destructive).
name = "Gemini_Demo_Sphere"
old = bpy.data.objects.get(name)
if old:
    bpy.data.objects.remove(old, do_unlink=True)

bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.8, location=(0.0, 0.0, 2.2))
obj = bpy.context.active_object
obj.name = name
bpy.ops.object.shade_smooth()

mat = bpy.data.materials.get("Gemini_Cyan_Metal") or bpy.data.materials.new("Gemini_Cyan_Metal")
mat.use_nodes = True
bsdf = mat.node_tree.nodes.get("Principled BSDF")
if bsdf:
    bsdf.inputs["Base Color"].default_value = (0.12, 0.72, 0.95, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.85
    bsdf.inputs["Roughness"].default_value = 0.18

obj.data.materials.clear()
obj.data.materials.append(mat)
print(f"Created {obj.name} at {tuple(round(v, 2) for v in obj.location)} with material {mat.name}")

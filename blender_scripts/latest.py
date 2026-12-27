"""
《和女朋友聊AI》12镜情景短剧 —— Blender 5.3.1 一体化场景、角色、三机位切镜与 VSE 成片工程脚本

v2 迭代优化：
- 修正 3D 相机朝 -Y 视角的左右坐标映射：画面左侧为 +X（男主、落地窗、窗帘、落地灯、壁挂空调），
  画面右侧为 -X（女主、红袋薯片、极简挂画），100% 还原分镜参考构图。
- 优化三机位焦段与中心构图（A 机位双人留白舒适，B/C 单人特写居中）。
- 修复 Blender 5.3.1 VSE `new_effect(..., length=...)` 参数变更，18 条中文字幕与花字全部正常创建。
- 创建独立合成成片场景 `VSE_Master_Edit`（Channel 1 主 3D 场景 + Channel 2 配音 + Channel 4 字幕），
  预配 1080x1920 24fps H.264 MP4 输出参数；同时保持主场景 `Scene` 独立，避免预览黑屏。
- 增强本机音频自动探测（含桌面、下载、仓库目录及 D:\\ComfyUI\\assets\\tts_hybrid 等）。
"""

import math
import os
import subprocess
import time
import traceback as _tb
import bpy
import bmesh
from mathutils import Vector, Euler
from bpy_extras.object_utils import world_to_camera_view

# ==============================================================================
# 0. 用户可配置路径（留空则自动探测本机常见目录）
# ==============================================================================
PACK_DIR = ""

FPS = 24
RES_X = 1080
RES_Y = 1920

SHOTS = [
    {
        "id": "01",
        "cam": "Cam_A_TwoShot",
        "dur_s": 5.635,
        "wav": "shot_01.wav",
        "trim_s": None,
        "kf": "kf_01.png",
        "subtitles": [
            (0.00, 0.76, "boy", "宝宝，我刚看个文章，以后超级AI根本不会杀害人类。"),
            (0.76, 1.00, "girl", "那它干嘛？"),
        ],
    },
    {
        "id": "02",
        "cam": "Cam_A_TwoShot",
        "dur_s": 6.350,
        "wav": "shot_02.wav",
        "trim_s": 6.350,
        "kf": "kf_02.png",
        "subtitles": [
            (0.00, 0.62, "boy", "它会把人类当成动物园里的黑猩猩一样，关起来养供它们观赏！"),
            (0.62, 0.96, "girl", "不要，我不要做黑猩猩。"),
        ],
    },
    {
        "id": "03",
        "cam": "Cam_B_GirlCU",
        "dur_s": 1.065,
        "wav": "shot_03.wav",
        "trim_s": None,
        "kf": "kf_03.png",
        "subtitles": [
            (0.00, 1.00, "girl", "我要做长颈鹿。"),
        ],
    },
    {
        "id": "04",
        "cam": "Cam_C_BoyCU",
        "dur_s": 1.990,
        "wav": "shot_04.wav",
        "trim_s": None,
        "kf": "kf_04.png",
        "subtitles": [
            (0.00, 0.75, "boy", "啊？什么？"),
            (0.75, 1.00, "fx", "？？？ CPU已烧干"),
        ],
    },
    {
        "id": "05",
        "cam": "Cam_A_TwoShot",
        "dur_s": 6.415,
        "wav": "shot_05.wav",
        "trim_s": None,
        "kf": "kf_05.png",
        "subtitles": [
            (0.00, 1.00, "boy", "不是，重点是长颈鹿吗？！黑猩猩只是打比方，我是说人类会被关在笼子里！"),
        ],
    },
    {
        "id": "06",
        "cam": "Cam_A_TwoShot",
        "dur_s": 5.855,
        "wav": "shot_06.wav",
        "trim_s": None,
        "kf": "kf_06.png",
        "subtitles": [
            (0.00, 0.46, "girl", "关在笼子里……那还用上班吗？"),
            (0.46, 1.00, "boy", "呃……那应该不用吧，AI会管饭的。"),
        ],
    },
    {
        "id": "07",
        "cam": "Cam_A_TwoShot",
        "dur_s": 6.575,
        "wav": "shot_07.wav",
        "trim_s": None,
        "kf": "kf_07.png",
        "subtitles": [
            (0.00, 1.00, "girl", "那还有这好事？！不用上班包吃包住，每天就负责美美地吃树叶，还不会胖！"),
        ],
    },
    {
        "id": "08",
        "cam": "Cam_A_TwoShot",
        "dur_s": 4.090,
        "wav": "shot_08.wav",
        "trim_s": None,
        "kf": "kf_08.png",
        "subtitles": [
            (0.00, 1.00, "girl", "哎，那你帮我问问AI，长颈鹿馆给装空调不？"),
        ],
    },
    {
        "id": "09",
        "cam": "Cam_A_TwoShot",
        "dur_s": 7.292,
        "wav": "shot_09.wav",
        "trim_s": None,
        "kf": "kf_09.png",
        "subtitles": [
            (0.00, 0.56, "boy", "行行行，你是带空调的长颈鹿。那被AI关起来养，我是什么？"),
            (0.56, 1.00, "girl", "你刚才自己不是说了吗？黑猩猩啊。"),
        ],
    },
    {
        "id": "10",
        "cam": "Cam_A_TwoShot",
        "dur_s": 8.000,
        "wav": "shot_10.wav",
        "trim_s": None,
        "kf": "kf_10.png",
        "subtitles": [
            (0.00, 0.31, "boy", "啊？！凭啥你是长颈鹿我是黑猩猩？！"),
            (0.31, 1.00, "girl", "你看你平时往沙发上一瘫、头发乱糟糟的样子，AI根本不用驯化，直接把你丢进去就能开门营业了！"),
        ],
    },
    {
        "id": "11",
        "cam": "Cam_B_GirlCU",
        "dur_s": 6.475,
        "wav": "shot_11.wav",
        "trim_s": None,
        "kf": "kf_11.png",
        "subtitles": [
            (0.00, 1.00, "girl", "放心啦，我就在隔壁长颈鹿馆。平时闲着没事，我伸长脖子过去看看你，顺便给你丢根香蕉。"),
        ],
    },
    {
        "id": "12",
        "cam": "Cam_C_BoyCU",
        "dur_s": 4.000,
        "wav": None,
        "trim_s": None,
        "kf": "kf_12.png",
        "subtitles": [
            (0.62, 1.00, "fx", "终究是我格局小了……这动物园是非进不可了吗？"),
        ],
    },
]

CREATED_OBJECTS = []
LOG_LINES = []


def log(msg):
    text = str(msg)
    LOG_LINES.append(text)
    print(text)


def flush_script_log():
    feedback_dir = globals().get("BLENDER_FEEDBACK_DIR") or os.environ.get("BLENDER_FEEDBACK_DIR") or ""
    if not feedback_dir:
        return
    try:
        os.makedirs(feedback_dir, exist_ok=True)
        with open(os.path.join(feedback_dir, "script_log.txt"), "w", encoding="utf-8") as fp:
            fp.write("\n".join(LOG_LINES) + "\n")
    except Exception:
        pass


# ==============================================================================
# 1. 基础工具函数
# ==============================================================================
def clear_current_scene():
    """清理旧场景数据与旧 VSE 场景（不恢复出厂设置）。"""
    # 确保当前激活主场景不是 VSE_Master_Edit
    if bpy.context.scene.name == "VSE_Master_Edit":
        other = next((s for s in bpy.data.scenes if s.name != "VSE_Master_Edit"), None)
        if other is not None:
            bpy.context.window.scene = other

    # 删除旧 VSE_Master_Edit 场景
    vse_sc = bpy.data.scenes.get("VSE_Master_Edit")
    if vse_sc is not None and len(bpy.data.scenes) > 1:
        bpy.data.scenes.remove(vse_sc)

    scene = bpy.context.scene
    scene.timeline_markers.clear()

    if scene.sequence_editor is not None:
        strips = getattr(scene.sequence_editor, "strips", None)
        if strips is None:
            strips = getattr(scene.sequence_editor, "sequences", [])
        for s in list(strips):
            try:
                strips.remove(s)
            except Exception:
                pass

    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)

    for block_coll in (
        bpy.data.meshes,
        bpy.data.materials,
        bpy.data.lights,
        bpy.data.cameras,
        bpy.data.curves,
    ):
        for item in list(block_coll):
            if item.users == 0:
                try:
                    block_coll.remove(item)
                except Exception:
                    pass


def make_collection(name, parent=None):
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    CREATED_OBJECTS.append(obj)
    return obj


def set_smooth(obj, smooth=True):
    if obj.type == "MESH" and obj.data and len(obj.data.polygons) > 0:
        obj.data.polygons.foreach_set("use_smooth", [smooth] * len(obj.data.polygons))
        obj.data.update()


def set_bsdf(bsdf, name, value):
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = value


def make_material(
    name,
    color=(0.8, 0.8, 0.8, 1.0),
    roughness=0.5,
    metallic=0.0,
    specular=0.5,
    coat=0.0,
    emission=None,
    emission_strength=0.0,
    alpha=1.0,
    noise_scale=0.0,
    bump_strength=0.0,
):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (400, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100, 0)

    set_bsdf(bsdf, "Base Color", color)
    set_bsdf(bsdf, "Roughness", roughness)
    set_bsdf(bsdf, "Metallic", metallic)
    set_bsdf(bsdf, "Specular IOR Level", specular)
    set_bsdf(bsdf, "Coat Weight", coat)
    set_bsdf(bsdf, "Alpha", alpha)

    if emission is not None and emission_strength > 0.0:
        set_bsdf(bsdf, "Emission Color", emission)
        set_bsdf(bsdf, "Emission Strength", emission_strength)

    if noise_scale > 0.0 and bump_strength > 0.0:
        tex = nodes.new("ShaderNodeTexNoise")
        tex.location = (-320, -160)
        tex.inputs["Scale"].default_value = noise_scale
        tex.inputs["Detail"].default_value = 6.0
        bump = nodes.new("ShaderNodeBump")
        bump.location = (-120, -160)
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.01
        links.new(tex.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if alpha < 1.0 and hasattr(mat, "blend_method"):
        try:
            mat.blend_method = "BLEND"
        except Exception:
            pass
    return mat


def make_box(name, size, location, col, mat=None, bevel=0.0, segments=2, rotation=(0, 0, 0), parent=None):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel,
            segments=segments,
            affect="EDGES",
            clamp_overlap=True,
        )
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    if mat is not None:
        obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    set_smooth(obj, bevel > 0.0)
    return link_obj(obj, col)


def make_cylinder(
    name,
    radius,
    depth,
    location,
    col,
    mat=None,
    vertices=24,
    rotation=(0, 0, 0),
    parent=None,
    radius2=None,
    smooth=True,
):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    r2 = radius if radius2 is None else radius2
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=vertices,
        radius1=radius,
        radius2=r2,
        depth=depth,
    )
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    if mat is not None:
        obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    set_smooth(obj, smooth)
    return link_obj(obj, col)


def make_sphere(
    name,
    radius,
    location,
    col,
    mat=None,
    scale=(1.0, 1.0, 1.0),
    segments=24,
    ring_count=16,
    rotation=(0, 0, 0),
    parent=None,
):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=ring_count, radius=radius)
    bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    if mat is not None:
        obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    set_smooth(obj, True)
    return link_obj(obj, col)


def make_empty(name, location, col, parent=None, rotation=(0, 0, 0), display_size=0.15):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = display_size
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    if parent is not None:
        obj.parent = parent
    return link_obj(obj, col)


def make_torus(name, major_r, minor_r, location, col, mat=None, rotation=(0, 0, 0), parent=None, maj_seg=28, min_seg=10):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    verts_grid = []
    for i in range(maj_seg):
        theta = 2.0 * math.pi * i / maj_seg
        ct, st = math.cos(theta), math.sin(theta)
        ring = []
        for j in range(min_seg):
            phi = 2.0 * math.pi * j / min_seg
            cp, sp = math.cos(phi), math.sin(phi)
            x = (major_r + minor_r * cp) * ct
            y = (major_r + minor_r * cp) * st
            z = minor_r * sp
            ring.append(bm.verts.new((x, y, z)))
        verts_grid.append(ring)
    for i in range(maj_seg):
        ni = (i + 1) % maj_seg
        for j in range(min_seg):
            nj = (j + 1) % min_seg
            bm.faces.new((verts_grid[i][j], verts_grid[ni][j], verts_grid[ni][nj], verts_grid[i][nj]))
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    obj.rotation_euler = Euler(rotation, "XYZ")
    if mat is not None:
        obj.data.materials.append(mat)
    if parent is not None:
        obj.parent = parent
    set_smooth(obj, True)
    return link_obj(obj, col)


def kf_loc(obj, frame, loc):
    obj.location = Vector(loc)
    obj.keyframe_insert(data_path="location", frame=frame)


def kf_rot(obj, frame, rot_deg):
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)


def kf_scale(obj, frame, scale):
    obj.scale = Vector(scale)
    obj.keyframe_insert(data_path="scale", frame=frame)


# ==============================================================================
# 2. 渲染、色彩管理与合成器配置（含 #12 黑白定格效果）
# ==============================================================================
def configure_scene(scene):
    scene.render.fps = FPS
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.resolution_percentage = 100
    scene.render.use_sequencer = False
    scene.render.use_compositing = True
    if hasattr(scene, 'eevee') and hasattr(scene.eevee, 'taa_render_samples'):
        scene.eevee.taa_render_samples = 24

    engine_prop = scene.render.bl_rna.properties["engine"]
    valid_engines = {item.identifier for item in engine_prop.enum_items}
    for cand in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        if cand in valid_engines:
            scene.render.engine = cand
            break

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        try:
            scene.view_settings.view_transform = "Filmic"
        except Exception:
            pass
    scene.view_settings.exposure = 0.20

    if scene.world is None:
        scene.world = bpy.data.worlds.new("WarmLivingRoomWorld")
    scene.world.use_nodes = True
    nt = scene.world.node_tree
    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    if bg is not None:
        bg.inputs[0].default_value = (0.95, 0.88, 0.78, 1.0)
        bg.inputs[1].default_value = 0.30


def setup_bw_freeze_compositor(bw_start_frame):
    scene = bpy.context.scene
    try:
        nt = None
        if hasattr(scene, "compositing_node_group"):
            if scene.compositing_node_group is None:
                nt = bpy.data.node_groups.new("ShortDrama_Comp", "CompositorNodeTree")
                scene.compositing_node_group = nt
            else:
                nt = scene.compositing_node_group
        else:
            scene.use_nodes = True
            nt = scene.node_tree

        if nt is None:
            return

        nodes = nt.nodes
        links = nt.links
        nodes.clear()

        rl = nodes.new("CompositorNodeRLayers")
        rl.location = (-300, 0)
        hsv = nodes.new("CompositorNodeHueSat")
        hsv.location = (0, 0)

        comp = None
        for out_type in ("CompositorNodeComposite", "NodeGroupOutput"):
            try:
                comp = nodes.new(out_type)
                break
            except Exception:
                continue
        if comp is None:
            return
        comp.location = (300, 0)

        links.new(rl.outputs[0], hsv.inputs["Image"])
        links.new(hsv.outputs["Image"], comp.inputs[0])

        sat_input = hsv.inputs["Saturation"]
        sat_input.default_value = 1.0
        sat_input.keyframe_insert("default_value", frame=1)
        sat_input.keyframe_insert("default_value", frame=max(1, bw_start_frame - 1))
        sat_input.default_value = 0.0
        sat_input.keyframe_insert("default_value", frame=bw_start_frame)
    except Exception as exc:
        log(f"[Compositor] 跳过黑白节点自动配置：{exc}")


# ==============================================================================
# 3. 场景搭建（相机朝 -Y：+X 为画面左侧，-X 为画面右侧）
# ==============================================================================
def build_living_room(col):
    mats = {
        "wall": make_material("Mat_Wall_CreamBeige", (0.78, 0.72, 0.63, 1.0), roughness=0.85, noise_scale=35.0, bump_strength=0.03),
        "baseboard": make_material("Mat_Baseboard_White", (0.86, 0.84, 0.80, 1.0), roughness=0.45),
        "floor": make_material("Mat_Floor_WarmOak", (0.42, 0.28, 0.16, 1.0), roughness=0.38, noise_scale=18.0, bump_strength=0.05),
        "rug": make_material("Mat_Rug_WovenBeige", (0.64, 0.56, 0.45, 1.0), roughness=0.95, noise_scale=90.0, bump_strength=0.14),
        "sofa": make_material("Mat_Sofa_LightGreyFabric", (0.58, 0.56, 0.53, 1.0), roughness=0.90, noise_scale=75.0, bump_strength=0.09),
        "pillow_cream": make_material("Mat_Pillow_Cream", (0.76, 0.69, 0.58, 1.0), roughness=0.88, noise_scale=60.0, bump_strength=0.07),
        "pillow_camel": make_material("Mat_Pillow_Camel", (0.62, 0.45, 0.28, 1.0), roughness=0.88, noise_scale=60.0, bump_strength=0.07),
        "oak": make_material("Mat_Oak_Table", (0.52, 0.35, 0.20, 1.0), roughness=0.35, noise_scale=24.0, bump_strength=0.04),
        "curtain_sheer": make_material("Mat_Curtain_Sheer", (0.94, 0.92, 0.88, 1.0), roughness=0.9, alpha=0.65),
        "curtain_drape": make_material("Mat_Curtain_Khaki", (0.56, 0.47, 0.38, 1.0), roughness=0.9, noise_scale=50.0, bump_strength=0.08),
        "ac_white": make_material("Mat_AC_WhitePlastic", (0.90, 0.90, 0.88, 1.0), roughness=0.25, coat=0.3),
        "ac_vent": make_material("Mat_AC_DarkVent", (0.12, 0.12, 0.13, 1.0), roughness=0.5),
        "lamp_shade": make_material(
            "Mat_Lamp_LinenShade",
            (0.92, 0.85, 0.72, 1.0),
            roughness=0.85,
            emission=(1.0, 0.82, 0.52, 1.0),
            emission_strength=1.8,
        ),
        "frame_wood": make_material("Mat_ArtFrame_Wood", (0.46, 0.31, 0.18, 1.0), roughness=0.4),
        "art_canvas": make_material("Mat_Art_Canvas", (0.85, 0.82, 0.76, 1.0), roughness=0.8),
        "art_ink": make_material("Mat_Art_Landscape", (0.48, 0.46, 0.40, 1.0), roughness=0.85),
        "ceramic": make_material("Mat_Ceramic_Cup", (0.88, 0.85, 0.80, 1.0), roughness=0.18, coat=0.4),
        "pot": make_material("Mat_PlantPot", (0.78, 0.75, 0.70, 1.0), roughness=0.7),
        "leaf": make_material("Mat_PlantLeaf", (0.14, 0.34, 0.15, 1.0), roughness=0.45),
        "win_frame": make_material("Mat_WindowFrame", (0.88, 0.87, 0.85, 1.0), roughness=0.35),
    }

    make_box("Room_Floor", (6.2, 5.2, 0.08), (0.0, 0.8, -0.04), col, mats["floor"])
    make_box("Room_Rug", (3.2, 2.3, 0.016), (0.0, 0.95, 0.008), col, mats["rug"], bevel=0.006, segments=2)

    make_box("Room_Wall_Back", (6.2, 0.16, 3.0), (0.0, -0.73, 1.5), col, mats["wall"])
    make_box("Room_Baseboard_Back", (6.0, 0.025, 0.10), (0.0, -0.64, 0.05), col, mats["baseboard"])
    # 画面右侧实墙 (-X)
    make_box("Room_Wall_Right", (0.16, 5.2, 3.0), (-2.65, 0.8, 1.5), col, mats["wall"])
    make_box("Room_Ceiling", (6.2, 5.2, 0.12), (0.0, 0.8, 3.06), col, mats["wall"])

    # 画面左侧落地窗 (+X)
    make_box("Room_Wall_LeftBack", (0.16, 0.85, 3.0), (2.45, -0.30, 1.5), col, mats["wall"])
    make_box("Room_Wall_LeftFront", (0.16, 1.25, 3.0), (2.45, 2.85, 1.5), col, mats["wall"])
    make_box("Room_Window_TopHeader", (0.18, 2.2, 0.45), (2.45, 1.15, 2.78), col, mats["wall"])
    make_box("Room_Window_FrameL", (0.08, 0.06, 2.55), (2.42, 0.14, 1.28), col, mats["win_frame"])
    make_box("Room_Window_FrameR", (0.08, 0.06, 2.55), (2.42, 2.18, 1.28), col, mats["win_frame"])
    make_box("Room_Window_Mullion", (0.06, 0.05, 2.55), (2.42, 1.16, 1.28), col, mats["win_frame"])

    # 画面左侧窗帘 (+X)
    for i in range(6):
        y_pos = -0.52 + i * 0.14
        make_cylinder(
            f"Curtain_Drape_{i+1}",
            radius=0.075,
            depth=2.72,
            location=(2.22 - (i % 2) * 0.025, y_pos, 1.38),
            col=col,
            mat=mats["curtain_drape"],
            vertices=16,
        )
    for i in range(5):
        y_pos = 0.25 + i * 0.16
        make_cylinder(
            f"Curtain_Sheer_{i+1}",
            radius=0.055,
            depth=2.68,
            location=(2.30 - (i % 2) * 0.02, y_pos, 1.36),
            col=col,
            mat=mats["curtain_sheer"],
            vertices=14,
        )

    # 浅灰色三人布艺沙发
    sofa_root = make_empty("Sofa_Root", (0.0, 0.0, 0.0), col)
    make_box("Sofa_Base", (2.28, 0.90, 0.20), (0.0, 0.02, 0.20), col, mats["sofa"], bevel=0.03, parent=sofa_root)
    for idx, (lx, ly) in enumerate([(-1.02, -0.34), (1.02, -0.34), (-1.02, 0.38), (1.02, 0.38)], 1):
        make_cylinder(f"Sofa_Leg_{idx}", 0.028, 0.11, (lx, ly, 0.055), col, mats["oak"], vertices=12, parent=sofa_root)
    for idx, cx in enumerate([-0.68, 0.0, 0.68], 1):
        make_box(
            f"Sofa_SeatCushion_{idx}",
            (0.67, 0.78, 0.17),
            (cx, 0.08, 0.375),
            col,
            mats["sofa"],
            bevel=0.055,
            segments=3,
            parent=sofa_root,
        )
    make_box("Sofa_BackFrame", (2.28, 0.18, 0.72), (0.0, -0.36, 0.56), col, mats["sofa"], bevel=0.04, parent=sofa_root)
    for idx, cx in enumerate([-0.68, 0.0, 0.68], 1):
        make_box(
            f"Sofa_BackCushion_{idx}",
            (0.67, 0.22, 0.44),
            (cx, -0.22, 0.67),
            col,
            mats["sofa"],
            bevel=0.065,
            segments=3,
            rotation=(math.radians(-10), 0, 0),
            parent=sofa_root,
        )
    make_box("Sofa_Arm_Left", (0.18, 0.88, 0.52), (1.12, 0.02, 0.46), col, mats["sofa"], bevel=0.05, segments=3, parent=sofa_root)
    make_box("Sofa_Arm_Right", (0.18, 0.88, 0.52), (-1.12, 0.02, 0.46), col, mats["sofa"], bevel=0.05, segments=3, parent=sofa_root)
    make_box(
        "Sofa_Pillow_Left",
        (0.38, 0.15, 0.38),
        (0.92, -0.05, 0.62),
        col,
        mats["pillow_cream"],
        bevel=0.065,
        segments=3,
        rotation=(math.radians(-14), math.radians(-8), math.radians(-24)),
        parent=sofa_root,
    )
    make_box(
        "Sofa_Pillow_Right",
        (0.38, 0.15, 0.38),
        (-0.92, -0.05, 0.62),
        col,
        mats["pillow_camel"],
        bevel=0.065,
        segments=3,
        rotation=(math.radians(-14), math.radians(8), math.radians(26)),
        parent=sofa_root,
    )

    # 原木茶几
    table_root = make_empty("CoffeeTable_Root", (0.0, 1.12, 0.0), col)
    make_box("CoffeeTable_Top", (1.26, 0.62, 0.042), (0.0, 0.0, 0.42), col, mats["oak"], bevel=0.01, parent=table_root)
    for idx, (tx, ty) in enumerate([(-0.54, -0.24), (0.54, -0.24), (-0.54, 0.24), (0.54, 0.24)], 1):
        make_cylinder(f"CoffeeTable_Leg_{idx}", 0.024, 0.40, (tx, ty, 0.20), col, mats["oak"], vertices=14, parent=table_root)
    make_box("Table_TissueBox", (0.20, 0.11, 0.085), (-0.05, 0.04, 0.483), col, mats["pillow_cream"], bevel=0.01, parent=table_root)
    make_cylinder("Table_Mug", 0.04, 0.09, (0.34, -0.08, 0.486), col, mats["ceramic"], vertices=20, parent=table_root)

    # 画面左侧角落亚麻落地灯 (+X)
    lamp_root = make_empty("FloorLamp_Root", (1.42, -0.32, 0.0), col)
    make_cylinder("FloorLamp_Base", 0.16, 0.025, (0.0, 0.0, 0.0125), col, mats["oak"], vertices=24, parent=lamp_root)
    make_cylinder("FloorLamp_Pole", 0.015, 1.48, (0.0, 0.0, 0.74), col, mats["oak"], vertices=16, parent=lamp_root)
    make_cylinder(
        "FloorLamp_Shade",
        radius=0.22,
        radius2=0.16,
        depth=0.30,
        location=(0.0, 0.0, 1.54),
        col=col,
        mat=mats["lamp_shade"],
        vertices=28,
        parent=lamp_root,
    )

    # 画面左上方白色壁挂空调 (+X)
    ac_root = make_empty("Wall_AC_Root", (0.78, -0.54, 2.18), col)
    make_box("Wall_AC_Body", (0.94, 0.21, 0.29), (0.0, 0.0, 0.0), col, mats["ac_white"], bevel=0.035, segments=3, parent=ac_root)
    make_box("Wall_AC_Vent", (0.80, 0.03, 0.045), (0.0, 0.10, -0.095), col, mats["ac_vent"], bevel=0.006, parent=ac_root)

    # 画面右侧极简木框画 (-X)
    art_root = make_empty("Wall_Art_Root", (-0.92, -0.62, 1.68), col)
    make_box("Wall_Art_Frame", (0.76, 0.035, 0.58), (0.0, 0.0, 0.0), col, mats["frame_wood"], bevel=0.005, parent=art_root)
    make_box("Wall_Art_Canvas", (0.68, 0.02, 0.50), (0.0, 0.012, 0.0), col, mats["art_canvas"], parent=art_root)
    make_box("Wall_Art_Horizon", (0.56, 0.008, 0.14), (0.0, 0.023, -0.05), col, mats["art_ink"], parent=art_root)

    # 画面左侧窗边绿植 (+X)
    plant_root = make_empty("Corner_Plant_Root", (1.92, 0.45, 0.0), col)
    make_cylinder("Plant_Pot", 0.14, 0.28, (0.0, 0.0, 0.14), col, mats["pot"], radius2=0.17, vertices=20, parent=plant_root)
    for i in range(7):
        ang = i * (2.0 * math.pi / 7.0)
        make_sphere(
            f"Plant_Leaf_{i+1}",
            radius=0.12,
            location=(math.cos(ang) * 0.16, math.sin(ang) * 0.16, 0.45 + (i % 3) * 0.10),
            col=col,
            mat=mats["leaf"],
            scale=(1.3, 0.75, 0.25),
            rotation=(math.radians(25), math.radians(-18), ang),
            parent=plant_root,
        )

    return mats


# ==============================================================================
# 4. 灯光布置（左侧 +X 窗外暖阳照入）
# ==============================================================================
def build_lighting(col):
    win_data = bpy.data.lights.new("Light_Window_Key", type="AREA")
    win_data.energy = 280.0
    win_data.color = (1.0, 0.90, 0.76)
    win_data.shape = "RECTANGLE"
    win_data.size = 1.8
    win_data.size_y = 2.2
    win_obj = bpy.data.objects.new("Light_Window_Key", win_data)
    win_obj.location = (2.15, 0.95, 1.65)
    win_obj.rotation_euler = Euler((math.radians(72), math.radians(-10), math.radians(62)), "XYZ")
    link_obj(win_obj, col)

    sun_data = bpy.data.lights.new("Light_Afternoon_Sun", type="SUN")
    sun_data.energy = 1.8
    sun_data.color = (1.0, 0.88, 0.72)
    sun_data.angle = math.radians(4.5)
    sun_obj = bpy.data.objects.new("Light_Afternoon_Sun", sun_data)
    sun_obj.location = (3.0, 1.5, 3.0)
    sun_obj.rotation_euler = Euler((math.radians(52), math.radians(-18), math.radians(58)), "XYZ")
    link_obj(sun_obj, col)

    fill_data = bpy.data.lights.new("Light_Room_Fill", type="AREA")
    fill_data.energy = 85.0
    fill_data.color = (0.96, 0.94, 0.92)
    fill_data.size = 2.0
    fill_obj = bpy.data.objects.new("Light_Room_Fill", fill_data)
    fill_obj.location = (-1.8, 2.2, 2.0)
    fill_obj.rotation_euler = Euler((math.radians(65), 0.0, math.radians(-38)), "XYZ")
    link_obj(fill_obj, col)

    lamp_data = bpy.data.lights.new("Light_FloorLamp_Warm", type="POINT")
    lamp_data.energy = 45.0
    lamp_data.color = (1.0, 0.78, 0.48)
    lamp_data.shadow_soft_size = 0.22
    lamp_obj = bpy.data.objects.new("Light_FloorLamp_Warm", lamp_data)
    lamp_obj.location = (1.42, -0.32, 1.50)
    link_obj(lamp_obj, col)


# ==============================================================================
# 5. 风格化 3D 角色（男主在画面左侧 +0.34，女主在画面右侧 -0.34）
# ==============================================================================
def build_character(name_prefix, seat_x, is_girl, col):
    skin = make_material(
        f"Mat_{name_prefix}_Skin",
        (0.88, 0.69, 0.56, 1.0) if not is_girl else (0.92, 0.74, 0.63, 1.0),
        roughness=0.52,
    )
    hair = make_material(f"Mat_{name_prefix}_Hair", (0.045, 0.035, 0.03, 1.0), roughness=0.45)
    eye_white = make_material(f"Mat_{name_prefix}_EyeWhite", (0.95, 0.95, 0.95, 1.0), roughness=0.15)
    eye_iris = make_material(f"Mat_{name_prefix}_Iris", (0.04, 0.03, 0.025, 1.0), roughness=0.1, coat=0.8)
    lip = make_material(
        f"Mat_{name_prefix}_Lip",
        (0.68, 0.34, 0.30, 1.0) if not is_girl else (0.78, 0.28, 0.26, 1.0),
        roughness=0.4,
    )

    if is_girl:
        top_mat = make_material("Mat_Girl_KnitTop", (0.91, 0.87, 0.77, 1.0), roughness=0.88, noise_scale=85.0, bump_strength=0.10)
        pants_mat = make_material("Mat_Girl_Pants", (0.87, 0.83, 0.73, 1.0), roughness=0.85)
        gold_mat = make_material("Mat_Girl_GoldGlasses", (0.88, 0.72, 0.32, 1.0), roughness=0.18, metallic=0.95)
        torso_w, torso_h, head_r = 0.28, 0.40, 0.115
    else:
        top_mat = make_material("Mat_Boy_TShirt", (0.16, 0.17, 0.18, 1.0), roughness=0.82, noise_scale=70.0, bump_strength=0.05)
        pants_mat = make_material("Mat_Boy_Pants", (0.12, 0.13, 0.14, 1.0), roughness=0.85)
        gold_mat = None
        torso_w, torso_h, head_r = 0.35, 0.44, 0.122

    root = make_empty(f"{name_prefix}_Root", (seat_x, 0.04, 0.47), col, display_size=0.22)

    make_box(f"{name_prefix}_Pelvis", (torso_w * 0.96, 0.24, 0.14), (0.0, 0.0, 0.05), col, pants_mat, bevel=0.045, parent=root)
    leg_offset = 0.088 if not is_girl else 0.072
    for side, sx in [("L", -leg_offset), ("R", leg_offset)]:
        make_cylinder(
            f"{name_prefix}_Thigh_{side}",
            0.068 if not is_girl else 0.058,
            0.40,
            (sx, 0.20, 0.04),
            col,
            pants_mat,
            rotation=(math.radians(90), 0, math.radians(-4 if side == "L" else 4)),
            parent=root,
        )
        make_cylinder(
            f"{name_prefix}_Shin_{side}",
            0.052 if not is_girl else 0.044,
            0.40,
            (sx * 1.05, 0.39, -0.17),
            col,
            pants_mat,
            rotation=(math.radians(6), 0, 0),
            parent=root,
        )
        make_sphere(
            f"{name_prefix}_Foot_{side}",
            0.055,
            (sx * 1.05, 0.44, -0.37),
            col,
            pants_mat if not is_girl else top_mat,
            scale=(0.8, 1.5, 0.55),
            parent=root,
        )

    torso = make_empty(f"{name_prefix}_Torso_Ctrl", (0.0, 0.0, 0.11), col, parent=root, display_size=0.18)
    make_box(
        f"{name_prefix}_Torso_Mesh",
        (torso_w, 0.21, torso_h),
        (0.0, 0.0, torso_h * 0.5),
        col,
        top_mat,
        bevel=0.06,
        segments=3,
        parent=torso,
    )
    make_torus(
        f"{name_prefix}_Collar",
        0.072 if not is_girl else 0.064,
        0.016,
        (0.0, 0.01, torso_h + 0.005),
        col,
        top_mat,
        parent=torso,
    )
    make_cylinder(f"{name_prefix}_Neck", 0.044 if not is_girl else 0.036, 0.09, (0.0, 0.0, torso_h + 0.045), col, skin, parent=torso)

    head = make_empty(f"{name_prefix}_Head_Ctrl", (0.0, 0.01, torso_h + 0.115), col, parent=torso, display_size=0.14)
    make_sphere(f"{name_prefix}_Head_Mesh", head_r, (0.0, 0.0, 0.06), col, skin, scale=(0.92, 0.96, 1.08), parent=head)

    for side, ex in [("L", -head_r * 0.90), ("R", head_r * 0.90)]:
        make_sphere(f"{name_prefix}_Ear_{side}", 0.022, (ex, 0.0, 0.055), col, skin, scale=(0.45, 0.85, 1.1), parent=head)

    eye_x = 0.040 if not is_girl else 0.038
    eye_y = head_r * 0.88
    eye_z = 0.072
    brows = []
    for side, ex in [("L", -eye_x), ("R", eye_x)]:
        make_sphere(f"{name_prefix}_EyeWhite_{side}", 0.018, (ex, eye_y, eye_z), col, eye_white, scale=(1.0, 0.55, 0.9), parent=head)
        make_sphere(f"{name_prefix}_Pupil_{side}", 0.011, (ex, eye_y + 0.007, eye_z), col, eye_iris, scale=(1.0, 0.45, 1.0), parent=head)
        brow = make_box(
            f"{name_prefix}_Brow_{side}",
            (0.036, 0.012, 0.008),
            (ex, eye_y + 0.006, eye_z + 0.028),
            col,
            hair,
            bevel=0.002,
            parent=head,
        )
        brows.append(brow)

    make_sphere(f"{name_prefix}_Nose", 0.012, (0.0, eye_y + 0.015, 0.045), col, skin, scale=(0.8, 1.2, 0.9), parent=head)
    mouth = make_sphere(
        f"{name_prefix}_Mouth_Ctrl",
        0.020,
        (0.0, eye_y + 0.008, 0.012),
        col,
        lip,
        scale=(1.2, 0.45, 0.35),
        parent=head,
    )

    if is_girl:
        make_sphere("Girl_Hair_Cap", head_r * 1.04, (0.0, -0.014, 0.072), col, hair, scale=(0.96, 1.0, 1.04), parent=head)
        make_sphere("Girl_Hair_HighBun", 0.062, (0.0, -0.028, 0.215), col, hair, scale=(1.02, 1.02, 0.88), parent=head)
        for i, bx in enumerate([-0.045, -0.018, 0.012, 0.042], 1):
            make_sphere(
                f"Girl_Bangs_{i}",
                0.028,
                (bx, head_r * 0.72, 0.125),
                col,
                hair,
                scale=(0.85, 0.55, 1.35),
                rotation=(math.radians(18), 0, math.radians(-bx * 180)),
                parent=head,
            )
        for side, gx in [("L", -eye_x), ("R", eye_x)]:
            make_torus(
                f"Girl_Glasses_Rim_{side}",
                0.028,
                0.0022,
                (gx, eye_y + 0.020, eye_z),
                col,
                gold_mat,
                rotation=(math.radians(90), 0, 0),
                parent=head,
            )
        make_box("Girl_Glasses_Bridge", (0.022, 0.003, 0.003), (0.0, eye_y + 0.020, eye_z + 0.005), col, gold_mat, parent=head)
    else:
        make_sphere("Boy_Hair_Cap", head_r * 1.05, (0.0, -0.014, 0.078), col, hair, scale=(0.98, 1.02, 1.02), parent=head)
        tufts = [
            (-0.055, 0.065, 0.145, (1.1, 0.8, 0.7)),
            (-0.015, 0.078, 0.155, (1.2, 0.85, 0.75)),
            (0.028, 0.074, 0.152, (1.1, 0.85, 0.72)),
            (0.062, 0.058, 0.138, (1.0, 0.8, 0.68)),
            (0.0, 0.020, 0.182, (1.4, 1.1, 0.65)),
        ]
        for idx, (tx, ty, tz, sc) in enumerate(tufts, 1):
            make_sphere(f"Boy_Hair_Tuft_{idx}", 0.036, (tx, ty, tz), col, hair, scale=sc, parent=head)

    arm_ctrls = {}
    shoulder_x = torso_w * 0.56
    shoulder_z = torso_h - 0.05
    for side, sx in [("L", -shoulder_x), ("R", shoulder_x)]:
        arm_ctrl = make_empty(f"{name_prefix}_Arm_{side}_Ctrl", (sx, 0.0, shoulder_z), col, parent=torso, display_size=0.10)
        if is_girl:
            make_cylinder(f"{name_prefix}_UpperArm_{side}", 0.042, 0.24, (0.0, 0.05, -0.10), col, top_mat, rotation=(math.radians(24), 0, 0), parent=arm_ctrl)
            make_cylinder(f"{name_prefix}_ForeArm_{side}", 0.036, 0.22, (0.0, 0.18, -0.18), col, top_mat, rotation=(math.radians(78), 0, 0), parent=arm_ctrl)
        else:
            make_cylinder(f"{name_prefix}_Sleeve_{side}", 0.054, 0.17, (0.0, 0.03, -0.07), col, top_mat, rotation=(math.radians(22), 0, 0), parent=arm_ctrl)
            make_cylinder(f"{name_prefix}_ForeArm_{side}", 0.038, 0.24, (0.0, 0.16, -0.17), col, skin, rotation=(math.radians(74), 0, 0), parent=arm_ctrl)

        hand = make_sphere(f"{name_prefix}_Hand_{side}", 0.038, (0.0, 0.29, -0.19), col, skin, scale=(0.85, 1.15, 0.65), parent=arm_ctrl)
        arm_ctrls[side] = arm_ctrl
        arm_ctrls[f"Hand_{side}"] = hand

    return {
        "root": root,
        "torso": torso,
        "head": head,
        "mouth": mouth,
        "brows": brows,
        "arm_L": arm_ctrls["L"],
        "arm_R": arm_ctrls["R"],
    }


# ==============================================================================
# 6. 核心道具（手机在男主 +X 侧，红袋薯片在女主 -X 侧）
# ==============================================================================
def build_props(col):
    phone_body_mat = make_material("Mat_Phone_BlackBody", (0.03, 0.03, 0.035, 1.0), roughness=0.22, metallic=0.6)
    phone_screen_mat = make_material(
        "Mat_Phone_Screen",
        (0.85, 0.90, 0.98, 1.0),
        roughness=0.08,
        emission=(0.70, 0.82, 1.0, 1.0),
        emission_strength=1.4,
    )
    chips_bag_mat = make_material("Mat_Chips_CrimsonFoil", (0.78, 0.035, 0.035, 1.0), roughness=0.20, metallic=0.65, coat=0.5)
    chips_gold_mat = make_material("Mat_Chips_Golden", (0.92, 0.68, 0.16, 1.0), roughness=0.65)
    tomato_mat = make_material("Mat_Chips_TomatoIcon", (0.95, 0.16, 0.08, 1.0), roughness=0.3)

    phone = make_empty("Prop_Phone_Ctrl", (0.34, 0.36, 0.72), col, display_size=0.10)
    make_box("Prop_Phone_Body", (0.075, 0.009, 0.155), (0.0, 0.0, 0.0), col, phone_body_mat, bevel=0.004, parent=phone)
    make_box("Prop_Phone_Screen", (0.068, 0.002, 0.142), (0.0, -0.005, 0.0), col, phone_screen_mat, parent=phone)

    chips = make_empty("Prop_ChipsBag_Ctrl", (-0.34, 0.30, 0.62), col, display_size=0.12)
    make_box("Prop_Chips_Pouch", (0.18, 0.085, 0.24), (0.0, 0.0, 0.0), col, chips_bag_mat, bevel=0.028, segments=3, parent=chips)
    make_sphere("Prop_Chips_TomatoMark", 0.032, (0.0, 0.044, -0.02), col, tomato_mat, scale=(1.1, 0.25, 0.95), parent=chips)
    for i, (cx, cy, cz, rz) in enumerate([
        (-0.04, 0.00, 0.125, 18),
        (0.00, 0.01, 0.132, -12),
        (0.04, -0.01, 0.128, 28),
        (-0.02, -0.01, 0.135, -35),
        (0.02, 0.015, 0.130, 10),
    ], 1):
        make_sphere(
            f"Prop_ChipSlice_{i}",
            0.026,
            (cx, cy, cz),
            col,
            chips_gold_mat,
            scale=(1.2, 0.85, 0.18),
            rotation=(math.radians(25), math.radians(15), math.radians(rz)),
            parent=chips,
        )

    return {"phone": phone, "chips": chips}


# ==============================================================================
# 7. 三机位摄制组（修正左右与居中构图）
# ==============================================================================
def make_camera(name, location, target, lens, col):
    cam_data = bpy.data.cameras.new(name + "_Data")
    cam_data.lens = lens
    cam_data.sensor_width = 36.0
    cam_data.dof.use_dof = True
    cam_data.dof.focus_distance = (Vector(location) - Vector(target)).length
    cam_data.dof.aperture_fstop = 2.8

    cam_obj = bpy.data.objects.new(name, cam_data)
    cam_obj.location = Vector(location)
    direction = Vector(target) - Vector(location)
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return link_obj(cam_obj, col)


def build_cameras(col):
    # A 双人中景：男主在画面左 (~0.30)，女主在画面右 (~0.70)
    cam_a = make_camera("Cam_A_TwoShot", (-0.04, 2.78, 1.06), (0.00, 0.02, 0.92), lens=38.0, col=col)
    # B 女主特写（女主在 -0.34）：居中于 u ≈ 0.50
    cam_b = make_camera("Cam_B_GirlCU", (0.14, 1.54, 1.10), (-0.34, 0.04, 1.04), lens=64.0, col=col)
    # C 男主特写（男主在 +0.34）：居中于 u ≈ 0.50
    cam_c = make_camera("Cam_C_BoyCU", (-0.14, 1.54, 1.13), (0.34, 0.04, 1.08), lens=64.0, col=col)
    bpy.context.scene.camera = cam_a
    return {"Cam_A_TwoShot": cam_a, "Cam_B_GirlCU": cam_b, "Cam_C_BoyCU": cam_c}


# ==============================================================================
# 8. 12 镜表演动画与切镜 Marker
# ==============================================================================
def add_talk_mouth_keys(mouth_obj, f_start, f_end):
    f = f_start
    toggle = True
    while f < f_end - 2:
        kf_scale(mouth_obj, f, (1.25, 0.45, 0.95 if toggle else 0.35))
        toggle = not toggle
        f += 4
    kf_scale(mouth_obj, f_end, (1.2, 0.45, 0.35))


def animate_12_shots(boy, girl, props, cams):
    scene = bpy.context.scene
    shot_ranges = []
    cur_f = 1

    # 男主在 +X，向右看女主为 +Z 旋转；女主在 -X，向左看男主为 -Z 旋转
    kf_rot(boy["torso"], 1, (0, 0, 0))
    kf_rot(boy["head"], 1, (10, 0, 10))
    kf_rot(boy["arm_L"], 1, (10, 0, 14))
    kf_rot(boy["arm_R"], 1, (10, 0, -14))
    kf_scale(boy["mouth"], 1, (1.2, 0.45, 0.35))

    kf_rot(girl["torso"], 1, (0, 0, 0))
    kf_rot(girl["head"], 1, (4, 0, -12))
    kf_rot(girl["arm_L"], 1, (0, 0, 8))
    kf_rot(girl["arm_R"], 1, (0, 0, -8))
    kf_scale(girl["mouth"], 1, (1.2, 0.45, 0.35))

    kf_loc(props["phone"], 1, (0.34, 0.36, 0.72))
    kf_rot(props["phone"], 1, (22, 0, 0))
    kf_loc(props["chips"], 1, (-0.34, 0.30, 0.62))
    kf_rot(props["chips"], 1, (-12, 0, 8))

    bw_freeze_frame = 1

    for shot in SHOTS:
        n_frames = max(12, int(round(shot["dur_s"] * FPS)))
        f0 = cur_f
        f1 = cur_f + n_frames - 1
        sid = shot["id"]
        shot_ranges.append((shot, f0, f1))

        marker = scene.timeline_markers.new(f"Shot_{sid}_{shot['cam']}", frame=f0)
        marker.camera = cams[shot["cam"]]

        for st, ed, spk, _ in shot["subtitles"]:
            sf0 = f0 + int(round(st * n_frames))
            sf1 = f0 + int(round(ed * n_frames))
            if spk == "boy":
                add_talk_mouth_keys(boy["mouth"], sf0, sf1)
            elif spk == "girl":
                add_talk_mouth_keys(girl["mouth"], sf0, sf1)

        if sid == "01":
            kf_rot(boy["head"], f0, (16, 0, 0))
            kf_rot(boy["head"], f0 + 30, (2, 0, 26))
            kf_rot(girl["head"], f0, (8, 0, -8))
            kf_rot(girl["head"], f0 + int(n_frames * 0.76), (0, 0, -24))

        elif sid == "02":
            kf_rot(boy["torso"], f0, (6, 0, 8))
            kf_rot(boy["arm_L"], f0 + 10, (32, 0, 22))
            kf_rot(boy["arm_L"], f0 + 70, (14, 0, 14))
            g_mid = f0 + int(n_frames * 0.62)
            kf_rot(girl["head"], g_mid, (0, 0, -30))
            kf_rot(girl["head"], g_mid + 10, (0, 0, -16))
            kf_rot(girl["head"], g_mid + 20, (0, 0, -34))

        elif sid == "03":
            kf_rot(girl["torso"], f0, (0, 0, -4))
            kf_rot(girl["head"], f0, (-6, 0, -20))
            kf_rot(girl["head"], f1, (-8, 0, -20))

        elif sid == "04":
            kf_rot(boy["torso"], f0, (-6, 0, 4))
            kf_rot(boy["head"], f0, (-4, 0, 18))
            kf_scale(boy["mouth"], f0 + 4, (1.15, 0.5, 1.65))
            kf_scale(boy["mouth"], f1, (1.15, 0.5, 1.65))
            for b in boy["brows"]:
                kf_loc(b, f0, (b.location.x, b.location.y, 0.100))
                kf_loc(b, f0 + 5, (b.location.x, b.location.y, 0.114))
            kf_loc(props["phone"], f0 + 6, (0.34, 0.36, 0.72))
            kf_loc(props["phone"], f0 + 16, (0.48, 0.14, 0.475))
            kf_rot(props["phone"], f0 + 16, (90, 0, -28))

        elif sid == "05":
            for b in boy["brows"]:
                kf_loc(b, f0, (b.location.x, b.location.y, 0.100))
            kf_rot(boy["torso"], f0, (-14, 0, 6))
            kf_rot(boy["head"], f0, (-18, 0, 14))
            kf_rot(boy["arm_L"], f0 + 12, (34, 0, 30))
            kf_rot(boy["arm_R"], f0 + 12, (38, 0, -32))
            kf_rot(boy["torso"], f1 - 15, (6, 0, 10))
            kf_rot(boy["head"], f1 - 15, (0, 0, 26))
            kf_loc(props["chips"], f0, (-0.28, 1.05, 0.56))
            kf_rot(props["chips"], f0, (0, 0, -15))

        elif sid == "06":
            kf_loc(props["chips"], f0, (-0.34, 0.30, 0.62))
            kf_rot(props["chips"], f0, (-12, 0, 8))
            kf_rot(girl["torso"], f0, (6, 0, -12))
            kf_rot(girl["head"], f0, (-4, 0, -30))
            b_mid = f0 + int(n_frames * 0.46)
            kf_rot(boy["torso"], b_mid, (0, 0, 6))
            kf_rot(boy["arm_L"], b_mid + 6, (18, 0, 22))
            kf_rot(boy["arm_R"], b_mid + 6, (18, 0, -22))

        elif sid == "07":
            kf_loc(cams["Cam_A_TwoShot"], f0 - 1, (-0.04, 2.78, 1.06))
            kf_loc(cams["Cam_A_TwoShot"], f0, (-0.04, 3.05, 1.10))
            kf_loc(props["chips"], f0, (-0.28, 1.05, 0.56))
            kf_rot(boy["torso"], f0, (-8, 0, 4))
            kf_rot(boy["head"], f0, (0, 0, 24))
            for k in range(0, n_frames, 14):
                kf = f0 + k
                sway = 8 if (k // 14) % 2 == 0 else -8
                kf_rot(girl["torso"], kf, (8, sway, -10))
                kf_rot(girl["arm_L"], kf, (42, 0, -24 if sway > 0 else -12))
                kf_rot(girl["arm_R"], kf, (42, 0, 24 if sway > 0 else 12))

        elif sid == "08":
            kf_loc(cams["Cam_A_TwoShot"], f0, (-0.02, 2.25, 1.05))
            kf_rot(boy["torso"], f0, (-22, 0, 0))
            kf_rot(boy["head"], f0, (-10, 0, 8))
            kf_rot(boy["arm_L"], f0, (-10, 0, 8))
            kf_rot(boy["arm_R"], f0, (-10, 0, -8))
            kf_rot(girl["torso"], f0, (14, 0, -22))
            kf_rot(girl["head"], f0, (-4, 0, -32))
            kf_rot(girl["arm_L"], f0, (12, 0, 8))
            kf_rot(girl["arm_R"], f0, (12, 0, -8))

        elif sid == "09":
            kf_loc(cams["Cam_A_TwoShot"], f0, (-0.04, 2.78, 1.06))
            kf_rot(boy["torso"], f0, (-18, 0, 4))
            kf_rot(boy["arm_L"], f0 + 15, (28, 0, 20))
            kf_rot(boy["arm_L"], f0 + 45, (4, 0, 10))
            kf_rot(girl["torso"], f0, (0, 0, -12))
            kf_rot(girl["arm_L"], f0 + 20, (24, 0, -34))
            kf_rot(girl["arm_R"], f0 + 20, (24, 0, 34))
            kf_rot(girl["head"], f0 + int(n_frames * 0.56), (2, 0, -28))

        elif sid == "10":
            kf_loc(props["chips"], f0, (-0.34, 0.30, 0.62))
            kf_rot(boy["torso"], f0, (14, 0, 14))
            kf_rot(boy["head"], f0, (0, 0, 30))
            kf_rot(boy["arm_L"], f0 + 4, (45, 0, 28))
            kf_rot(boy["arm_R"], f0 + 4, (45, 0, -28))

            sw = f0 + int(round(2.45 * FPS))
            kf_rot(girl["arm_R"], sw, (36, 0, -22))
            kf_rot(girl["arm_L"], sw, (10, 0, 10))
            kf_rot(girl["head"], sw, (0, 0, -30))
            kf_rot(boy["torso"], sw + 24, (-4, 0, 10))

        elif sid == "11":
            kf_rot(girl["torso"], f0, (4, 0, -10))
            kf_rot(girl["head"], f0, (4, -4, -22))
            kf_rot(girl["arm_L"], f0, (10, 0, 8))
            kf_rot(girl["arm_R"], f0, (10, 0, -8))

        elif sid == "12":
            # 2.5s 快速推镜到男主脸部居中 + 1.5s 黑白定格
            bw_freeze_frame = f0 + int(round(2.50 * FPS))
            kf_rot(boy["torso"], f0, (-12, 0, 4))
            kf_rot(boy["head"], f0, (-4, 0, 16))
            kf_scale(boy["mouth"], f0, (1.1, 0.5, 1.35))
            kf_loc(cams["Cam_C_BoyCU"], f0, (-0.14, 1.54, 1.13))
            kf_loc(cams["Cam_C_BoyCU"], bw_freeze_frame, (0.04, 1.08, 1.12))
            kf_loc(cams["Cam_C_BoyCU"], f1, (0.04, 1.08, 1.12))

        cur_f = f1 + 1

    scene.frame_start = 1
    scene.frame_end = cur_f - 1
    scene.frame_current = 1
    return shot_ranges, bw_freeze_frame


# ==============================================================================
# 9. 本机音频自动探测与独立 VSE 成片场景（3D 画面 + 配音 + 中文字幕）
# ==============================================================================
def detect_audio_and_kf_dirs():
    candidates = []
    if PACK_DIR:
        candidates.append(PACK_DIR)
    repo_dir = globals().get("BLENDER_REPO_DIR") or ""
    home = os.path.expanduser("~")
    bases = [
        repo_dir,
        os.path.join(home, "Desktop"),
        os.path.join(home, "Downloads"),
        os.path.join(home, "Documents"),
        r"D:\ComfyUI\assets\tts_hybrid",
        r"D:\ComfyUI\assets",
        "D:\\",
        "C:\\",
    ]
    for b in bases:
        if not b or not os.path.isdir(b):
            continue
        candidates.append(b)
        candidates.append(os.path.join(b, "he_nvpengyou_liao_ai_blender_pack"))
        # 扫描 1 层子目录找 audio_wav 或直接包含 shot_01.wav 的目录
        try:
            for name in os.listdir(b):
                sub = os.path.join(b, name)
                if os.path.isdir(sub):
                    if os.path.isfile(os.path.join(sub, "shot_01.wav")) or os.path.isdir(os.path.join(sub, "audio_wav")):
                        candidates.append(sub)
        except Exception:
            pass

    audio_dir = ""
    kf_dir = ""
    for c in candidates:
        if not c:
            continue
        if os.path.isfile(os.path.join(c, "audio_wav", "shot_01.wav")):
            audio_dir = os.path.join(c, "audio_wav")
            if os.path.isdir(os.path.join(c, "keyframes")):
                kf_dir = os.path.join(c, "keyframes")
            break
        if os.path.isfile(os.path.join(c, "shot_01.wav")):
            audio_dir = c
            parent_kf = os.path.join(os.path.dirname(c), "keyframes")
            if os.path.isdir(parent_kf):
                kf_dir = parent_kf
            break
    return audio_dir, kf_dir


def load_cjk_font():
    font_paths = [
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        "/System/Library/Fonts/PingFang.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    ]
    for fp in font_paths:
        if os.path.isfile(fp):
            try:
                return bpy.data.fonts.load(fp, check_existing=True)
            except Exception:
                pass
    return None


def setup_vse_master_scene(main_scene, shot_ranges):
    """创建独立成片场景 VSE_Master_Edit：轨1=3D主场景，轨2=11条配音，轨3=参考首帧(隐藏)，轨4=18条字幕。"""
    vse_scene = bpy.data.scenes.new("VSE_Master_Edit")
    vse_scene.render.fps = FPS
    vse_scene.render.resolution_x = RES_X
    vse_scene.render.resolution_y = RES_Y
    vse_scene.render.resolution_percentage = 100
    vse_scene.render.use_sequencer = True
    vse_scene.frame_start = main_scene.frame_start
    vse_scene.frame_end = main_scene.frame_end

    # 预配成片 MP4 输出格式
    try:
        if hasattr(vse_scene.render.image_settings, "media_type"):
            vse_scene.render.image_settings.media_type = "VIDEO"
        vse_scene.render.image_settings.file_format = "FFMPEG"
        vse_scene.render.ffmpeg.format = "MPEG4"
        vse_scene.render.ffmpeg.codec = "H264"
        vse_scene.render.ffmpeg.constant_rate_factor = "HIGH"
        vse_scene.render.ffmpeg.audio_codec = "AAC"
    except Exception:
        pass

    se = vse_scene.sequence_editor_create()
    strips = getattr(se, "strips", None)
    if strips is None:
        strips = se.sequences

    # Channel 1：挂入 3D 主场景作为画面轨（显式指定 CAMERA 输入，跟随切镜 Marker 与合成器）
    try:
        sc_strip = strips.new_scene(name="3D_Main_Scene", scene=main_scene, channel=1, frame_start=1)
        if hasattr(sc_strip, "scene_input"):
            sc_strip.scene_input = "CAMERA"
        if hasattr(sc_strip, "use_sequence"):
            sc_strip.use_sequence = False
    except Exception as exc:
        log(f"[VSE] 主场景轨添加提示：{exc}")

    audio_dir, kf_dir = detect_audio_and_kf_dirs()
    cjk_font = load_cjk_font()
    loaded_audio = 0
    loaded_kfs = 0
    created_subs = 0

    for shot, f0, f1 in shot_ranges:
        sid = shot["id"]
        n_frames = f1 - f0 + 1

        if audio_dir and shot["wav"]:
            wav_path = os.path.join(audio_dir, shot["wav"])
            if os.path.isfile(wav_path):
                try:
                    snd = strips.new_sound(name=f"Audio_{sid}", filepath=wav_path, channel=2, frame_start=f0)
                    if shot["trim_s"] is not None:
                        snd.frame_final_duration = int(round(shot["trim_s"] * FPS))
                    loaded_audio += 1
                except Exception as exc:
                    log(f"[VSE] 音频加载失败 {wav_path}: {exc}")

        if kf_dir and shot["kf"]:
            kf_path = os.path.join(kf_dir, shot["kf"])
            if os.path.isfile(kf_path):
                try:
                    img = strips.new_image(name=f"RefKF_{sid}", filepath=kf_path, channel=3, frame_start=f0)
                    img.frame_final_duration = n_frames
                    img.mute = True
                    loaded_kfs += 1
                except Exception:
                    pass

        for idx, (st, ed, spk, text) in enumerate(shot["subtitles"], 1):
            if not text:
                continue
            sf0 = f0 + int(round(st * n_frames))
            sf1 = max(sf0 + 4, f0 + int(round(ed * n_frames)))
            sub_len = max(4, sf1 - sf0)
            try:
                # Blender 5.3.1 使用 length 参数；兼容旧版 frame_end
                try:
                    t = strips.new_effect(
                        name=f"Sub_{sid}_{idx}",
                        type="TEXT",
                        channel=4,
                        frame_start=sf0,
                        length=sub_len,
                    )
                except TypeError:
                    t = strips.new_effect(
                        name=f"Sub_{sid}_{idx}",
                        type="TEXT",
                        channel=4,
                        frame_start=sf0,
                        frame_end=sf1,
                    )
                t.text = text
                t.font_size = 52 if spk != "fx" else 62
                t.location = (0.5, 0.14 if spk != "fx" else 0.78)
                if hasattr(t, "wrap_width"):
                    t.wrap_width = 0.84
                if hasattr(t, "use_shadow"):
                    t.use_shadow = True
                if hasattr(t, "use_box"):
                    t.use_box = True
                    t.box_color = (0.05, 0.05, 0.05, 0.55)
                if spk == "boy":
                    t.color = (0.95, 0.98, 1.0, 1.0)
                elif spk == "girl":
                    t.color = (1.0, 0.95, 0.78, 1.0)
                else:
                    t.color = (1.0, 0.86, 0.18, 1.0)
                if cjk_font is not None and hasattr(t, "font"):
                    t.font = cjk_font
                created_subs += 1
            except Exception as exc:
                log(f"[VSE] 字幕创建失败 Sub_{sid}_{idx}: {exc}")

    return vse_scene, audio_dir, loaded_audio, loaded_kfs, created_subs


# ==============================================================================
# 9.5 自动构图体检与关键帧预览图渲染
# ==============================================================================
def audit_and_render_previews(shot_ranges, bw_freeze_frame, boy, girl, props, cams):
    scene = bpy.context.scene
    depsgraph = bpy.context.evaluated_depsgraph_get()

    shot_map = {s["id"]: (s, f0, f1) for s, f0, f1 in shot_ranges}
    checks = [
        ("01_shot01_camA", "01", shot_map["01"][1], "Cam_A_TwoShot"),
        ("02_shot03_camB", "03", (shot_map["03"][1] + shot_map["03"][2]) // 2, "Cam_B_GirlCU"),
        ("03_shot04_camC", "04", shot_map["04"][2] - 2, "Cam_C_BoyCU"),
        ("04_shot12_bw",   "12", shot_map["12"][2], "Cam_C_BoyCU"),
    ]

    feedback_dir = globals().get("BLENDER_FEEDBACK_DIR") or os.environ.get("BLENDER_FEEDBACK_DIR") or ""
    previews_dir = os.path.join(feedback_dir, "previews") if feedback_dir else ""
    if previews_dir:
        os.makedirs(previews_dir, exist_ok=True)

    orig_rx, orig_ry = scene.render.resolution_x, scene.render.resolution_y
    orig_pct = scene.render.resolution_percentage
    orig_fp = scene.render.filepath
    orig_cam = scene.camera
    orig_frame = scene.frame_current
    orig_samples = getattr(scene.eevee, "taa_render_samples", None) if hasattr(scene, "eevee") else None

    log("--- 构图坐标自检 (u∈[0,1] 左→右, v∈[0,1] 下→上) ---")
    rendered_files = []

    for label, sid, frame_num, cam_name in checks:
        cam_obj = cams[cam_name]
        scene.camera = cam_obj
        scene.frame_set(frame_num)
        depsgraph.update()

        points = {
            "BoyHead": boy["head"].matrix_world.translation + Vector((0, 0, 0.06)),
            "GirlHead": girl["head"].matrix_world.translation + Vector((0, 0, 0.06)),
            "Phone": props["phone"].matrix_world.translation,
            "Chips": props["chips"].matrix_world.translation,
        }
        parts = []
        for pname, pt in points.items():
            co = world_to_camera_view(scene, cam_obj, pt)
            in_view = (0.0 <= co.x <= 1.0) and (0.0 <= co.y <= 1.0) and (co.z > 0.0)
            mark = "IN" if in_view else "OUT"
            parts.append(f"{pname}=({co.x:.2f},{co.y:.2f},{mark})")
        log(f"  [{label} @ F{frame_num} | {cam_name}] " + " | ".join(parts))

        if previews_dir:
            try:
                scene.render.resolution_x = 360
                scene.render.resolution_y = 640
                scene.render.resolution_percentage = 100
                scene.render.image_settings.file_format = "PNG"
                if orig_samples is not None:
                    scene.eevee.taa_render_samples = 16
                out_path = os.path.join(previews_dir, f"{label}.png")
                scene.render.filepath = out_path
                bpy.ops.render.render(write_still=True)
                if os.path.isfile(out_path):
                    rendered_files.append(os.path.basename(out_path))
            except Exception as exc:
                log(f"  [Preview] 渲染 {label} 失败：{exc}")

    scene.render.resolution_x = orig_rx
    scene.render.resolution_y = orig_ry
    scene.render.resolution_percentage = orig_pct
    scene.render.filepath = orig_fp
    scene.camera = orig_cam
    scene.frame_set(orig_frame)
    if orig_samples is not None:
        scene.eevee.taa_render_samples = orig_samples

    return rendered_files


# ==============================================================================
# 10. 主入口
# ==============================================================================
def main():
    clear_current_scene()
    main_scene = bpy.context.scene
    configure_scene(main_scene)

    col_room = make_collection("01_Set_LivingRoom")
    col_lights = make_collection("02_Lighting")
    col_chars = make_collection("03_Characters")
    col_props = make_collection("04_Props")
    col_cams = make_collection("05_Cameras")

    build_living_room(col_room)
    build_lighting(col_lights)

    # 男主坐画面左侧 (+0.34)，女主坐画面右侧 (-0.34)
    boy = build_character("Boy", seat_x=0.34, is_girl=False, col=col_chars)
    girl = build_character("Girl", seat_x=-0.34, is_girl=True, col=col_chars)
    props = build_props(col_props)
    cams = build_cameras(col_cams)

    shot_ranges, bw_freeze_frame = animate_12_shots(boy, girl, props, cams)
    setup_bw_freeze_compositor(bw_freeze_frame)
    vse_scene, audio_dir, loaded_audio, loaded_kfs, created_subs = setup_vse_master_scene(main_scene, shot_ranges)
    rendered_previews = audit_and_render_previews(shot_ranges, bw_freeze_frame, boy, girl, props, cams)

    # 验证 VSE_Master_Edit 合成画面（3D + 黑白合成器 + 中文字幕）
    feedback_dir = globals().get("BLENDER_FEEDBACK_DIR") or os.environ.get("BLENDER_FEEDBACK_DIR") or ""
    previews_dir = os.path.join(feedback_dir, "previews") if feedback_dir else ""
    vse_preview_timing = []
    if previews_dir:
        os.makedirs(previews_dir, exist_ok=True)
        orig_win_scene = bpy.context.window.scene if bpy.context.window else main_scene
        try:
            if bpy.context.window:
                bpy.context.window.scene = vse_scene
            vse_orig_rx, vse_orig_ry = vse_scene.render.resolution_x, vse_scene.render.resolution_y
            vse_orig_media = getattr(vse_scene.render.image_settings, "media_type", None)
            vse_orig_fmt = vse_scene.render.image_settings.file_format
            vse_orig_fp = vse_scene.render.filepath
            vse_scene.render.resolution_x = 540
            vse_scene.render.resolution_y = 960
            if hasattr(vse_scene.render.image_settings, "media_type"):
                vse_scene.render.image_settings.media_type = "IMAGE"
            vse_scene.render.image_settings.file_format = "PNG"
            for label, fnum in [("05_vse_shot01_sub", 30), ("06_vse_shot12_bw_sub", main_scene.frame_end)]:
                t0 = time.time()
                vse_scene.frame_set(fnum)
                out_png = os.path.join(previews_dir, f"{label}.png")
                vse_scene.render.filepath = out_png
                bpy.ops.render.render(write_still=True, scene=vse_scene.name)
                dt = time.time() - t0
                if os.path.isfile(out_png):
                    rendered_previews.append(os.path.basename(out_png))
                    vse_preview_timing.append(f"{label}={dt:.2f}s")
            vse_scene.render.resolution_x = vse_orig_rx
            vse_scene.render.resolution_y = vse_orig_ry
            if vse_orig_media is not None and hasattr(vse_scene.render.image_settings, "media_type"):
                vse_scene.render.image_settings.media_type = vse_orig_media
            vse_scene.render.image_settings.file_format = vse_orig_fmt
            vse_scene.render.filepath = vse_orig_fp
        except Exception as exc:
            log(f"[VSE Preview] 合成帧验证异常：{exc}")
        finally:
            if bpy.context.window:
                bpy.context.window.scene = orig_win_scene

    # 保存工程文件并启动后台无头渲染导出完整 1080x1920 24fps MP4 成片
    repo_dir = globals().get("BLENDER_REPO_DIR") or os.path.expanduser("~")
    out_dir = os.path.join(repo_dir, "output")
    os.makedirs(out_dir, exist_ok=True)
    blend_path = os.path.join(out_dir, "he_nvpengyou_liao_ai.blend")
    mp4_base = os.path.join(out_dir, "he_nvpengyou_liao_ai_final.mp4")
    vse_scene.render.filepath = mp4_base
    vse_scene.render.use_file_extension = True

    blend_saved = False
    render_pid = None
    try:
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        blend_saved = os.path.isfile(blend_path)
    except Exception as exc:
        log(f"[Save] 保存 .blend 失败：{exc}")

    if blend_saved:
        status_path = os.path.join(out_dir, "render_status.txt")
        render_log = os.path.join(out_dir, "render_mp4.log")
        worker_path = os.path.join(out_dir, "render_worker.py")
        worker_code = f'''import os, time, glob, bpy
t0 = time.time()
status_path = {status_path!r}
out_dir = {out_dir!r}
target_mp4 = {mp4_base!r}
def write_status(txt):
    with open(status_path, "w", encoding="utf-8") as f:
        f.write(txt + chr(10))
try:
    write_status("RUNNING | start=" + time.strftime("%Y-%m-%d %H:%M:%S"))
    sc = bpy.data.scenes["VSE_Master_Edit"]
    sc.render.filepath = target_mp4
    if hasattr(sc.render.image_settings, "media_type"):
        sc.render.image_settings.media_type = "VIDEO"
    sc.render.image_settings.file_format = "FFMPEG"
    sc.render.ffmpeg.format = "MPEG4"
    sc.render.ffmpeg.codec = "H264"
    sc.render.ffmpeg.constant_rate_factor = "HIGH"
    sc.render.ffmpeg.audio_codec = "AAC"
    sc.render.ffmpeg.audio_bitrate = 192
    bpy.ops.render.render(animation=True, scene="VSE_Master_Edit")
    dt = time.time() - t0
    found = target_mp4 if os.path.isfile(target_mp4) else ""
    if not found:
        cands = sorted(glob.glob(os.path.join(out_dir, "*.mp4")), key=os.path.getmtime, reverse=True)
        if cands:
            found = cands[0]
    size_mb = (os.path.getsize(found) / (1024 * 1024)) if found and os.path.isfile(found) else 0.0
    write_status(f"DONE | file={{found}} | size_mb={{size_mb:.2f}} | elapsed_s={{dt:.1f}}")
except Exception as e:
    import traceback
    write_status("ERROR | " + repr(e) + chr(10) + traceback.format_exc())
'''
        try:
            with open(worker_path, "w", encoding="utf-8") as wf:
                wf.write(worker_code)
            creationflags = 0
            if os.name == "nt":
                creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) | getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
            log_fp = open(render_log, "w", encoding="utf-8")
            proc = subprocess.Popen(
                [bpy.app.binary_path, "-b", blend_path, "-P", worker_path],
                stdout=log_fp,
                stderr=subprocess.STDOUT,
                creationflags=creationflags,
            )
            render_pid = proc.pid
        except Exception as exc:
            log(f"[Render Worker] 启动后台渲染失败：{exc}")

    by_type = {}
    for obj in CREATED_OBJECTS:
        by_type[obj.type] = by_type.get(obj.type, 0) + 1

    log("=" * 68)
    log("《和女朋友聊AI》Blender 5.3.1 情景短剧工程（v3 含成片自动渲染）构建完成！")
    log(f"画幅与帧率：{RES_X}x{RES_Y} (9:16 竖屏) @ {FPS}fps")
    log(f"时间轴总长：Frame 1 ~ {main_scene.frame_end} ({main_scene.frame_end / FPS:.2f}s，共 {len(SHOTS)} 镜)")
    log(f"#12 黑白定格起始帧：Frame {bw_freeze_frame}")
    log(f"创建对象总计：{len(CREATED_OBJECTS)} 个 | 分类统计：{by_type}")
    log(f"集合结构：{[c.name for c in bpy.data.collections]}")
    log(f"场景列表：{[s.name for s in bpy.data.scenes]}")
    log(f"VSE_Master_Edit 状态：字幕条 {created_subs}/18 条 | 配音 {loaded_audio}/11 条 | 首帧参考 {loaded_kfs}/12 张")
    log(f"预览图回传：{rendered_previews} | VSE 耗时：{vse_preview_timing}")
    log(f"工程文件已保存：{blend_path if blend_saved else 'FAILED'}")
    log(f"后台 MP4 渲染已启动：PID={render_pid} | 目标输出：{mp4_base}")
    if audio_dir:
        log(f"已自动挂载本机音频目录：{audio_dir}")
    else:
        log("未探测到本机 audio_wav 目录（可将解压包放到桌面/下载目录或 D:\\ComfyUI\\assets\\tts_hybrid）。")
    log("=" * 68)


try:
    main()
except Exception as _exc:
    log("[FATAL ERROR] " + repr(_exc))
    log(_tb.format_exc())
    raise
finally:
    flush_script_log()

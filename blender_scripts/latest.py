"""
《和女朋友聊AI》12镜情景短剧 —— Blender 5.3.1 一体化场景、角色、三机位切镜与 VSE 音字工程脚本

功能亮点：
1. 高还原现代温馨客厅 3D 实景棚（浅米色墙面、橡木地板与地毯、左侧落地窗与双层窗帘、
   浅灰三人布艺沙发与抱枕、原木茶几与茶具、亚麻落地灯、极简挂画、壁挂空调、窗边绿植）。
2. 风格化 3D 双角色（男主深灰短袖无眼镜 + 女主米白针织高丸子头细金圆框眼镜），
   带层级控制器与完整 12 镜表演动画（头部转向、说话口型、举手机、吃薯片、震惊张嘴、
   拍手庆祝、抱胸补刀、瘫软石化等）+ 核心道具（发光手机、红袋番茄味薯片）。
3. 竖屏 9:16 (1080x1920, 24fps) 三机位摄制组（A 双人中景/全景、B 女主特写、C 男主特写），
   通过时间轴 Marker 自动切镜，完整覆盖 12 镜约 64.1 秒节奏（#02 依约定裁至 6.35s，
   #04 含 0.5s 死机定格，#12 含 2.5s 快速推镜 + 1.5s 黑白定格）。
4. 自动探测本地素材包目录（audio_wav/ 与 keyframes/），在 VSE 自动铺入 11 条干声配音、
   中文字幕条与花字（#04 CPU烧干了 / #12 黑白定格），以及可选隐藏参考首帧轨。

使用说明：
- 直接在 Blender 5.3.1 脚本编辑器运行即可生成完整 3D 工程。
- 如需自动挂载音频与首帧参考，请将下方 PACK_DIR 指向你解压后的素材包目录（包含 audio_wav/）。
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Euler

# ==============================================================================
# 0. 用户可配置路径（指向解压后的 he_nvpengyou_liao_ai_blender_pack 目录）
# ==============================================================================
PACK_DIR = ""  # 留空则自动尝试在脚本同级目录或常见路径查找

FPS = 24
RES_X = 1080
RES_Y = 1920

# 12 镜精确时间表（基于 audio_wav 实测时长，shot_02 按 README 裁至 6.35s）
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
        "dur_s": 1.990,  # 1.490s 音频 + 0.50s 死机定格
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
        "dur_s": 4.000,  # 2.50s 推镜 + 1.50s 黑白定格
        "wav": None,
        "trim_s": None,
        "kf": "kf_12.png",
        "subtitles": [
            (0.62, 1.00, "fx", "终究是我格局小了……这动物园是非进不可了吗？"),
        ],
    },
]

CREATED_OBJECTS = []


# ==============================================================================
# 1. 基础工具函数（Blender 5.3.1 安全兼容）
# ==============================================================================
def clear_current_scene():
    """清理当前场景中的旧对象、集合、标记与 VSE 轨道（不恢复出厂设置）。"""
    scene = bpy.context.scene

    # 移除时间轴标记
    scene.timeline_markers.clear()

    # 清理 VSE
    if scene.sequence_editor is not None:
        strips = getattr(scene.sequence_editor, "strips", None)
        if strips is None:
            strips = getattr(scene.sequence_editor, "sequences", [])
        for s in list(strips):
            try:
                strips.remove(s)
            except Exception:
                pass

    # 移除所有对象
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    # 移除自定义集合
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)

    # 清理孤立数据块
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

    if alpha < 1.0:
        if hasattr(mat, "blend_method"):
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
def configure_scene():
    scene = bpy.context.scene
    scene.render.fps = FPS
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.resolution_percentage = 100

    # 自动适配 Blender 5.3.1 可用引擎
    engine_prop = scene.render.bl_rna.properties["engine"]
    valid_engines = {item.identifier for item in engine_prop.enum_items}
    for cand in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "CYCLES"):
        if cand in valid_engines:
            scene.render.engine = cand
            break

    # 色彩管理（优先 AgX）
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        try:
            scene.view_settings.view_transform = "Filmic"
        except Exception:
            pass
    scene.view_settings.exposure = 0.15

    # 世界暖调室内环境光
    if scene.world is None:
        scene.world = bpy.data.worlds.new("WarmLivingRoomWorld")
    scene.world.use_nodes = True
    nt = scene.world.node_tree
    bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None)
    if bg is not None:
        bg.inputs[0].default_value = (0.95, 0.88, 0.78, 1.0)
        bg.inputs[1].default_value = 0.25


def setup_bw_freeze_compositor(bw_start_frame):
    """配置合成器 Hue/Saturation 节点，在 #12 黑白定格处瞬间降饱和度至 0。"""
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
        print(f"[Compositor] 跳过黑白节点自动配置（可手动在合成器添加 Hue/Saturation）：{exc}")


# ==============================================================================
# 3. 场景搭建：现代温馨客厅（对照 ref_sofa_landscape & ref_sofa_9x16）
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

    # 地面 & 地毯
    make_box("Room_Floor", (6.2, 5.2, 0.08), (0.0, 0.8, -0.04), col, mats["floor"])
    make_box("Room_Rug", (3.2, 2.3, 0.016), (0.0, 0.95, 0.008), col, mats["rug"], bevel=0.006, segments=2)

    # 后墙（Y = -0.65）、左窗墙（X = -2.45）、右墙（X = 2.65）、天花板
    make_box("Room_Wall_Back", (6.2, 0.16, 3.0), (0.0, -0.73, 1.5), col, mats["wall"])
    make_box("Room_Baseboard_Back", (6.0, 0.025, 0.10), (0.0, -0.64, 0.05), col, mats["baseboard"])
    make_box("Room_Wall_Right", (0.16, 5.2, 3.0), (2.65, 0.8, 1.5), col, mats["wall"])
    make_box("Room_Ceiling", (6.2, 5.2, 0.12), (0.0, 0.8, 3.06), col, mats["wall"])

    # 左侧落地窗结构（窗洞留空让自然光透入）
    make_box("Room_Wall_LeftBack", (0.16, 0.85, 3.0), (-2.45, -0.30, 1.5), col, mats["wall"])
    make_box("Room_Wall_LeftFront", (0.16, 1.25, 3.0), (-2.45, 2.85, 1.5), col, mats["wall"])
    make_box("Room_Window_TopHeader", (0.18, 2.2, 0.45), (-2.45, 1.15, 2.78), col, mats["wall"])
    make_box("Room_Window_FrameL", (0.08, 0.06, 2.55), (-2.42, 0.14, 1.28), col, mats["win_frame"])
    make_box("Room_Window_FrameR", (0.08, 0.06, 2.55), (-2.42, 2.18, 1.28), col, mats["win_frame"])
    make_box("Room_Window_Mullion", (0.06, 0.05, 2.55), (-2.42, 1.16, 1.28), col, mats["win_frame"])

    # 左侧窗帘（褶皱柱体阵列，呼应镜头左侧的暖调垂感窗帘）
    for i in range(6):
        y_pos = -0.52 + i * 0.14
        make_cylinder(
            f"Curtain_Drape_{i+1}",
            radius=0.075,
            depth=2.72,
            location=(-2.22 + (i % 2) * 0.025, y_pos, 1.38),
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
            location=(-2.30 + (i % 2) * 0.02, y_pos, 1.36),
            col=col,
            mat=mats["curtain_sheer"],
            vertices=14,
        )

    # 浅灰色三人布艺沙发（居中，坐面中心在 Y=0.05, Z=0.42）
    sofa_root = make_empty("Sofa_Root", (0.0, 0.0, 0.0), col)
    # 沙发底座 & 四角矮木脚
    make_box("Sofa_Base", (2.28, 0.90, 0.20), (0.0, 0.02, 0.20), col, mats["sofa"], bevel=0.03, parent=sofa_root)
    for idx, (lx, ly) in enumerate([(-1.02, -0.34), (1.02, -0.34), (-1.02, 0.38), (1.02, 0.38)], 1):
        make_cylinder(f"Sofa_Leg_{idx}", 0.028, 0.11, (lx, ly, 0.055), col, mats["oak"], vertices=12, parent=sofa_root)
    # 三个独立坐垫（软包大倒角）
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
    # 沙发后背框架 & 三个厚靠背垫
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
    # 左右扶手
    make_box("Sofa_Arm_Left", (0.18, 0.88, 0.52), (-1.12, 0.02, 0.46), col, mats["sofa"], bevel=0.05, segments=3, parent=sofa_root)
    make_box("Sofa_Arm_Right", (0.18, 0.88, 0.52), (1.12, 0.02, 0.46), col, mats["sofa"], bevel=0.05, segments=3, parent=sofa_root)
    # 装饰抱枕（左米色、右暖驼色）
    make_box(
        "Sofa_Pillow_Left",
        (0.38, 0.15, 0.38),
        (-0.92, -0.05, 0.62),
        col,
        mats["pillow_cream"],
        bevel=0.065,
        segments=3,
        rotation=(math.radians(-14), math.radians(8), math.radians(24)),
        parent=sofa_root,
    )
    make_box(
        "Sofa_Pillow_Right",
        (0.38, 0.15, 0.38),
        (0.92, -0.05, 0.62),
        col,
        mats["pillow_camel"],
        bevel=0.065,
        segments=3,
        rotation=(math.radians(-14), math.radians(-8), math.radians(-26)),
        parent=sofa_root,
    )

    # 原木茶几（橡木，无玻璃反光）
    table_root = make_empty("CoffeeTable_Root", (0.0, 1.12, 0.0), col)
    make_box("CoffeeTable_Top", (1.26, 0.62, 0.042), (0.0, 0.0, 0.42), col, mats["oak"], bevel=0.01, parent=table_root)
    for idx, (tx, ty) in enumerate([(-0.54, -0.24), (0.54, -0.24), (-0.54, 0.24), (0.54, 0.24)], 1):
        make_cylinder(f"CoffeeTable_Leg_{idx}", 0.024, 0.40, (tx, ty, 0.20), col, mats["oak"], vertices=14, parent=table_root)
    # 茶几小道具：纸巾盒 + 陶瓷马克杯
    make_box("Table_TissueBox", (0.20, 0.11, 0.085), (0.05, 0.04, 0.483), col, mats["pillow_cream"], bevel=0.01, parent=table_root)
    make_cylinder("Table_Mug", 0.04, 0.09, (-0.34, -0.08, 0.486), col, mats["ceramic"], vertices=20, parent=table_root)

    # 左侧角落亚麻落地灯
    lamp_root = make_empty("FloorLamp_Root", (-1.52, -0.32, 0.0), col)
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

    # 后墙白色壁挂式空调（呼应台词“长颈鹿馆给装空调不？”）
    ac_root = make_empty("Wall_AC_Root", (-0.82, -0.54, 2.22), col)
    make_box("Wall_AC_Body", (0.94, 0.21, 0.29), (0.0, 0.0, 0.0), col, mats["ac_white"], bevel=0.035, segments=3, parent=ac_root)
    make_box("Wall_AC_Vent", (0.80, 0.03, 0.045), (0.0, 0.10, -0.095), col, mats["ac_vent"], bevel=0.006, parent=ac_root)

    # 后墙右侧极简木框装饰画
    art_root = make_empty("Wall_Art_Root", (0.95, -0.62, 1.72), col)
    make_box("Wall_Art_Frame", (0.76, 0.035, 0.58), (0.0, 0.0, 0.0), col, mats["frame_wood"], bevel=0.005, parent=art_root)
    make_box("Wall_Art_Canvas", (0.68, 0.02, 0.50), (0.0, 0.012, 0.0), col, mats["art_canvas"], parent=art_root)
    make_box("Wall_Art_Horizon", (0.56, 0.008, 0.14), (0.0, 0.023, -0.05), col, mats["art_ink"], parent=art_root)

    # 窗边绿植盆栽
    plant_root = make_empty("Corner_Plant_Root", (-1.92, 0.45, 0.0), col)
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
# 4. 灯光布置：午后暖阳光 + 室内柔和补光 + 落地灯暖光
# ==============================================================================
def build_lighting(col):
    # 主光：左侧窗户午后暖阳（Area Light）
    win_data = bpy.data.lights.new("Light_Window_Key", type="AREA")
    win_data.energy = 260.0
    win_data.color = (1.0, 0.90, 0.76)
    win_data.shape = "RECTANGLE"
    win_data.size = 1.8
    win_data.size_y = 2.2
    win_obj = bpy.data.objects.new("Light_Window_Key", win_data)
    win_obj.location = (-2.15, 0.95, 1.65)
    win_obj.rotation_euler = Euler((math.radians(72), math.radians(10), math.radians(-62)), "XYZ")
    link_obj(win_obj, col)

    # 辅光：斜射太阳光束
    sun_data = bpy.data.lights.new("Light_Afternoon_Sun", type="SUN")
    sun_data.energy = 1.6
    sun_data.color = (1.0, 0.88, 0.72)
    sun_data.angle = math.radians(4.5)
    sun_obj = bpy.data.objects.new("Light_Afternoon_Sun", sun_data)
    sun_obj.location = (-3.0, 1.5, 3.0)
    sun_obj.rotation_euler = Euler((math.radians(52), math.radians(18), math.radians(-58)), "XYZ")
    link_obj(sun_obj, col)

    # 室内右侧柔光补光（防止面部阴影过死）
    fill_data = bpy.data.lights.new("Light_Room_Fill", type="AREA")
    fill_data.energy = 75.0
    fill_data.color = (0.96, 0.94, 0.92)
    fill_data.size = 2.0
    fill_obj = bpy.data.objects.new("Light_Room_Fill", fill_data)
    fill_obj.location = (1.8, 2.2, 2.0)
    fill_obj.rotation_euler = Euler((math.radians(65), 0.0, math.radians(38)), "XYZ")
    link_obj(fill_obj, col)

    # 落地灯暖黄点光
    lamp_data = bpy.data.lights.new("Light_FloorLamp_Warm", type="POINT")
    lamp_data.energy = 42.0
    lamp_data.color = (1.0, 0.78, 0.48)
    lamp_data.shadow_soft_size = 0.22
    lamp_obj = bpy.data.objects.new("Light_FloorLamp_Warm", lamp_data)
    lamp_obj.location = (-1.52, -0.32, 1.50)
    link_obj(lamp_obj, col)


# ==============================================================================
# 5. 风格化 3D 角色搭建（带可动头部、躯干、手臂、表情五官）
# ==============================================================================
def build_character(name_prefix, seat_x, is_girl, col):
    """
    创建坐在沙发上的风格化角色控制器层级：
    Root -> Pelvis/Legs (坐姿) + Torso -> Head (五官/头发/眼镜) + ArmL/ArmR
    """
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
        # 女主 B 造型：米白色针织长袖 + 米白长裤 + 细金圆框眼镜 + 高丸子头
        top_mat = make_material("Mat_Girl_KnitTop", (0.91, 0.87, 0.77, 1.0), roughness=0.88, noise_scale=85.0, bump_strength=0.10)
        pants_mat = make_material("Mat_Girl_Pants", (0.87, 0.83, 0.73, 1.0), roughness=0.85)
        gold_mat = make_material("Mat_Girl_GoldGlasses", (0.88, 0.72, 0.32, 1.0), roughness=0.18, metallic=0.95)
        torso_w, torso_h, head_r = 0.28, 0.40, 0.115
    else:
        # 男主 B 造型：深灰色纯棉圆领短袖 T 恤 + 深灰长裤 + 无眼镜 + 蓬松黑短发
        top_mat = make_material("Mat_Boy_TShirt", (0.16, 0.17, 0.18, 1.0), roughness=0.82, noise_scale=70.0, bump_strength=0.05)
        pants_mat = make_material("Mat_Boy_Pants", (0.12, 0.13, 0.14, 1.0), roughness=0.85)
        gold_mat = None
        torso_w, torso_h, head_r = 0.35, 0.44, 0.122

    # 根控制器（坐骨位于沙发坐垫中心上方）
    root = make_empty(f"{name_prefix}_Root", (seat_x, 0.04, 0.47), col, display_size=0.22)

    # 臀部与坐姿双腿（固定在沙发上，大腿向前伸、小腿自然垂落）
    make_box(f"{name_prefix}_Pelvis", (torso_w * 0.96, 0.24, 0.14), (0.0, 0.0, 0.05), col, pants_mat, bevel=0.045, parent=root)
    leg_offset = 0.088 if not is_girl else 0.072
    for side, sx in [("L", -leg_offset), ("R", leg_offset)]:
        # 大腿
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
        # 小腿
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
        # 居家袜/脚
        make_sphere(
            f"{name_prefix}_Foot_{side}",
            0.055,
            (sx * 1.05, 0.44, -0.37),
            col,
            pants_mat if not is_girl else top_mat,
            scale=(0.8, 1.5, 0.55),
            parent=root,
        )

    # 躯干控制器（支持前倾、后仰、瘫软、弹坐起）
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
    # 领口圆领装饰环
    make_torus(
        f"{name_prefix}_Collar",
        0.072 if not is_girl else 0.064,
        0.016,
        (0.0, 0.01, torso_h + 0.005),
        col,
        top_mat,
        parent=torso,
    )
    # 脖子
    make_cylinder(f"{name_prefix}_Neck", 0.044 if not is_girl else 0.036, 0.09, (0.0, 0.0, torso_h + 0.045), col, skin, parent=torso)

    # 头部控制器（支持转头看对方、点头、摇头、仰头翻白眼）
    head = make_empty(f"{name_prefix}_Head_Ctrl", (0.0, 0.01, torso_h + 0.115), col, parent=torso, display_size=0.14)
    make_sphere(f"{name_prefix}_Head_Mesh", head_r, (0.0, 0.0, 0.06), col, skin, scale=(0.92, 0.96, 1.08), parent=head)

    # 耳朵
    for side, ex in [("L", -head_r * 0.90), ("R", head_r * 0.90)]:
        make_sphere(f"{name_prefix}_Ear_{side}", 0.022, (ex, 0.0, 0.055), col, skin, scale=(0.45, 0.85, 1.1), parent=head)

    # 眼睛、眉毛、鼻子、可动嘴部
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

    # 发型与眼镜
    if is_girl:
        # 女主后脑发量 + 顶置高丸子头 + 空气刘海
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
        # 细金丝圆框眼镜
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
        # 男主微乱蓬松黑短发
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

    # 左右手臂控制器（肩关节在躯干两侧顶部）
    arm_ctrls = {}
    shoulder_x = torso_w * 0.56
    shoulder_z = torso_h - 0.05
    for side, sx in [("L", -shoulder_x), ("R", shoulder_x)]:
        arm_ctrl = make_empty(f"{name_prefix}_Arm_{side}_Ctrl", (sx, 0.0, shoulder_z), col, parent=torso, display_size=0.10)
        if is_girl:
            # 长袖米白针织袖
            make_cylinder(f"{name_prefix}_UpperArm_{side}", 0.042, 0.24, (0.0, 0.05, -0.10), col, top_mat, rotation=(math.radians(24), 0, 0), parent=arm_ctrl)
            make_cylinder(f"{name_prefix}_ForeArm_{side}", 0.036, 0.22, (0.0, 0.18, -0.18), col, top_mat, rotation=(math.radians(78), 0, 0), parent=arm_ctrl)
        else:
            # 短袖 T 恤 + 露小臂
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
# 6. 核心视觉道具：黑色智能手机 + 鲜红亮面番茄味薯片袋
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

    # 智能手机
    phone = make_empty("Prop_Phone_Ctrl", (-0.38, 0.36, 0.72), col, display_size=0.10)
    make_box("Prop_Phone_Body", (0.075, 0.009, 0.155), (0.0, 0.0, 0.0), col, phone_body_mat, bevel=0.004, parent=phone)
    make_box("Prop_Phone_Screen", (0.068, 0.002, 0.142), (0.0, -0.005, 0.0), col, phone_screen_mat, parent=phone)

    # 鲜红色撕口番茄味薯片袋
    chips = make_empty("Prop_ChipsBag_Ctrl", (0.36, 0.30, 0.62), col, display_size=0.12)
    make_box("Prop_Chips_Pouch", (0.18, 0.085, 0.24), (0.0, 0.0, 0.0), col, chips_bag_mat, bevel=0.028, segments=3, parent=chips)
    # 袋身小番茄装饰标
    make_sphere("Prop_Chips_TomatoMark", 0.032, (0.0, 0.044, -0.02), col, tomato_mat, scale=(1.1, 0.25, 0.95), parent=chips)
    # 开口处露出的金黄薯片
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
# 7. 三机位摄制组（A 双人中景、B 女主特写、C 男主特写）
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
    # 竖屏 9:16 构图：A 机位双人中景，B 女主三四分特写，C 男主三四分特写
    cam_a = make_camera("Cam_A_TwoShot", (0.12, 2.55, 1.08), (-0.02, 0.02, 0.94), lens=44.0, col=col)
    cam_b = make_camera("Cam_B_GirlCU", (-0.18, 1.48, 1.12), (0.36, 0.04, 1.06), lens=68.0, col=col)
    cam_c = make_camera("Cam_C_BoyCU", (0.20, 1.50, 1.15), (-0.38, 0.04, 1.09), lens=68.0, col=col)
    bpy.context.scene.camera = cam_a
    return {"Cam_A_TwoShot": cam_a, "Cam_B_GirlCU": cam_b, "Cam_C_BoyCU": cam_c}


# ==============================================================================
# 8. 12 镜表演动画、相机切镜 Marker 与推镜 K 帧
# ==============================================================================
def add_talk_mouth_keys(mouth_obj, f_start, f_end):
    """在台词区间给嘴部控制器加周期性张合动画，让角色说话更有生气。"""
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

    # 初始常态姿势（Frame 1）
    kf_rot(boy["torso"], 1, (0, 0, 0))
    kf_rot(boy["head"], 1, (10, 0, -10))
    kf_rot(boy["arm_L"], 1, (10, 0, 14))
    kf_rot(boy["arm_R"], 1, (10, 0, -14))
    kf_scale(boy["mouth"], 1, (1.2, 0.45, 0.35))

    kf_rot(girl["torso"], 1, (0, 0, 0))
    kf_rot(girl["head"], 1, (4, 0, 12))
    kf_rot(girl["arm_L"], 1, (0, 0, 8))
    kf_rot(girl["arm_R"], 1, (0, 0, -8))
    kf_scale(girl["mouth"], 1, (1.2, 0.45, 0.35))

    kf_loc(props["phone"], 1, (-0.38, 0.36, 0.72))
    kf_rot(props["phone"], 1, (22, 0, 0))
    kf_loc(props["chips"], 1, (0.36, 0.30, 0.62))
    kf_rot(props["chips"], 1, (-12, 0, -8))

    bw_freeze_frame = 1

    for shot in SHOTS:
        n_frames = max(12, int(round(shot["dur_s"] * FPS)))
        f0 = cur_f
        f1 = cur_f + n_frames - 1
        sid = shot["id"]
        shot_ranges.append((shot, f0, f1))

        # 绑定时间轴切镜 Marker
        marker = scene.timeline_markers.new(f"Shot_{sid}_{shot['cam']}", frame=f0)
        marker.camera = cams[shot["cam"]]

        # 按台词说话人驱动嘴部微动
        for st, ed, spk, _ in shot["subtitles"]:
            sf0 = f0 + int(round(st * n_frames))
            sf1 = f0 + int(round(ed * n_frames))
            if spk == "boy":
                add_talk_mouth_keys(boy["mouth"], sf0, sf1)
            elif spk == "girl":
                add_talk_mouth_keys(girl["mouth"], sf0, sf1)

        # 每镜核心表演与镜头调度
        if sid == "01":
            # 男主低头看手机后转头严肃看女主，女主淡定抱薯片
            kf_rot(boy["head"], f0, (16, 0, 0))
            kf_rot(boy["head"], f0 + 30, (2, 0, -28))
            kf_rot(girl["head"], f0, (8, 0, 8))
            kf_rot(girl["head"], f0 + int(n_frames * 0.76), (0, 0, 26))

        elif sid == "02":
            # 男主指手机屏激动解说，女主皱眉摇头“不要做黑猩猩”
            kf_rot(boy["torso"], f0, (6, 0, -8))
            kf_rot(boy["arm_R"], f0 + 10, (32, 0, -22))
            kf_rot(boy["arm_R"], f0 + 70, (14, 0, -14))
            g_mid = f0 + int(n_frames * 0.62)
            kf_rot(girl["head"], g_mid, (0, 0, 32))
            kf_rot(girl["head"], g_mid + 10, (0, 0, 18))
            kf_rot(girl["head"], g_mid + 20, (0, 0, 36))

        elif sid == "03":
            # 女主特写：微微昂起下巴，眼神坚定“我要做长颈鹿。”
            kf_rot(girl["torso"], f0, (0, 0, 4))
            kf_rot(girl["head"], f0, (-6, 0, 22))
            kf_rot(girl["head"], f1, (-8, 0, 22))

        elif sid == "04":
            # 男主特写：震惊瞳孔地震张大嘴 + 手机滑落沙发 + 0.5s 死机定格
            kf_rot(boy["torso"], f0, (-6, 0, -4))
            kf_rot(boy["head"], f0, (-4, 0, -20))
            kf_scale(boy["mouth"], f0 + 4, (1.15, 0.5, 1.65))
            kf_scale(boy["mouth"], f1, (1.15, 0.5, 1.65))
            for b in boy["brows"]:
                kf_loc(b, f0, (b.location.x, b.location.y, 0.100))
                kf_loc(b, f0 + 5, (b.location.x, b.location.y, 0.114))
            # 手机滑落沙发
            kf_loc(props["phone"], f0 + 6, (-0.38, 0.36, 0.72))
            kf_loc(props["phone"], f0 + 16, (-0.52, 0.14, 0.475))
            kf_rot(props["phone"], f0 + 16, (90, 0, 28))

        elif sid == "05":
            # 男主仰头翻白眼、双手摊开吐槽；薯片袋已放到茶几上
            for b in boy["brows"]:
                kf_loc(b, f0, (b.location.x, b.location.y, 0.100))
            kf_rot(boy["torso"], f0, (-14, 0, -6))
            kf_rot(boy["head"], f0, (-18, 0, -14))
            kf_rot(boy["arm_L"], f0 + 12, (34, 0, 30))
            kf_rot(boy["arm_R"], f0 + 12, (38, 0, -32))
            kf_rot(boy["torso"], f1 - 15, (6, 0, -10))
            kf_rot(boy["head"], f1 - 15, (0, 0, -28))
            # 薯片袋放在茶几
            kf_loc(props["chips"], f0, (0.28, 1.05, 0.56))
            kf_rot(props["chips"], f0, (0, 0, 15))

        elif sid == "06":
            # 女主怀抱薯片转头星星眼发问，男主一愣耸肩
            kf_loc(props["chips"], f0, (0.36, 0.30, 0.62))
            kf_rot(props["chips"], f0, (-12, 0, -8))
            kf_rot(girl["torso"], f0, (6, 0, 12))
            kf_rot(girl["head"], f0, (-4, 0, 32))
            b_mid = f0 + int(n_frames * 0.46)
            kf_rot(boy["torso"], b_mid, (0, 0, -6))
            kf_rot(boy["arm_L"], b_mid + 6, (18, 0, 22))
            kf_rot(boy["arm_R"], b_mid + 6, (18, 0, -22))

        elif sid == "07":
            # 双人中全景（A 机位稍微拉远）：女主坐着拍手晃肩庆祝，薯片放茶几
            kf_loc(cams["Cam_A_TwoShot"], f0 - 1, (0.12, 2.55, 1.08))
            kf_loc(cams["Cam_A_TwoShot"], f0, (0.12, 2.85, 1.12))
            kf_loc(props["chips"], f0, (0.28, 1.05, 0.56))
            kf_rot(boy["torso"], f0, (-8, 0, -4))
            kf_rot(boy["head"], f0, (0, 0, -26))
            # 女主开心拍手晃肩循环
            for k in range(0, n_frames, 14):
                kf = f0 + k
                sway = 8 if (k // 14) % 2 == 0 else -8
                kf_rot(girl["torso"], kf, (8, sway, 10))
                kf_rot(girl["arm_L"], kf, (42, 0, -24 if sway > 0 else -12))
                kf_rot(girl["arm_R"], kf, (42, 0, 24 if sway > 0 else 12))

        elif sid == "08":
            # 双人近景（A 机位推近）：男主彻底瘫软失神，女主凑近追问装空调
            kf_loc(cams["Cam_A_TwoShot"], f0, (0.04, 2.08, 1.06))
            kf_rot(boy["torso"], f0, (-22, 0, 0))
            kf_rot(boy["head"], f0, (-10, 0, -8))
            kf_rot(boy["arm_L"], f0, (-10, 0, 8))
            kf_rot(boy["arm_R"], f0, (-10, 0, -8))
            kf_rot(girl["torso"], f0, (14, 0, 22))
            kf_rot(girl["head"], f0, (-4, 0, 34))
            kf_rot(girl["arm_L"], f0, (12, 0, 8))
            kf_rot(girl["arm_R"], f0, (12, 0, -8))

        elif sid == "09":
            # A 机位恢复中景：男主摆烂挥手，女主抱胸冷幽默“黑猩猩啊”
            kf_loc(cams["Cam_A_TwoShot"], f0, (0.12, 2.55, 1.08))
            kf_rot(boy["torso"], f0, (-18, 0, -4))
            kf_rot(boy["arm_R"], f0 + 15, (28, 0, -20))
            kf_rot(boy["arm_R"], f0 + 45, (4, 0, -10))
            kf_rot(girl["torso"], f0, (0, 0, 12))
            kf_rot(girl["arm_L"], f0 + 20, (24, 0, -34))
            kf_rot(girl["arm_R"], f0 + 20, (24, 0, 34))
            kf_rot(girl["head"], f0 + int(n_frames * 0.56), (2, 0, 30))

        elif sid == "10":
            # 男主瞬间弹坐起来破防抗议；2.45s 切换点后女主淡定拿薯片指他补刀
            kf_loc(props["chips"], f0, (0.36, 0.30, 0.62))
            kf_rot(boy["torso"], f0, (14, 0, -14))
            kf_rot(boy["head"], f0, (0, 0, -32))
            kf_rot(boy["arm_L"], f0 + 4, (45, 0, 28))
            kf_rot(boy["arm_R"], f0 + 4, (45, 0, -28))

            sw = f0 + int(round(2.45 * FPS))
            kf_rot(girl["arm_L"], sw, (36, 0, 22))
            kf_rot(girl["arm_R"], sw, (10, 0, -10))
            kf_rot(girl["head"], sw, (0, 0, 32))
            kf_rot(boy["torso"], sw + 24, (-4, 0, -10))

        elif sid == "11":
            # 女主特写：温柔大度微笑“顺便给你丢根香蕉”
            kf_rot(girl["torso"], f0, (4, 0, 10))
            kf_rot(girl["head"], f0, (4, 4, 24))
            kf_rot(girl["arm_L"], f0, (10, 0, 8))
            kf_rot(girl["arm_R"], f0, (10, 0, -8))

        elif sid == "12":
            # 男主特写：2.5s 快速推镜 + 1.5s 黑白定格石化
            bw_freeze_frame = f0 + int(round(2.50 * FPS))
            kf_rot(boy["torso"], f0, (-12, 0, -4))
            kf_rot(boy["head"], f0, (-4, 0, -18))
            kf_scale(boy["mouth"], f0, (1.1, 0.5, 1.35))
            kf_loc(cams["Cam_C_BoyCU"], f0, (0.20, 1.50, 1.15))
            kf_loc(cams["Cam_C_BoyCU"], bw_freeze_frame, (0.04, 1.06, 1.13))
            kf_loc(cams["Cam_C_BoyCU"], f1, (0.04, 1.06, 1.13))

        cur_f = f1 + 1

    scene.frame_start = 1
    scene.frame_end = cur_f - 1
    scene.frame_current = 1
    return shot_ranges, bw_freeze_frame


# ==============================================================================
# 9. VSE 自动铺轨：11 条音频 + 中文字幕条 + 可选隐藏首帧参考轨
# ==============================================================================
def detect_pack_dir():
    candidates = []
    if PACK_DIR:
        candidates.append(PACK_DIR)
    try:
        blend_dir = bpy.path.abspath("//")
        if blend_dir:
            candidates.append(blend_dir)
            candidates.append(os.path.join(blend_dir, "he_nvpengyou_liao_ai_blender_pack"))
    except Exception:
        pass
    for base in (os.getcwd(), os.path.expanduser("~/Desktop"), os.path.expanduser("~/Downloads")):
        candidates.append(base)
        candidates.append(os.path.join(base, "he_nvpengyou_liao_ai_blender_pack"))

    for c in candidates:
        if c and os.path.isdir(os.path.join(c, "audio_wav")):
            return c
    return ""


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


def setup_vse(shot_ranges):
    scene = bpy.context.scene
    se = scene.sequence_editor or scene.sequence_editor_create()
    strips = getattr(se, "strips", None)
    if strips is None:
        strips = se.sequences

    pack_dir = detect_pack_dir()
    cjk_font = load_cjk_font()
    loaded_audio = 0
    loaded_kfs = 0
    created_subs = 0

    for shot, f0, f1 in shot_ranges:
        sid = shot["id"]
        n_frames = f1 - f0 + 1

        # Channel 2：导入干声配音 WAV
        if pack_dir and shot["wav"]:
            wav_path = os.path.join(pack_dir, "audio_wav", shot["wav"])
            if os.path.isfile(wav_path):
                try:
                    snd = strips.new_sound(name=f"Audio_{sid}", filepath=wav_path, channel=2, frame_start=f0)
                    if shot["trim_s"] is not None:
                        snd.frame_final_duration = int(round(shot["trim_s"] * FPS))
                    loaded_audio += 1
                except Exception as exc:
                    print(f"[VSE] 音频加载失败 {wav_path}: {exc}")

        # Channel 3：可选导入首帧参考图（默认静音隐藏，方便随时核对构图）
        if pack_dir and shot["kf"]:
            kf_path = os.path.join(pack_dir, "keyframes", shot["kf"])
            if os.path.isfile(kf_path):
                try:
                    img = strips.new_image(name=f"RefKF_{sid}", filepath=kf_path, channel=3, frame_start=f0)
                    img.frame_final_duration = n_frames
                    img.mute = True
                    loaded_kfs += 1
                except Exception:
                    pass

        # Channel 4：中文字幕条与花字
        for idx, (st, ed, spk, text) in enumerate(shot["subtitles"], 1):
            if not text:
                continue
            sf0 = f0 + int(round(st * n_frames))
            sf1 = max(sf0 + 4, f0 + int(round(ed * n_frames)))
            try:
                t = strips.new_effect(
                    name=f"Sub_{sid}_{idx}",
                    type="TEXT",
                    channel=4,
                    frame_start=sf0,
                    frame_end=sf1,
                )
                t.text = text
                t.font_size = 54 if spk != "fx" else 64
                t.location = (0.5, 0.14 if spk != "fx" else 0.78)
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
                print(f"[VSE] 字幕创建失败 Sub_{sid}_{idx}: {exc}")

    return pack_dir, loaded_audio, loaded_kfs, created_subs


# ==============================================================================
# 10. 主入口
# ==============================================================================
def main():
    clear_current_scene()
    configure_scene()

    col_room = make_collection("01_Set_LivingRoom")
    col_lights = make_collection("02_Lighting")
    col_chars = make_collection("03_Characters")
    col_props = make_collection("04_Props")
    col_cams = make_collection("05_Cameras")

    build_living_room(col_room)
    build_lighting(col_lights)

    boy = build_character("Boy", seat_x=-0.38, is_girl=False, col=col_chars)
    girl = build_character("Girl", seat_x=0.36, is_girl=True, col=col_chars)
    props = build_props(col_props)
    cams = build_cameras(col_cams)

    shot_ranges, bw_freeze_frame = animate_12_shots(boy, girl, props, cams)
    setup_bw_freeze_compositor(bw_freeze_frame)
    pack_dir, loaded_audio, loaded_kfs, created_subs = setup_vse(shot_ranges)

    # 输出创建的对象摘要
    by_type = {}
    for obj in CREATED_OBJECTS:
        by_type[obj.type] = by_type.get(obj.type, 0) + 1

    print("=" * 68)
    print("《和女朋友聊AI》Blender 5.3.1 情景短剧工程构建完成！")
    print(f"画幅与帧率：{RES_X}x{RES_Y} (9:16 竖屏) @ {FPS}fps")
    print(f"时间轴总长：Frame 1 ~ {bpy.context.scene.frame_end} ({bpy.context.scene.frame_end / FPS:.2f}s，共 {len(SHOTS)} 镜)")
    print(f"#12 黑白定格起始帧：Frame {bw_freeze_frame}")
    print(f"创建对象总计：{len(CREATED_OBJECTS)} 个 | 分类统计：{by_type}")
    print(f"集合结构：{[c.name for c in bpy.data.collections]}")
    print(f"三机位镜头：{list(cams.keys())}")
    print(f"VSE 状态：字幕条 {created_subs} 条 | 配音 {loaded_audio}/11 条 | 首帧参考 {loaded_kfs}/12 张")
    if not pack_dir:
        print("提示：未自动探测到 audio_wav/ 目录。如需自动导入配音与首帧参考，请将脚本顶部 PACK_DIR 设为素材包解压路径后重新运行。")
    else:
        print(f"已挂载本地素材包目录：{pack_dir}")
    print("=" * 68)


if __name__ == "__main__":
    main()

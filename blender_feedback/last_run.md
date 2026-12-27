# Blender Bridge Execution Feedback

- **Time**: 2026-12-27T09:14:09.561Z
- **Script**: `blender_scripts/latest.py`
- **Source Commit**: `e0e46033f3327d29f83263ae42e39d281565d5c7`
- **Status**: SUCCESS
- **Previews**: `blender_feedback/previews/01_shot01_camA.png`, `blender_feedback/previews/02_shot03_camB.png`, `blender_feedback/previews/03_shot04_camC.png`, `blender_feedback/previews/04_shot12_bw.png`

## Blender Output
```text
[VSE] 字幕创建失败 Sub_01_1: StripsTopLevel.new_effect(): was called with invalid keyword argument(s) (frame_end), expected (name, type, channel, frame_start, length, input1, input2)
[VSE] 字幕创建失败 Sub_01_2: StripsTopLevel.new_effect(): was called with invalid keyword argument(s) (frame_end), expected (name, type, channel, frame_start, length, input1, input2)
[VSE] 字幕创建失败 Sub_02_1: StripsTopLevel.new_effect(): was called with invalid keyword argument(s) (frame_end), expected (name, type, channel, frame_start, length, input1, input2)
[VSE] 字幕创建失败 Sub_02_2: StripsTopLevel.new_effect(): was called with invalid keyword argument(s) (frame_end), expected (name, type, channel, frame_start, length, input1, input2)
[VSE] 字幕创建失败 Sub_03_1: StripsTopLevel.new_effect(): was called with invalid keyword argument(s) (frame_end), expected (name, type, channel, frame_start, length, input1, input2)
[VSE] 字幕创建失败 Sub_04_1: StripsTopLevel.new_effect(): was called with invalid keyword argument(s) (frame_end), expected (name, type, channel, frame_start, length, input1, input2)
[VSE] 字幕创建失败 Sub_04_2: StripsTopLevel.new_effect(): was called with invalid keyword argument(s) (frame_end), expected (name, type, channel, frame_start, length, input1, input2)
[VSE] 字幕创建失败 Sub_05_1: StripsTopLevel.new_effect(): was called with invalid keyword argument(s) (frame_end), expected (name, type, channel, frame_start, length, input1, input2)
[VSE] 字幕创建失败 Sub_06_1: StripsTopLevel.new_effect(): was called with invalid keyword argument(s) (frame_end), expected (name, type, channel, frame_start, length, input1, input2)
[VSE] 字幕创建失败 Sub_06_2: StripsTopLevel.new_effect(): was called with invalid keyword argument(s) (frame_end), expected (name, type, channel, frame_start, length, input1, input2)
[VSE] 字幕创建失败 Sub_07_1: StripsTopLevel.new_effect(): was called with invalid keyword argument(s) (frame_end), expected (name, type, channel, frame_start, length, input1, input2)
[VSE] 字幕创建失败 Sub_08_1: StripsTopLevel.new_effect(): was called with invalid keyword argument(s) (frame_end), expected (name, type, channel, frame_start, length, input1, input2)
[VSE] 字幕创建失败 Sub_09_1: StripsTopLevel.new_effect(): was called with invalid keyword argument(s) (frame_end), expected (name, type, channel, frame_start, length, input1, input2)
[VSE] 字幕创建失败 Sub_09_2: StripsTopLevel.new_effect(): was called with invalid keyword argument(s) (frame_end), expected (name, type, channel, frame_start, length, input1, input2)
[VSE] 字幕创建失败 Sub_10_1: StripsTopLevel.new_effect(): was called with invalid keyword argument(s) (frame_end), expected (name, type, channel, frame_start, length, input1, input2)
[VSE] 字幕创建失败 Sub_10_2: StripsTopLevel.new_effect(): was called with invalid keyword argument(s) (frame_end), expected (name, type, channel, frame_start, length, input1, input2)
[VSE] 字幕创建失败 Sub_11_1: StripsTopLevel.new_effect(): was called with invalid keyword argument(s) (frame_end), expected (name, type, channel, frame_start, length, input1, input2)
[VSE] 字幕创建失败 Sub_12_1: StripsTopLevel.new_effect(): was called with invalid keyword argument(s) (frame_end), expected (name, type, channel, frame_start, length, input1, input2)
--- 构图坐标自检 (u, v ∈ [0, 1] 表示在画面内) ---
  [01_shot01_camA @ F1 | Cam_A_TwoShot] BoyHead=(0.81,0.62,IN) | GirlHead=(0.17,0.60,IN) | Phone=(0.87,0.37,IN) | Chips=(0.15,0.32,IN)
  [02_shot03_camB @ F300 | Cam_B_GirlCU] BoyHead=(2.33,0.69,OUT) | GirlHead=(0.49,0.62,IN) | Phone=(2.46,-0.19,OUT) | Chips=(-0.88,-1.06,OUT)
  [03_shot04_camC @ F359 | Cam_C_BoyCU] BoyHead=(0.59,0.61,IN) | GirlHead=(-1.28,0.58,OUT) | Phone=(0.86,-0.25,OUT) | Chips=(-1.47,-2.14,OUT)
  [04_shot12_bw @ F1530 | Cam_C_BoyCU] BoyHead=(0.68,0.67,IN) | GirlHead=(-2.22,0.63,OUT) | Phone=(1.06,-0.57,OUT) | Chips=(-2.70,-1.02,OUT)
====================================================================
《和女朋友聊AI》Blender 5.3.1 情景短剧工程构建完成！
画幅与帧率：1080x1920 (9:16 竖屏) @ 24fps
时间轴总长：Frame 1 ~ 1530 (63.75s，共 12 镜)
#12 黑白定格起始帧：Frame 1495
创建对象总计：165 个 | 分类统计：{'MESH': 140, 'EMPTY': 18, 'LIGHT': 4, 'CAMERA': 3}
集合结构：['01_Set_LivingRoom', '02_Lighting', '03_Characters', '04_Props', '05_Cameras']
三机位镜头：['Cam_A_TwoShot', 'Cam_B_GirlCU', 'Cam_C_BoyCU']
VSE 状态：字幕条 0 条 | 配音 0/11 条 | 首帧参考 0/12 张
预览图回传：['01_shot01_camA.png', '02_shot03_camB.png', '03_shot04_camC.png', '04_shot12_bw.png']
提示：未自动探测到 audio_wav/ 目录。如需自动导入配音与首帧参考，请将脚本顶部 PACK_DIR 设为素材包解压路径后重新运行。
====================================================================
```

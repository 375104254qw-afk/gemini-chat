# 《和女朋友聊AI》最终成片渲染与质检审核报告

- **审核时间**：2026-12-27 17:48（Asia/Shanghai）
- **工程文件**：`output/he_nvpengyou_liao_ai.blend`（场景 `VSE_Master_Edit`）
- **最终成片**：`output/he_nvpengyou_liao_ai_final.mp4`
- **成片大小**：**23.78 MB**（渲染耗时 `348.7s`，约 5 分 49 秒）
- **渲染状态**：`DONE`（`EXIT 0`）
- **审核结论**：**PASS（全部通过）**

## 1. 本次发现并修复的问题

1. **Blender 5.3.1 视频导出 API 报错（首轮中断）**
   - 报错：`TypeError: enum "FFMPEG" not found`
   - 原因：Blender 5.0+ 需先设置 `image_settings.media_type = "VIDEO"`，才能设置 `file_format = "FFMPEG"`。
   - 修复：已更新 `output/render_worker.py` 与 `blender_scripts/latest.py` 中对应位置。
2. **长中文字幕左右溢出被裁切（首轮抽帧发现）**
   - 原因：Blender 5.3.1 VSE 的 `wrap_width` 对无空格连续中文不自动折行。
   - 修复：已为全部 18 条字幕按语义标点手动添加 `\n` 换行并微调字号（`44~48px`、`Sub_04_2=58px`、`Sub_12_1=52px`），全部居中完整显示、零裁切。
3. **镜12（F1495–1530）未呈黑白定格 + 花字遮挡面部（首轮抽帧发现）**
   - 原因：`3D_Main_Scene` 的 `scene_input='CAMERA'` 绕过了合成器去色节点；原 `Sub_12_1` 位于 `y=0.78` 压住男主额头/眼睛。
   - 修复：将视频轨拆分为双轨：`3D_Main_Scene`（1–1494 彩色 `color_saturation=1.0`）+ `3D_Main_Scene_BW`（1495–1530 黑白 `color_saturation=0.0`）；将 `Sub_12_1` 下移至 `y=0.18`（男主胸前安全区）。

## 2. 音视频流质检结果（`ffmpeg` 全量解码验证）

| 指标 | 实测值 | 状态 |
| --- | --- | --- |
| 容器与视频编码 | `MP4 / H.264 (High) / yuv420p (bt709, progressive)` | PASS |
| 分辨率 / 画幅比 | `1080x1920`（SAR 1:1，DAR 9:16 竖屏） | PASS |
| 帧率 / 总帧数 | `24 fps` / `1530 帧` | PASS |
| 总时长 / 码率 | `00:01:03.77` / `3128 kb/s`（视频 `2948 kb/s`） | PASS |
| 完整解码检查 | 全量 1530 帧解码通过（`0` 报错，速度 `69.2x`） | PASS |
| 音频编码 | `AAC (LC), 48000 Hz, stereo, fltp, 175 kb/s` | PASS |
| 整体音量检测 | `mean_volume: -14.4 dB` / `max_volume: -2.8 dB`（非静音） | PASS |
| 配音轨核验 | `D:\ComfyUI\assets\tts_hybrid\shot_01..11.wav` 共 **11/11** 条全部挂载且有效 | PASS |

各抽样片段音量：`shot01 -13.7 dB`、`shot03 -18.1 dB`、`shot05 -13.9 dB`、`shot07 -14.0 dB`、`shot10 -14.0 dB`、`shot11 -14.0 dB`。

## 3. 抽帧截图审查（`blender_feedback/qa_frames/`）

| 帧号 | 对应镜头 | 文件 | 亮度 (top65%) | 色度差 (top65%) | 审查结论 |
| --- | --- | --- | --- | --- | --- |
| F30 | 镜01 双人+字幕 | `qa_f0030_shot01_twoshot.png` | `161.99` | `18.31` | PASS：全彩、男左女右、双行字幕居中无裁切 |
| F300 | 镜03 女主特写 | `qa_f0300_shot03_girl_cu.png` | `161.34` | `19.58` | PASS：全彩、女主居中、字幕清晰无裁切 |
| F359 | 镜04 男主特写 | `qa_f0359_shot04_boy_cu.png` | `154.34` | `16.31` | PASS：全彩、男主特写、黄字花字清晰 |
| F750 | 镜07 双人+字幕 | `qa_f0750_shot07.png` | `163.07` | `16.79` | PASS：全彩、男左女右、三行字幕完整 |
| F1200 | 镜10 双人+字幕 | `qa_f1200_shot10.png` | `161.13` | `18.32` | PASS：全彩、男左女右、三行字幕完整 |
| F1520 | 镜12 黑白定格+花字 | `qa_f1520_shot12_bw.png` | `145.31` | **`0.00`** | PASS：纯黑白定格（与 F1495 `mean_abs_diff=0.287`）、亮黄花字不挡脸不裁切 |

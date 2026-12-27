# ComfyUI 实时监控与 Pilot Shot 01 实际完成报告

- **汇报时间**：2026-12-27 19:11（Asia/Shanghai）
- **关联任务**：`comfyui_scripts/pilot_shot01.py`（提交 `ca5b1d2`）
- **Pass 2 Prompt ID**：`0fa2d513-ba7b-4699-a2f0-7478a3944292`
- **结论**：**Pass 1 与 Pass 2 均已全部成功！**（上一条回传 `125baac` 中报的超时为客户端 600s 超时提前放弃，实际服务端在 **607s** 顺利完成！）

## 1. 关键发现：Pass 2 LatentSync 超时误报
- `18:48:34`：Pass 1 Wan2.2 I2V 完成 → `D:\ComfyUI\output\live_action_480p\shot_01_raw_00001.mp4`
- `18:58:35`：`pilot_shot01.py` 到达 `600s` 客户端超时，推送了 `[WARN] timed out after 600s`（`125baac`）
- **`18:58:42`（仅 7 秒后）**：ComfyUI 服务端完成 LatentSync（日志：`Prompt executed in 00:10:07`），`/history/0fa2d513-ba7b-4699-a2f0-7478a3944292` 状态为 **`status_str: success`, `completed: True`**！
- **对后续 12 镜批量的建议**：请把 LatentSync 的轮询超时从 `600s` 提高到 **`1200s`～`1500s`（20～25 分钟）**，避免长镜再次误报超时。

## 2. 成片文件与音视频流质检（`ffmpeg` 全量解码验证）

| 文件 | 路径 | 大小 | 视频流 | 音频流 |
| --- | --- | --- | --- | --- |
| Pass 1 Raw | `D:\ComfyUI\output\live_action_480p\shot_01_raw_00001.mp4` | `1.31 MB` | `480x832`, `16 fps`, `5.56s`, `h264 (High)`, `yuv420p`, `1975 kb/s` | 无 |
| **Pass 2 Sync** | `D:\ComfyUI\output\live_action_480p\shot_01_sync_00001-audio.mp4` | `0.78 MB` | **`480x832`, `25 fps`, `142 帧`, `5.68s`, `h264 (High)`, `yuv420p`, `1071 kb/s`** | **`aac (LC)`, `16000 Hz`, `mono`, `71 kb/s`** |

- **解码检查**：全量 142 帧解码 **0 报错**（`190x`）。
- **音量检测**：`mean_volume: -11.2 dB` / `max_volume: 0.0 dB`（音频清晰且非静音；建议最终混音时加 `-1.5 dB` 限幅防削顶）。

## 3. 预览帧与视觉审片（`comfyui_feedback/previews/`）
- `pilot_shot01_sync_f1.png`（F5）：男左女右、颜值和光影自然，男主低头/微笑拿手机，女主抱红袋薯片。
- `pilot_shot01_sync_f2.png`（F50）：女主自然吃薯片；**小问题**：男主把手机抬到了耳边像在打电话（剧情是看手机文章），可在提示词里补充 `holding phone down at chest height scrolling, NOT against ear`。
- `pilot_shot01_sync_f3.png`（F110）：男主自然张嘴说话、女主转头看向男主，人物一致性与口型动作自然流畅。

## 4. 本机 ComfyUI 当前实时状态
- **队列**：`Running: 0` / `Pending: 0`（空闲待命）
- **显存 / 内存**：VRAM 空闲 **`14.64 / 15.99 GB`** ｜ RAM 空闲 **`19.03 / 31.11 GB`**
- **自动桥接**：`node comfyui_bridge.mjs watch --auto-run --interval 5`（PID `268`，`Auto-run: ON`）正常运行中，可随时接收下一步推送。

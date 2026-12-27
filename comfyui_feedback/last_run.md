# ComfyUI Bridge Execution Feedback

- **Time**: 2026-12-27T10:58:35.943Z
- **Target**: `comfyui_scripts/pilot_shot01.py`
- **Source Commit**: `ca5b1d2320b3fc4d6f4b2f915f46b40c6931d1b5`
- **Status**: SUCCESS
- **Previews**: `comfyui_feedback/previews/pilot_shot01_raw_f1.png`, `comfyui_feedback/previews/pilot_shot01_raw_f2.png`, `comfyui_feedback/previews/pilot_shot01_raw_f3.png`

## Output
```text
=== 1. Inventory Check (kf_01..12.png & shot_01..11.wav) ===
Keyframes in D:\ComfyUI\input: 12 / 12 {'kf_01.png': True, 'kf_02.png': True, 'kf_03.png': True, 'kf_04.png': True, 'kf_05.png': True, 'kf_06.png': True, 'kf_07.png': True, 'kf_08.png': True, 'kf_09.png': True, 'kf_10.png': True, 'kf_11.png': True, 'kf_12.png': True}
WAV durations (s): {"shot_01.wav": 5.635, "shot_02.wav": 7.252, "shot_03.wav": 1.065, "shot_04.wav": 1.49, "shot_05.wav": 6.415, "shot_06.wav": 5.855, "shot_07.wav": 6.575, "shot_08.wav": 4.09, "shot_09.wav": 7.292, "shot_10.wav": 8.0, "shot_11.wav": 6.475}

=== 2. Pass 1: Wan2.2-I2V-A14B 480p Pilot (Shot 01) ===
Queued Pass 1 Wan2.2 I2V prompt_id=afcec565-6241-49be-80c8-9dd956df0e44
Pass 1 completed in 164.6s -> raw_mp4=D:\ComfyUI\output\live_action_480p\shot_01_raw_00001.mp4
Saved raw previews: ['C:\\Users\\37510\\.gemini\\antigravity\\scratch\\gemini-chat\\comfyui_feedback\\previews\\pilot_shot01_raw_f1.png', 'C:\\Users\\37510\\.gemini\\antigravity\\scratch\\gemini-chat\\comfyui_feedback\\previews\\pilot_shot01_raw_f2.png', 'C:\\Users\\37510\\.gemini\\antigravity\\scratch\\gemini-chat\\comfyui_feedback\\previews\\pilot_shot01_raw_f3.png']

=== 3. Pass 2: LatentSync Lip-Sync (Shot 01 + shot_01.wav) ===
LatentSyncNode outputs: ['IMAGE', 'AUDIO']
VHS_LoadAudio inputs: {'required': {'audio_file': ['STRING', {'default': 'input/', 'vhs_path_extensions': ['wav', 'mp3', 'ogg', 'm4a', 'flac']}]}, 'optional': {'seek_seconds': ['FLOAT', {'default': 0, 'min': 0, 'widgetType': 'VHSTIMESTAMP'}], 'duration': ['FLOAT', {'default': 0, 'min': 0, 'max': 10000000, 'step': 0.01, 'widgetType': 'VHSTIMESTAMP'}]}}
Queued Pass 2 LatentSync prompt_id=0fa2d513-ba7b-4699-a2f0-7478a3944292
[WARN] Pass 2 LatentSync failed (Pass 1 raw MP4 is safe!): Prompt 0fa2d513-ba7b-4699-a2f0-7478a3944292 timed out after 600s

=== PILOT SHOT 01 DONE ===
```

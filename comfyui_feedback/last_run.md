# ComfyUI Bridge Execution Feedback

- **Time**: 2026-12-27T10:40:26.600Z
- **Target**: `comfyui_scripts/inspect_wan22.py`
- **Source Commit**: `bb3371c91b4d7a6ec29300464986f47a967ee3b6`
- **Status**: SUCCESS
- **Previews**: (none)

## Output
```text
=== 1. wan22_local_i2v_api.json ===
{
  "1": {
    "class_type": "UnetLoaderGGUFDynamicVRAM",
    "inputs": {
      "unet_name": "Wan2.2-I2V-A14B-HighNoise-Q4_K_M.gguf"
    },
    "_meta": {"title": "Load Wan2.2 I2V A14B HighNoise GGUF Q4_K_M"}
  },
  "2": {
    "class_type": "UnetLoaderGGUFDynamicVRAM",
    "inputs": {
      "unet_name": "Wan2.2-I2V-A14B-LowNoise-Q4_K_M.gguf"
    },
    "_meta": {"title": "Load Wan2.2 I2V A14B LowNoise GGUF Q4_K_M"}
  },
  "3": {
    "class_type": "LoraLoaderModelOnly",
    "inputs": {
      "model": ["1", 0],
      "lora_name": "wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors",
      "strength_model": 1.0
    },
    "_meta": {"title": "LightX2V 4-step LoRA (HighNoise)"}
  },
  "4": {
    "class_type": "LoraLoaderModelOnly",
    "inputs": {
      "model": ["2", 0],
      "lora_name": "wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors",
      "strength_model": 1.0
    },
    "_meta": {"title": "LightX2V 4-step LoRA (LowNoise)"}
  },
  "5": {
    "class_type": "ModelSamplingSD3",
    "inputs": {
      "model": ["3", 0],
      "shift": 5.0
    },
    "_meta": {"title": "ModelSamplingSD3 Shift 5.0 (HighNoise)"}
  },
  "6": {
    "class_type": "ModelSamplingSD3",
    "inputs": {
      "model": ["4", 0],
      "shift": 5.0
    },
    "_meta": {"title": "ModelSamplingSD3 Shift 5.0 (LowNoise)"}
  },
  "7": {
    "class_type": "CLIPLoader",
    "inputs": {
      "clip_name": "umt5_xxl_fp8_e4m3fn_scaled.safetensors",
      "type": "wan",
      "device": "cpu"
    },
    "_meta": {"title": "UMT5-XXL FP8 Text Encoder (CPU Offload)"}
  },
  "8": {
    "class_type": "VAELoader",
    "inputs": {
      "vae_name": "wan_2.1_vae.safetensors"
    },
    "_meta": {"title": "Wan2.1 VAE"}
  },
  "9": {
    "class_type": "CLIPTextEncode",
    "inputs": {
      "text": "",
      "clip": ["7", 0]
    },
    "_meta": {"title": "Positive Motion Prompt"}
  },
  "10": {
    "class_type": "CLIPTextEncode",
    "inputs": {
      "text": "色调艳丽，过曝，静态，细节模糊不清，字幕，风格，作品，画作，画面，静止，整体发灰，最差质量，低质量，JPEG压缩残留，丑陋的，残缺的，多余的手指，画得不好的手部，画得不好的脸部，畸形的，毁容的，形态畸形的肢体，手指融合，静止不动的画面，杂乱的背景，三条腿，背景人很多，倒着走，眼镜，glasses, eyeglasses, spectacles, subtitles, captions, text, watermark, logo",
      "clip": ["7", 0]
    },
    "_meta": {"title": "Negative Prompt"}
  },
  "11": {
    "class_type": "LoadImage",
    "inputs": {
      "image": "kf_03.png"
    },
    "_meta": {"title": "First Frame PNG (720x1280)"}
  },
  "12": {
    "class_type": "WanImageToVideo",
    "inputs": {
      "positive": ["9", 0],
      "negative": ["10", 0],
      "vae": ["8", 0],
      "start_image": ["11", 0],
      "width": 480,
      "height": 832,
      "length": 65,
      "batch_size": 1
    },
    "_meta": {"title": "Wan2.2 I2V Latent Conditioning"}
  },
  "13": {
    "class_type": "KSamplerAdvanced",
    "inputs": {
      "model": ["5", 0],
      "add_noise": "enable",
      "noise_seed": 42003,
      "steps": 4,
      "cfg": 1.0,
      "sampler_name": "euler",
      "scheduler": "simple",
      "positive": ["12", 0],
      "negative": ["12", 1],
      "latent_image": ["12", 2],
      "start_at_step": 0,
      "end_at_step": 2,
      "return_with_leftover_noise": "enable"
    },
    "_meta": {"title": "HighNoise Sampler (steps 0-2 of 4)"}
  },
  "14": {
    "class_type": "KSamplerAdvanced",
    "inputs": {
      "model": ["6", 0],
      "add_noise": "disable",
      "noise_seed": 42003,
      "steps": 4,
      "cfg": 1.0,
      "sampler_name": "euler",
      "scheduler": "simple",
      "positive": ["12", 0],
      "negative": ["12", 1],
      "latent_image": ["13", 0],
      "start_at_step": 2,
      "end_at_step": 4,
      "return_with_leftover_noise": "disable"
    },
    "_meta": {"title": "LowNoise Sampler (steps 2-4 of 4)"}
  },
  "15": {
    "class_type": "VAEDecode",
    "inputs": {
      "samples": ["14", 0],
      "vae": ["8", 0]
    },
    "_meta": {"title": "VAE Decode"}
  },
  "16": {
    "class_type": "ImageScale",
    "inputs": {
      "image": ["15", 0],
      "upscale_method": "lanczos",
      "width": 720,
      "height": 1280,
      "crop": "disabled"
    },
    "_meta": {"title": "Scale to 720x1280"}
  },
  "17": {
    "class_type": "UnloadAllModels",
    "inputs": {
      "value": ["16", 0]
    },
    "_meta": {"title": "VRAM Guard: Unload All Models"}
  },
  "18": {
    "class_type": "VHS_VideoCombine",
    "inputs": {
      "images": ["17", 0],
      "frame_rate": 16,
      "loop_count": 0,
      "filename_prefix": "wan22_seg_03",
      "format": "video/h264-mp4",
      "pix_fmt": "yuv420p",
      "crf": 14,
      "save_metadata": false,
      "trim_to_audio": false,
      "pingpong": false,
      "save_output": true
    },
    "_meta": {"title": "Save Clean Raw Segment (16fps crf=14)"}
  }
}


=== 2. 探测 kf_01.png 与 shot_01.wav 路径 ===
kf_01.png paths: ['D:\\ComfyUI\\input\\kf_01.png', 'D:\\ComfyUI\\assets\\keyframes_v2\\kf_01.png', 'D:\\ComfyUI\\assets\\keyframes_v3\\kf_01.png', 'D:\\ComfyUI\\assets\\keyframes_v4\\kf_01.png', 'D:\\ComfyUI\\assets\\keyframes_v5\\kf_01.png', 'D:\\ComfyUI\\output\\act1_kf_b\\kf_01.png', 'D:\\ComfyUI\\output\\blender_assets\\keyframes\\kf_01.png', 'D:\\ComfyUI\\output\\hybrid_keyframes\\kf_01.png', 'D:\\ComfyUI\\output\\patch_v3\\keyframes\\kf_01.png', 'D:\\ComfyUI\\output\\v7_keyframes\\kf_01.png']
tts_hybrid exists: True

=== 3. 探测 LatentSync / VHS 节点名称与必填参数 ===
  LatentSyncNode: required=['images', 'audio', 'seed', 'lips_expression', 'inference_steps'] | optional=[]
  VHS_LoadAudio: required=['audio_file'] | optional=['seek_seconds', 'duration']
  VHS_LoadAudioUpload: required=['audio'] | optional=['start_time', 'duration']
  VHS_LoadVideo: required=['video', 'force_rate', 'custom_width', 'custom_height', 'frame_load_cap', 'skip_first_frames', 'select_every_nth'] | optional=['meta_batch', 'vae', 'format']
  VHS_LoadVideoFFmpeg: required=['video', 'force_rate', 'custom_width', 'custom_height', 'frame_load_cap', 'start_time'] | optional=['meta_batch', 'vae', 'format']
  VHS_LoadVideoFFmpegPath: required=['video', 'force_rate', 'custom_width', 'custom_height', 'frame_load_cap', 'start_time'] | optional=['meta_batch', 'vae', 'format']
  VHS_LoadVideoPath: required=['video', 'force_rate', 'custom_width', 'custom_height', 'frame_load_cap', 'skip_first_frames', 'select_every_nth'] | optional=['meta_batch', 'vae', 'format']
  VHS_VideoCombine: required=['images', 'frame_rate', 'loop_count', 'filename_prefix', 'format', 'pingpong', 'save_output'] | optional=['audio', 'meta_batch', 'vae']
```

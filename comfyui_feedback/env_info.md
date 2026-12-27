# ComfyUI 本机环境清单（供 Gemini 网页端参考）

- **更新时间**：2026-12-27T10:29:13.626Z
- **服务地址**：`http://127.0.0.1:8188`（当前状态：**ONLINE**）
- **安装目录**：`D:\ComfyUI`
- **ComfyUI 版本**：0.50.0 | PyTorch: 2.14.1+cu130 | Python: 3.12.10
- **GPU**：cuda:0 NVIDIA GeForce RTX 4070 Ti SUPER : cudaMallocAsync | VRAM: 16.0 GB
- **RAM**：31.1 GB

## 现有 API 工作流（`D:\ComfyUI\workflows`）
- `minimax_hybrid_api.json`
- `pass2_upscale_api.json`
- `wan22_local_i2v_api.json`
- `workflow_api.json`

## 已安装 Custom Nodes（11 个）
- `ComfyUI-Frame-Interpolation`
- `ComfyUI-GGUF`
- `ComfyUI-Impact-Pack`
- `ComfyUI-Impact-Subpack`
- `ComfyUI-LatentSyncWrapper`
- `ComfyUI-Manager`
- `ComfyUI-MiniMax-DirectAPI`
- `ComfyUI-VideoHelperSuite`
- `ComfyUI_PuLID_Flux_ll`
- `comfyui_controlnet_aux`
- `facerestore_cf`

## 已安装模型
### clip (1)
- `EVA02_CLIP_L_336_psz14_s6B.pt`
### clip_vision (1)
- `sigclip_vision_patch14_384.safetensors`
### controlnet (1)
- `flux1-dev-controlnet-union-pro.safetensors`
### diffusion_models (1)
- `flux1-dev-fp8.safetensors`
### f5_tts (1)
- `F5TTS_v1_Base/model_1250000.safetensors`
### facedetection (2)
- `detection_Resnet50_Final.pth`
- `parsing_parsenet.pth`
### facerestore_models (1)
- `codeformer-v0.1.0.pth`
### facexlib (2)
- `detection_Resnet50_Final.pth`
- `parsing_bisenet.pth`
### frame_interpolation (1)
- `rife/rife49.pth`
### insightface (11)
- `inswapper_128.onnx`
- `models/antelopev2/1k3d68.onnx`
- `models/antelopev2/2d106det.onnx`
- `models/antelopev2/genderage.onnx`
- `models/antelopev2/glintr100.onnx`
- `models/antelopev2/scrfd_10g_bnkps.onnx`
- `models/buffalo_l/1k3d68.onnx`
- `models/buffalo_l/2d106det.onnx`
- `models/buffalo_l/det_10g.onnx`
- `models/buffalo_l/genderage.onnx`
- `models/buffalo_l/w600k_r50.onnx`
### loras (3)
- `Hyper-FLUX.1-dev-8steps-lora.safetensors`
- `wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors`
- `wan2.2_i2v_lightx2v_4steps_lora_v1_low_noise.safetensors`
### pulid (1)
- `pulid_flux_v0.9.1.safetensors`
### style_models (1)
- `flux1-redux-dev.safetensors`
### text_encoders (3)
- `clip_l.safetensors`
- `t5xxl_fp8_e4m3fn.safetensors`
- `umt5_xxl_fp8_e4m3fn_scaled.safetensors`
### ultralytics (1)
- `bbox/face_yolov8m.pt`
### unet (2)
- `Wan2.2-I2V-A14B-HighNoise-Q4_K_M.gguf`
- `Wan2.2-I2V-A14B-LowNoise-Q4_K_M.gguf`
### upscale_models (2)
- `4x-UltraSharp.pth`
- `GFPGANv1.4.pth`
### vae (2)
- `ae.safetensors`
- `wan_2.1_vae.safetensors`

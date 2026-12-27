import json
import os
import shutil
import subprocess
import time
import urllib.request
import urllib.error
import wave

COMFY_URL = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188").rstrip("/")
COMFY_DIR = os.environ.get("COMFYUI_DIR", r"D:\ComfyUI")
FEEDBACK_DIR = os.environ.get("COMFYUI_FEEDBACK_DIR", os.path.join(os.getcwd(), "comfyui_feedback"))
PREVIEWS_DIR = os.path.join(FEEDBACK_DIR, "previews")
os.makedirs(PREVIEWS_DIR, exist_ok=True)


def http_get_json(path):
    with urllib.request.urlopen(f"{COMFY_URL}{path}", timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def queue_prompt(workflow):
    payload = json.dumps({"prompt": workflow}).encode("utf-8")
    req = urllib.request.Request(
        f"{COMFY_URL}/prompt",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {e.code} from /prompt: {body}")


def wait_for_prompt(prompt_id, timeout_s=900):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        hist = http_get_json(f"/history/{prompt_id}")
        if prompt_id in hist:
            entry = hist[prompt_id]
            status = entry.get("status", {})
            if status.get("status_str") == "error":
                raise RuntimeError(f"ComfyUI execution error: {json.dumps(status, ensure_ascii=False)}")
            if status.get("completed", False) or entry.get("outputs"):
                return entry, time.time() - t0
        time.sleep(2.0)
    raise TimeoutError(f"Prompt {prompt_id} timed out after {timeout_s}s")


def find_video_in_outputs(history_entry):
    outputs = history_entry.get("outputs", {})
    for node_id, node_out in outputs.items():
        for key in ("gifs", "videos", "filenames"):
            items = node_out.get(key)
            if isinstance(items, list):
                for item in items:
                    if isinstance(item, dict) and "filename" in item:
                        fname = item["filename"]
                        sub = item.get("subfolder", "")
                        ftype = item.get("type", "output")
                        base = os.path.join(COMFY_DIR, ftype)
                        full = os.path.join(base, sub, fname) if sub else os.path.join(base, fname)
                        if fname.lower().endswith((".mp4", ".mov", ".webm", ".mkv")):
                            return full
    return None


def extract_preview_frames(video_path, prefix):
    saved = []
    # Prefer ffmpeg if available
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        for idx, ts in enumerate(["0.3", "2.6", "5.0"], start=1):
            out_png = os.path.join(PREVIEWS_DIR, f"{prefix}_f{idx}.png")
            cmd = [ffmpeg, "-y", "-ss", ts, "-i", video_path, "-vframes", "1", "-q:v", "2", out_png]
            res = subprocess.run(cmd, capture_output=True, text=True)
            if res.returncode == 0 and os.path.exists(out_png):
                saved.append(out_png)
        if saved:
            return saved
    # Fallback to cv2
    try:
        import cv2
        cap = cv2.VideoCapture(video_path)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        for idx, frac in enumerate([0.08, 0.5, 0.9], start=1):
            frame_idx = max(0, min(total - 1, int(total * frac)))
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
            ok, frame = cap.read()
            if ok:
                out_png = os.path.join(PREVIEWS_DIR, f"{prefix}_f{idx}.png")
                cv2.imwrite(out_png, frame)
                saved.append(out_png)
        cap.release()
    except Exception as e:
        print(f"[WARN] Preview extraction failed: {e}")
    return saved


def main():
    print("=== 1. Inventory Check (kf_01..12.png & shot_01..11.wav) ===")
    input_dir = os.path.join(COMFY_DIR, "input")
    kf_backup_dir = os.path.join(COMFY_DIR, "output", "blender_assets", "keyframes")
    kf_status = {}
    for i in range(1, 13):
        name = f"kf_{i:02d}.png"
        dst = os.path.join(input_dir, name)
        if not os.path.exists(dst):
            src = os.path.join(kf_backup_dir, name)
            if os.path.exists(src):
                shutil.copy2(src, dst)
        kf_status[name] = os.path.exists(dst)
    print("Keyframes in D:\\ComfyUI\\input:", sum(kf_status.values()), "/ 12", kf_status)

    wav_dir = os.path.join(COMFY_DIR, "assets", "tts_hybrid")
    wav_durs = {}
    for i in range(1, 12):
        wpath = os.path.join(wav_dir, f"shot_{i:02d}.wav")
        if os.path.exists(wpath):
            with wave.open(wpath, "rb") as wf:
                wav_durs[f"shot_{i:02d}.wav"] = round(wf.getnframes() / float(wf.getframerate()), 3)
        else:
            wav_durs[f"shot_{i:02d}.wav"] = None
    print("WAV durations (s):", json.dumps(wav_durs))

    print("\n=== 2. Pass 1: Wan2.2-I2V-A14B 480p Pilot (Shot 01) ===")
    wf_path = os.path.join(COMFY_DIR, "workflows", "wan22_local_i2v_api.json")
    with open(wf_path, "r", encoding="utf-8") as f:
        wf = json.load(f)

    # Configure Shot 01 (5.635s -> 89 frames @ 16fps = 5.5625s, 4k+1)
    wf["9"]["inputs"]["text"] = (
        "Photorealistic candid vertical medium two-shot in a cozy bright modern Chinese apartment living room. "
        "Both people remain seated cleanly on the light-grey fabric sofa. "
        "On the left, the handsome young man keeps his black smartphone held in both hands at chest level looking down at the screen, "
        "then lifts his head turning right speaking seriously to the woman with a completely deadpan serious face and strictly zero smile. "
        "Strictly do NOT raise the phone to his ear. "
        "On the right, the young woman calmly sits holding the bright crimson-red tomato potato chip bag in her lap, "
        "eating a chip with a calm neutral deadpan expression and strictly zero smile, then turns left listening. "
        "Natural subtle eye blinking, natural head turns, realistic skin texture, warm afternoon daylight, "
        "static locked-off camera, no subtitles, no text."
    )
    wf["10"]["inputs"]["text"] = (
        "smiling, grin, laughing, smirk, happy smile, teeth showing, 大笑, 微笑, 笑容, 咧嘴笑, "
        "phone at ear, phone call, holding phone to ear, "
        "subtitles, captions, text, Chinese characters, watermark, logo, "
        "blurry, low quality, distorted fingers, extra limbs, deformed face, flickering, camera shake"
    )
    wf["11"]["inputs"]["image"] = "kf_01.png"
    wf["12"]["inputs"]["width"] = 480
    wf["12"]["inputs"]["height"] = 832
    wf["12"]["inputs"]["length"] = 89
    wf["13"]["inputs"]["noise_seed"] = 10101
    wf["14"]["inputs"]["noise_seed"] = 10101
    # Keep 480p for fast VRAM-safe LatentSync
    if "16" in wf:
        wf["16"]["inputs"]["width"] = 480
        wf["16"]["inputs"]["height"] = 832
    wf["18"]["inputs"]["frame_rate"] = 16
    wf["18"]["inputs"]["filename_prefix"] = "live_action_480p/shot_01_raw"
    wf["18"]["inputs"]["save_output"] = True

    res1 = queue_prompt(wf)
    pid1 = res1["prompt_id"]
    print(f"Queued Pass 1 Wan2.2 I2V prompt_id={pid1}")
    hist1, dur1 = wait_for_prompt(pid1, timeout_s=600)
    raw_mp4 = find_video_in_outputs(hist1)
    print(f"Pass 1 completed in {dur1:.1f}s -> raw_mp4={raw_mp4}")

    if not raw_mp4 or not os.path.exists(raw_mp4):
        raise RuntimeError(f"Pass 1 finished but output mp4 not found! outputs={hist1.get('outputs')}")

    raw_previews = extract_preview_frames(raw_mp4, "pilot_shot01_raw")
    print(f"Saved raw previews: {raw_previews}")

    print("\n=== 3. Pass 2: LatentSync Lip-Sync (Shot 01 + shot_01.wav) ===")
    try:
        ls_info = http_get_json("/object_info/LatentSyncNode")
        print("LatentSyncNode outputs:", ls_info.get("LatentSyncNode", {}).get("output"))
        vhs_audio_info = http_get_json("/object_info/VHS_LoadAudio")
        print("VHS_LoadAudio inputs:", vhs_audio_info.get("VHS_LoadAudio", {}).get("input"))

        shot01_wav = os.path.join(wav_dir, "shot_01.wav")
        wf_ls = {
            "1": {
                "class_type": "VHS_LoadVideoPath",
                "inputs": {
                    "video": raw_mp4,
                    "force_rate": 25,
                    "custom_width": 0,
                    "custom_height": 0,
                    "frame_load_cap": 0,
                    "skip_first_frames": 0,
                    "select_every_nth": 1,
                },
            },
            "2": {
                "class_type": "VHS_LoadAudio",
                "inputs": {
                    "audio_file": shot01_wav,
                    "seek_seconds": 0,
                    "duration": 0,
                },
            },
            "3": {
                "class_type": "LatentSyncNode",
                "inputs": {
                    "images": ["1", 0],
                    "audio": ["2", 0],
                    "seed": 10101,
                    "lips_expression": 1.5,
                    "inference_steps": 20,
                },
            },
            "4": {
                "class_type": "VHS_VideoCombine",
                "inputs": {
                    "images": ["3", 0],
                    "audio": ["3", 1],
                    "frame_rate": 25,
                    "loop_count": 0,
                    "filename_prefix": "live_action_480p/shot_01_sync",
                    "format": "video/h264-mp4",
                    "pix_fmt": "yuv420p",
                    "crf": 16,
                    "save_metadata": True,
                    "trim_to_audio": False,
                    "pingpong": False,
                    "save_output": True,
                },
            },
        }
        res2 = queue_prompt(wf_ls)
        pid2 = res2["prompt_id"]
        print(f"Queued Pass 2 LatentSync prompt_id={pid2}")
        hist2, dur2 = wait_for_prompt(pid2, timeout_s=600)
        sync_mp4 = find_video_in_outputs(hist2)
        print(f"Pass 2 LatentSync completed in {dur2:.1f}s -> sync_mp4={sync_mp4}")
        if sync_mp4 and os.path.exists(sync_mp4):
            sync_previews = extract_preview_frames(sync_mp4, "pilot_shot01_sync")
            print(f"Saved sync previews: {sync_previews}")
    except Exception as e:
        print(f"[WARN] Pass 2 LatentSync failed (Pass 1 raw MP4 is safe!): {e}")

    print("\n=== PILOT SHOT 01 DONE ===")


if __name__ == "__main__":
    main()

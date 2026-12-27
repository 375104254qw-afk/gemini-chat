import json
import os
import shutil
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.request

COMFY_URL = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188").rstrip("/")
COMFY_DIR = os.environ.get("COMFYUI_DIR", r"D:\ComfyUI")
KF_SOURCE_DIR = os.path.join(COMFY_DIR, "output", "blender_assets", "keyframes")
OUT_ROOT = os.path.join(COMFY_DIR, "output", "live_action_480p_glasses")
FINAL_DIR = os.path.join(OUT_ROOT, "final")
PREV_DIR = os.path.join(OUT_ROOT, "previews")
PROGRESS_JSON = os.path.join(OUT_ROOT, "progress.json")
PID_FILE = os.path.join(OUT_ROOT, "worker.pid")

os.makedirs(FINAL_DIR, exist_ok=True)
os.makedirs(PREV_DIR, exist_ok=True)

NEG_DEADPAN = (
    "looking at camera, staring at camera, eye contact with camera, gazing into lens, facing camera, breaking fourth wall, "
    "看镜头, 直视镜头, 盯着镜头, "
    "smiling, grin, laughing, smirk, happy smile, teeth showing, 大笑, 微笑, 笑容, 咧嘴笑, "
    "phone at ear, phone call, holding phone to ear, raising hand to ear, hand near ear, "
    "subtitles, captions, text, Chinese characters, watermark, logo, "
    "blurry, low quality, distorted fingers, extra limbs, deformed face, flickering, camera shake"
)

NEG_ALLOW_SMILE = (
    "looking at camera, staring at camera, eye contact with camera, gazing into lens, facing camera, breaking fourth wall, "
    "看镜头, 直视镜头, 盯着镜头, "
    "phone at ear, phone call, holding phone to ear, "
    "subtitles, captions, text, Chinese characters, watermark, logo, "
    "blurry, low quality, distorted fingers, extra limbs, deformed face, flickering, camera shake"
)

SHOTS = [
    {
        "id": "01",
        "kf": "glasses_kf_01.png",
        "wav": "shot_01.wav",
        "wav_duration": 0,
        "length": 89,
        "seed": 20101,
        "lipsync": True,
        "allow_smile": False,
        "prompt": (
            "Photorealistic candid film scene in a cozy modern Chinese apartment living room. "
            "Neither person EVER looks at the camera. "
            "Immediately from the first second, on the left, the handsome young man looks DOWN at his black smartphone held low in both hands at lap and chest level "
            "(elbows low, strictly NEVER lifting phone or hands toward his ear), then turns his head sideways to the right looking directly at the woman speaking seriously with a deadpan face and strictly zero smile. "
            "On the right, the young woman wearing thin gold round glasses keeps her glasses on cleanly, turns her head left looking at the man listening calmly with a neutral deadpan face and strictly zero smile. "
            "Natural eye blinking, side-to-side eye contact between the two characters only, warm daylight, static locked-off camera, no subtitles, no text."
        ),
    },
    {
        "id": "02",
        "kf": "glasses_kf_02.png",
        "wav": "shot_02.wav",
        "wav_duration": 6.35,
        "length": 101,
        "seed": 20201,
        "lipsync": True,
        "allow_smile": False,
        "prompt": (
            "Photorealistic candid film scene in a cozy modern Chinese apartment living room. "
            "Neither person EVER looks at the camera; they only look at each other or down at the phone. "
            "On the left, the young man keeps his black smartphone held low at lap and chest level, pointing earnestly down at the phone screen and turning right toward the woman speaking intensely with strictly zero smile "
            "(strictly never lifting phone to his ear). "
            "On the right, the young woman wearing thin gold round glasses turns left looking at the man, wrinkling her nose disapprovingly with strictly zero smile. "
            "Natural eye blinking, warm afternoon daylight, static locked-off camera, no subtitles, no text."
        ),
    },
    {
        "id": "03",
        "kf": "glasses_kf_03.png",
        "wav": "shot_03.wav",
        "wav_duration": 0,
        "length": 21,
        "seed": 20301,
        "lipsync": True,
        "allow_smile": False,
        "prompt": (
            "Photorealistic candid vertical medium close-up of the young woman wearing thin gold round glasses seated on the sofa. "
            "She turns her gaze off-frame to the LEFT looking at her boyfriend (strictly NEVER looking at the camera). "
            "Eyes wide open behind her thin gold glasses, chin slightly raised, dead-serious solemn vow expression, strictly zero smile, speaking calmly and firmly in one steady breath. "
            "Warm natural daylight, static locked-off camera, no subtitles, no text."
        ),
    },
    {
        "id": "04",
        "kf": "glasses_kf_04.png",
        "wav": "shot_04.wav",
        "wav_duration": 0,
        "length": 33,
        "seed": 20401,
        "lipsync": True,
        "allow_smile": False,
        "prompt": (
            "Photorealistic candid vertical medium close-up of the handsome young man seated on the sofa. "
            "He looks off-frame to the RIGHT at his girlfriend (strictly NEVER looking at the camera). "
            "Completely shocked bewildered dumbfounded expression, eyebrows raised high, eyes wide open, mouth clearly open in comical surprise asking a short stunned question, strictly zero smile, then freezes still in disbelief. "
            "Warm natural daylight, static locked-off camera, no subtitles, no text."
        ),
    },
    {
        "id": "05",
        "kf": "glasses_kf_05.png",
        "wav": "shot_05.wav",
        "wav_duration": 0,
        "length": 105,
        "seed": 20501,
        "lipsync": True,
        "allow_smile": False,
        "prompt": (
            "Photorealistic candid film scene in a cozy modern Chinese apartment living room. "
            "Neither person EVER looks at the camera; they only look at each other. "
            "On the left, the young man turns right toward the woman, rolling his eyes upward exasperated and gesturing empty-handed roasting her with strictly zero smile. "
            "On the right, the young woman wearing thin gold round glasses stays calmly seated looking left at him with a calm deadpan face and strictly zero smile. "
            "Static locked-off camera, no subtitles, no text."
        ),
    },
    {
        "id": "06",
        "kf": "glasses_kf_06.png",
        "wav": "shot_06.wav",
        "wav_duration": 0,
        "length": 93,
        "seed": 20601,
        "lipsync": True,
        "allow_smile": False,
        "prompt": (
            "Photorealistic candid film scene in a cozy modern Chinese apartment living room. "
            "Both stay seated cleanly on the sofa and NEVER look at the camera. "
            "On the right, the young woman wearing thin gold round glasses turns left looking directly at the man eagerly with wide hopeful eyes asking a serious question with strictly zero smile. "
            "On the left, the young man turns right looking at her, blinking blankly empty-handed and shrugging slightly with a deadpan confused expression and strictly zero smile. "
            "Static locked-off camera, no subtitles, no text."
        ),
    },
    {
        "id": "07",
        "kf": "glasses_kf_07.png",
        "wav": "shot_07.wav",
        "wav_duration": 0,
        "length": 105,
        "seed": 20701,
        "lipsync": False,
        "allow_smile": True,
        "prompt": (
            "Photorealistic candid film scene in a cozy modern Chinese apartment living room. "
            "Both stay seated cleanly on the sofa (do not stand up) and NEVER look at the camera. "
            "On the right, the young woman wearing thin gold round glasses looks left at the man and celebrates joyfully while seated, clapping both hands together in front of her chest and swaying her shoulders happily with a big excited smile. "
            "On the left, the young man looks right at her stunned empty-handed with zero smile. "
            "Static locked-off camera, no subtitles, no text."
        ),
    },
    {
        "id": "08",
        "kf": "glasses_kf_08.png",
        "wav": "shot_08.wav",
        "wav_duration": 0,
        "length": 65,
        "seed": 20801,
        "lipsync": True,
        "allow_smile": False,
        "prompt": (
            "Photorealistic candid waist-up two-shot on the light-grey fabric sofa. "
            "Neither person EVER looks at the camera. "
            "On the right, the young woman wearing thin gold round glasses leans slightly closer turning left looking at the man eagerly asking a question with wide eyes and zero smile. "
            "On the left, the young man stays completely slumped deep into the sofa cushions looking blankly off to the side, hollow-eyed, dazed and lifeless with strictly zero smile. "
            "Warm natural daylight, static locked-off camera, no subtitles, no text."
        ),
    },
    {
        "id": "09",
        "kf": "glasses_kf_09.png",
        "wav": "shot_09.wav",
        "wav_duration": 0,
        "length": 117,
        "seed": 20901,
        "lipsync": True,
        "allow_smile": False,
        "prompt": (
            "Photorealistic candid film scene in a cozy modern Chinese apartment living room. "
            "Both stay seated on the sofa and NEVER look at the camera. "
            "On the left, the young man turns right looking defeated at the woman, sighing and waving one empty hand weakly with strictly zero smile. "
            "On the right, the young woman wearing thin gold round glasses sits upright looking left at him delivering a calm deadpan reply with strictly zero smile. "
            "Static locked-off camera, no subtitles, no text."
        ),
    },
    {
        "id": "10",
        "kf": "glasses_kf_10.png",
        "wav": "shot_10.wav",
        "wav_duration": 0,
        "length": 129,
        "seed": 21001,
        "lipsync": True,
        "allow_smile": False,
        "prompt": (
            "Photorealistic candid film scene in a cozy modern Chinese apartment living room. "
            "Both stay seated cleanly on the sofa and NEVER look at the camera. "
            "On the left, the young man sits upright turning right toward the woman outraged, protesting and waving empty hands with strictly zero smile. "
            "On the right, the young woman wearing thin gold round glasses turns left looking at him, calmly pointing dismissively at him speaking deadpan with strictly zero smile. "
            "Static locked-off camera, no subtitles, no text."
        ),
    },
    {
        "id": "11",
        "kf": "glasses_kf_11.png",
        "wav": "shot_11.wav",
        "wav_duration": 0,
        "length": 105,
        "seed": 21101,
        "lipsync": True,
        "allow_smile": True,
        "prompt": (
            "Photorealistic candid vertical medium close-up of the young woman wearing thin gold round glasses seated on the sofa. "
            "She turns smoothly looking off-frame to the LEFT at her boyfriend (strictly NEVER looking at the camera) with a gentle sweet comforting smirk, speaking softly and reassuringly. "
            "Warm natural daylight, static locked-off camera, no subtitles, no text."
        ),
    },
    {
        "id": "12",
        "kf": "glasses_kf_12.png",
        "wav": None,
        "wav_duration": 0,
        "length": 41,
        "seed": 21201,
        "lipsync": False,
        "allow_smile": False,
        "prompt": (
            "Photorealistic candid vertical medium close-up of the handsome young man sitting on the light-grey sofa looking off-frame to the RIGHT (strictly NEVER looking at the camera). "
            "He blinks once in disbelief, then his eyes widen even more and his jaw drops slightly as his face completely freezes in utter shock and bewilderment, staring off to the right without moving, strictly zero smile. "
            "Smooth rapid camera push-in onto his stunned face, then completely still. Warm daylight, no subtitles, no text."
        ),
    },
]


def log(msg):
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def save_progress(state):
    tmp = PROGRESS_JSON + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, PROGRESS_JSON)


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


def wait_for_prompt(prompt_id, timeout_s=1800):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        hist = http_get_json(f"/history/{prompt_id}")
        if prompt_id in hist:
            entry = hist[prompt_id]
            status = entry.get("status", {})
            if status.get("status_str") == "error":
                raise RuntimeError(f"ComfyUI error: {json.dumps(status, ensure_ascii=False)[:600]}")
            if status.get("completed", False) or entry.get("outputs"):
                return entry, time.time() - t0
        time.sleep(3.0)
    raise TimeoutError(f"Prompt {prompt_id} timed out after {timeout_s}s")


def find_video_in_outputs(history_entry):
    outputs = history_entry.get("outputs", {})
    preferred = None
    fallback = None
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
                            if "-audio" in fname.lower():
                                preferred = full
                            else:
                                fallback = full
    return preferred or fallback


def extract_preview(video_path, out_png, frac=0.5):
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        try:
            ffprobe = shutil.which("ffprobe")
            ts = "1.0"
            if ffprobe:
                r = subprocess.run(
                    [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", video_path],
                    capture_output=True, text=True,
                )
                if r.returncode == 0 and r.stdout.strip():
                    dur = float(r.stdout.strip())
                    ts = f"{max(0.1, dur * frac):.2f}"
            subprocess.run(
                [ffmpeg, "-y", "-ss", ts, "-i", video_path, "-vframes", "1", "-q:v", "2", out_png],
                capture_output=True, text=True,
            )
            if os.path.exists(out_png):
                return out_png
        except Exception:
            pass
    try:
        import cv2
        cap = cv2.VideoCapture(video_path)
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        idx = max(0, min(total - 1, int(total * frac)))
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, frame = cap.read()
        if ok:
            cv2.imwrite(out_png, frame)
        cap.release()
        if os.path.exists(out_png):
            return out_png
    except Exception:
        pass
    return None


def finalize_audio_headroom(src_mp4, dst_mp4, external_wav=None, wav_duration=0):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        shutil.copy2(src_mp4, dst_mp4)
        return
    if external_wav and os.path.exists(external_wav):
        cmd = [ffmpeg, "-y", "-i", src_mp4]
        if wav_duration and wav_duration > 0:
            cmd += ["-t", str(wav_duration)]
        cmd += [
            "-i", external_wav,
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy",
            "-af", "volume=-1.5dB",
            "-c:a", "aac", "-b:a", "128k",
            "-shortest",
            dst_mp4,
        ]
    else:
        ffprobe = shutil.which("ffprobe")
        has_audio = True
        if ffprobe:
            r = subprocess.run(
                [ffprobe, "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_type", "-of", "csv=p=0", src_mp4],
                capture_output=True, text=True,
            )
            has_audio = bool(r.stdout.strip())
        if has_audio:
            cmd = [
                ffmpeg, "-y", "-i", src_mp4,
                "-c:v", "copy",
                "-af", "volume=-1.5dB",
                "-c:a", "aac", "-b:a", "128k",
                dst_mp4,
            ]
        else:
            shutil.copy2(src_mp4, dst_mp4)
            return
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(dst_mp4):
        log(f"[WARN] ffmpeg headroom failed ({r.stderr[:200]}), falling back to raw copy")
        shutil.copy2(src_mp4, dst_mp4)


def run_wan22_i2v(template_wf, shot, length_override=None):
    wf = json.loads(json.dumps(template_wf))
    length = length_override or shot["length"]
    wf["9"]["inputs"]["text"] = shot["prompt"]
    wf["10"]["inputs"]["text"] = NEG_ALLOW_SMILE if shot["allow_smile"] else NEG_DEADPAN
    wf["11"]["inputs"]["image"] = shot["kf"]
    wf["12"]["inputs"]["width"] = 480
    wf["12"]["inputs"]["height"] = 832
    wf["12"]["inputs"]["length"] = length
    wf["13"]["inputs"]["noise_seed"] = shot["seed"]
    wf["14"]["inputs"]["noise_seed"] = shot["seed"]
    if "16" in wf:
        wf["16"]["inputs"]["width"] = 480
        wf["16"]["inputs"]["height"] = 832
    wf["18"]["inputs"]["frame_rate"] = 16
    wf["18"]["inputs"]["filename_prefix"] = f"live_action_480p_glasses/shot_{shot['id']}_raw"
    wf["18"]["inputs"]["save_output"] = True

    res = queue_prompt(wf)
    pid = res["prompt_id"]
    log(f"Shot {shot['id']} Pass 1 (Wan2.2 480p GLASSES, len={length}) queued: {pid}")
    hist, dur = wait_for_prompt(pid, timeout_s=1800)
    mp4 = find_video_in_outputs(hist)
    if not mp4 or not os.path.exists(mp4):
        raise RuntimeError(f"Shot {shot['id']} Pass 1 output mp4 not found")
    log(f"Shot {shot['id']} Pass 1 DONE in {dur:.1f}s -> {mp4}")
    return mp4, dur


def run_latentsync(raw_mp4, wav_path, shot):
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
                "audio_file": wav_path,
                "seek_seconds": 0,
                "duration": shot["wav_duration"],
            },
        },
        "3": {
            "class_type": "LatentSyncNode",
            "inputs": {
                "images": ["1", 0],
                "audio": ["2", 0],
                "seed": shot["seed"],
                "lips_expression": 1.5,
                "inference_steps": 10,
            },
        },
        "4": {
            "class_type": "VHS_VideoCombine",
            "inputs": {
                "images": ["3", 0],
                "audio": ["3", 1],
                "frame_rate": 25,
                "loop_count": 0,
                "filename_prefix": f"live_action_480p_glasses/shot_{shot['id']}_sync",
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
    res = queue_prompt(wf_ls)
    pid = res["prompt_id"]
    log(f"Shot {shot['id']} Pass 2 (LatentSync 10-step) queued: {pid}")
    hist, dur = wait_for_prompt(pid, timeout_s=1800)
    mp4 = find_video_in_outputs(hist)
    if not mp4 or not os.path.exists(mp4):
        raise RuntimeError(f"Shot {shot['id']} Pass 2 output mp4 not found")
    log(f"Shot {shot['id']} Pass 2 DONE in {dur:.1f}s -> {mp4}")
    return mp4, dur


def main():
    with open(PID_FILE, "w", encoding="utf-8") as f:
        f.write(str(os.getpid()))

    log("=== BATCH 12-SHOT LIVE-ACTION 480P (GLASSES + ANTI-CAMERA-GAZE) STARTED ===")
    # FORCE-COPY all 12 glasses-version keyframes from blender_assets\keyframes to D:\ComfyUI\input\glasses_kf_XX.png
    input_dir = os.path.join(COMFY_DIR, "input")
    for i in range(1, 13):
        src = os.path.join(KF_SOURCE_DIR, f"kf_{i:02d}.png")
        dst = os.path.join(input_dir, f"glasses_kf_{i:02d}.png")
        if not os.path.exists(src):
            raise FileNotFoundError(f"Missing glasses-version keyframe: {src}")
        shutil.copy2(src, dst)
    log(f"Force-copied all 12 glasses-version keyframes from {KF_SOURCE_DIR} -> glasses_kf_01..12.png")

    wf_path = os.path.join(COMFY_DIR, "workflows", "wan22_local_i2v_api.json")
    with open(wf_path, "r", encoding="utf-8") as f:
        template_wf = json.load(f)

    wav_dir = os.path.join(COMFY_DIR, "assets", "tts_hybrid")

    state = {
        "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "pid": os.getpid(),
        "version": "glasses_v2_no_camera_gaze",
        "status": "running",
        "current_shot": None,
        "completed": {},
        "failed": {},
    }
    save_progress(state)

    for shot in SHOTS:
        sid = shot["id"]
        final_mp4 = os.path.join(FINAL_DIR, f"shot_{sid}.mp4")
        if os.path.exists(final_mp4) and os.path.getsize(final_mp4) > 100_000:
            log(f"Shot {sid} already exists ({os.path.getsize(final_mp4)} B), skipping.")
            state["completed"][sid] = {"final_mp4": final_mp4, "skipped": True}
            save_progress(state)
            continue

        state["current_shot"] = sid
        save_progress(state)

        try:
            try:
                raw_mp4, p1_s = run_wan22_i2v(template_wf, shot)
            except Exception as e:
                if shot["length"] > 97:
                    log(f"[WARN] Shot {sid} Pass 1 failed at len={shot['length']} ({e}); retrying len=97")
                    raw_mp4, p1_s = run_wan22_i2v(template_wf, shot, length_override=97)
                else:
                    raise

            p2_s = 0.0
            if shot["lipsync"] and shot["wav"]:
                wav_path = os.path.join(wav_dir, shot["wav"])
                sync_mp4, p2_s = run_latentsync(raw_mp4, wav_path, shot)
                finalize_audio_headroom(sync_mp4, final_mp4)
            elif shot["wav"]:
                wav_path = os.path.join(wav_dir, shot["wav"])
                finalize_audio_headroom(raw_mp4, final_mp4, external_wav=wav_path, wav_duration=shot["wav_duration"])
            else:
                shutil.copy2(raw_mp4, final_mp4)

            mid_png = os.path.join(PREV_DIR, f"shot_{sid}_mid.png")
            extract_preview(final_mp4, mid_png, frac=0.5)
            if sid == "01":
                extract_preview(final_mp4, os.path.join(PREV_DIR, "shot_01_f1.png"), frac=0.1)
                extract_preview(final_mp4, os.path.join(PREV_DIR, "shot_01_f3.png"), frac=0.88)

            state["completed"][sid] = {
                "final_mp4": final_mp4,
                "size_bytes": os.path.getsize(final_mp4),
                "pass1_s": round(p1_s, 1),
                "pass2_s": round(p2_s, 1),
                "finished_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            }
            save_progress(state)
            log(f"=== Shot {sid} COMPLETE ({os.path.getsize(final_mp4)} B) ===")

        except Exception as e:
            err_msg = f"{e}\n{traceback.format_exc()}"
            log(f"[ERROR] Shot {sid} failed: {err_msg}")
            state["failed"][sid] = str(e)
            save_progress(state)

    state["current_shot"] = None
    state["status"] = "done" if not state["failed"] else "done_with_errors"
    state["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    save_progress(state)
    log(f"=== ALL 12 SHOTS FINISHED: {len(state['completed'])}/12 completed, {len(state['failed'])} failed ===")


if __name__ == "__main__":
    main()

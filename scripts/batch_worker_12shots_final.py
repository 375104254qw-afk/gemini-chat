import json
import os
import shutil
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.request
import wave

COMFY_URL = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188").rstrip("/")
COMFY_DIR = os.environ.get("COMFYUI_DIR", r"D:\ComfyUI")
REPO_DIR = os.environ.get("COMFYUI_REPO_DIR", r"C:\Users\37510\.gemini\antigravity\scratch\gemini-chat")
KF_SOURCE_DIR = os.path.join(COMFY_DIR, "output", "blender_assets", "keyframes")
WAV_DIR = os.path.join(COMFY_DIR, "assets", "tts_hybrid")

OUT_ROOT = os.path.join(COMFY_DIR, "output", "live_action_480p_final")
WORK_DIR = os.path.join(OUT_ROOT, "work")
FINAL_DIR = os.path.join(OUT_ROOT, "final")
PREV_DIR = os.path.join(OUT_ROOT, "previews")
PROGRESS_JSON = os.path.join(OUT_ROOT, "progress.json")
PID_FILE = os.path.join(OUT_ROOT, "worker.pid")

os.makedirs(WORK_DIR, exist_ok=True)
os.makedirs(FINAL_DIR, exist_ok=True)
os.makedirs(PREV_DIR, exist_ok=True)

NEG_DEADPAN = (
    "looking at camera, staring at camera, eye contact with camera, gazing into lens, facing camera directly, breaking fourth wall, "
    "看镜头, 直视镜头, 盯着镜头, "
    "smiling, grin, laughing, smirk, happy smile, teeth showing, 大笑, 微笑, 笑容, 咧嘴笑, "
    "phone at ear, phone call, holding phone to ear, raising hand to ear, hand near ear, "
    "subtitles, captions, text, Chinese characters, watermark, logo, "
    "blurry, low quality, distorted fingers, extra limbs, deformed face, flickering, camera shake"
)

NEG_ALLOW_SMILE = (
    "looking at camera, staring at camera, eye contact with camera, gazing into lens, facing camera directly, breaking fourth wall, "
    "看镜头, 直视镜头, 盯着镜头, "
    "phone at ear, phone call, holding phone to ear, "
    "subtitles, captions, text, Chinese characters, watermark, logo, "
    "blurry, low quality, distorted fingers, extra limbs, deformed face, flickering, camera shake"
)

# Verified 3-pass-audited 12 shots with exact split-screen/split-time speaker routing
# speaker values: "left" (boy only), "right" (girl only), "full" (solo shot), "none" (silent/no lipsync)
SHOTS = [
    {
        "id": "01",
        "kf": "final_kf_01.png",
        "wav": "shot_01.wav",
        "trim_s": 0.0,
        "length": 89,
        "seed": 30101,
        "allow_smile": False,
        "segments": [(0.0, 0.76, "left"), (0.76, 1.0, "right")],
        "prompt": (
            "Photorealistic candid film scene in a cozy bright modern Chinese apartment living room. "
            "NEITHER person looks at the camera; immediately from the opening moment, both turn their gaze away from the lens to interact only with each other. "
            "First (0% to 76%): ONLY the young man on the left (dark grey short-sleeve T-shirt) speaks while the woman on the right keeps her lips strictly closed; "
            "he keeps both hands low holding his black smartphone at lap/chest level (strictly never lifting phone to his ear), glances down at the screen then turns his head sideways right looking at the woman, eyebrows slightly knitted, speaking deadpan seriously with strictly zero smile. "
            "Then (76% to 100%): the man closes his mouth silently watching her, and ONLY the woman on the right speaks a brief calm question; "
            "wearing thin gold round glasses and cream-white knit sweater, hands resting cleanly on her lap, she turns her head left looking straight at the man with calm blinking eyes and a deadpan neutral face with strictly zero smile. "
            "Static locked-off camera, warm daylight, no subtitles, no text."
        ),
    },
    {
        "id": "02",
        "kf": "final_kf_02.png",
        "wav": "shot_02.wav",
        "trim_s": 6.35,
        "length": 101,
        "seed": 30201,
        "allow_smile": False,
        "segments": [(0.0, 0.56, "left"), (0.56, 0.84, "right"), (0.84, 1.0, "none")],
        "prompt": (
            "Photorealistic candid film scene in a cozy bright modern Chinese apartment living room. "
            "NEITHER person looks at the camera; immediately turning away from the lens, they look only at each other or down at the phone. "
            "First (0% to 56%): ONLY the young man on the left (dark grey short-sleeve T-shirt) speaks while the woman on the right keeps her mouth strictly closed; "
            "keeping his black smartphone low at lap level (never lifting it to his ear), he gestures earnestly toward the phone screen looking right at the woman with urgent serious eyes and strictly zero smile. "
            "Next (56% to 84%): the man closes his mouth listening, and ONLY the woman on the right speaks; "
            "wearing thin gold round glasses and cream-white sweater, she turns left looking at him, wrinkling her nose disapprovingly and shaking her head slightly with strictly zero smile. "
            "Final pause (84% to 100%): both keep mouths closed. Static locked-off camera, warm daylight, no subtitles, no text."
        ),
    },
    {
        "id": "03",
        "kf": "final_kf_03.png",
        "wav": "shot_03.wav",
        "trim_s": 0.0,
        "length": 21,
        "seed": 30301,
        "allow_smile": False,
        "segments": [(0.0, 1.0, "full")],
        "prompt": (
            "Photorealistic candid vertical medium close-up of the young woman wearing thin gold round glasses and cream-white knit sweater seated on the sofa. "
            "Her gaze stays strictly off-frame to the LEFT looking at her boyfriend (strictly NEVER looking at the camera). "
            "Behind her thin gold glasses, her eyes are wide open, crystal clear, and unwavering with zero blinking; "
            "chin slightly raised, dead-serious solemn vow expression, strictly zero smile, speaking one short firm sentence clearly. "
            "Static locked-off camera, warm daylight, no subtitles, no text."
        ),
    },
    {
        "id": "04",
        "kf": "final_kf_04.png",
        "wav": "shot_04.wav",
        "trim_s": 0.0,
        "length": 33,
        "seed": 30401,
        "allow_smile": False,
        "segments": [(0.0, 0.75, "full"), (0.75, 1.0, "none")],
        "prompt": (
            "Photorealistic candid vertical medium close-up of the handsome young man (dark grey short-sleeve T-shirt) seated on the sofa with his black smartphone resting low near his lap. "
            "He immediately turns his eyes off-frame to the RIGHT looking at his girlfriend (strictly NEVER looking at the camera). "
            "Completely shocked bewildered expression: eyebrows raised high, eyes wide open in disbelief, mouth opening briefly to ask a short stunned question with strictly zero smile, "
            "then freezing completely still in utter confusion. Static locked-off camera, warm daylight, no subtitles, no text."
        ),
    },
    {
        "id": "05",
        "kf": "final_kf_05.png",
        "wav": "shot_05.wav",
        "trim_s": 0.0,
        "length": 105,
        "seed": 30501,
        "allow_smile": False,
        "segments": [(0.0, 1.0, "left")],
        "prompt": (
            "Photorealistic candid film scene in a cozy bright modern Chinese apartment living room. NEITHER person looks at the camera. "
            "Throughout the entire shot, ONLY the young man on the left (dark grey short-sleeve T-shirt) speaks while the young woman on the right keeps her lips strictly closed and completely silent. "
            "Immediately turning right toward the woman, the man rolls his eyes upward briefly in exasperation then stares at her gesturing empty-handed with furrowed brows, speaking intensely with strictly zero smile. "
            "On the right, the woman wearing thin gold round glasses sits calmly in her cream-white sweater looking left at him with calm blinking eyes, deadpan neutral face, lips strictly closed, zero smile. "
            "Static locked-off camera, warm daylight, no subtitles, no text."
        ),
    },
    {
        "id": "06",
        "kf": "final_kf_06.png",
        "wav": "shot_06.wav",
        "trim_s": 0.0,
        "length": 93,
        "seed": 30601,
        "allow_smile": False,
        "segments": [(0.0, 0.46, "right"), (0.46, 1.0, "left")],
        "prompt": (
            "Photorealistic candid film scene in a cozy bright modern Chinese apartment living room. "
            "Both stay seated on the sofa and NEITHER person looks at the camera; immediately turning away from the lens to face each other. "
            "First (0% to 46%): ONLY the woman on the right speaks while the man on the left keeps his mouth strictly closed; "
            "wearing thin gold round glasses and cream-white sweater, hands resting on her lap, she turns left looking intently at him with wide hopeful eyes asking a serious question with strictly zero smile. "
            "Second (46% to 100%): the woman closes her mouth waiting eagerly, and ONLY the man on the left (dark grey short-sleeve T-shirt) speaks; "
            "he blinks twice blankly, shrugs slightly empty-handed, glances sideways then looks right at her answering deadpan with strictly zero smile. "
            "Static locked-off camera, warm daylight, no subtitles, no text."
        ),
    },
    {
        "id": "07",
        "kf": "final_kf_07.png",
        "wav": "shot_07.wav",
        "trim_s": 0.0,
        "length": 105,
        "seed": 30701,
        "allow_smile": True,
        "segments": [],  # Skip LatentSync because clapping hands cover chin; direct mux with -1.5dB
        "prompt": (
            "Photorealistic candid medium-wide two-shot in a cozy bright modern Chinese apartment living room. "
            "Both remain cleanly SEATED on the sofa the entire time (do NOT stand up) and immediately turn their gaze away from the camera to face each other. "
            "Throughout the entire shot, ONLY the woman on the right speaks while the man on the left keeps his mouth strictly closed. "
            "On the right, wearing thin gold round glasses with the red chip bag resting on her lap, the woman looks left at the man celebrating joyfully while seated, "
            "clapping both hands together in front of her chest and swaying her shoulders with a bright excited smile. "
            "On the left, the man (dark grey short-sleeve T-shirt) immediately drops any smile into a stunned deadpan expression with lips strictly closed, staring right at her in disbelief with strictly zero smile. "
            "Static locked-off camera, warm daylight, no subtitles, no text."
        ),
    },
    {
        "id": "08",
        "kf": "final_kf_08.png",
        "wav": "shot_08.wav",
        "trim_s": 0.0,
        "length": 65,
        "seed": 30801,
        "allow_smile": False,
        "segments": [(0.0, 1.0, "right")],
        "prompt": (
            "Photorealistic candid medium close-up two-shot on the light-grey sofa. NEITHER person looks at the camera. "
            "Throughout the entire shot, ONLY the woman on the right speaks while the man on the left keeps his mouth strictly closed and silent. "
            "On the right, wearing thin gold round glasses and cream-white sweater, she leans slightly left looking eagerly at the man's face with bright curious eyes asking a serious practical question with zero smile. "
            "On the left, the man (dark grey short-sleeve T-shirt) slumps slightly into the sofa cushions looking blankly off to the side with hollow dazed lifeless eyes, mouth completely relaxed and strictly closed, strictly zero smile. "
            "Static locked-off camera, warm daylight, no subtitles, no text."
        ),
    },
    {
        "id": "09",
        "kf": "final_kf_09.png",
        "wav": "shot_09.wav",
        "trim_s": 0.0,
        "length": 117,
        "seed": 30901,
        "allow_smile": False,
        "segments": [(0.0, 0.56, "left"), (0.56, 1.0, "right")],
        "prompt": (
            "Photorealistic candid film scene in a cozy bright modern Chinese apartment living room. "
            "Both remain seated on the sofa and NEITHER person looks at the camera; immediately turning sideways to look only at each other. "
            "First (0% to 56%): ONLY the man on the left (dark grey short-sleeve T-shirt) speaks while the woman on the right keeps her lips strictly closed; "
            "he sighs defeated, waves one empty hand weakly toward her, looking right at the woman asking a resigned question with strictly zero smile. "
            "Second (56% to 100%): the man closes his mouth waiting, and ONLY the woman on the right speaks; "
            "wearing thin gold round glasses and cream-white sweater, she sits upright looking calmly left at him with a slight eyebrow raise delivering a deadpan matter-of-fact reply with strictly zero smile. "
            "Static locked-off camera, warm daylight, no subtitles, no text."
        ),
    },
    {
        "id": "10",
        "kf": "final_kf_10.png",
        "wav": "shot_10.wav",
        "trim_s": 0.0,
        "length": 129,
        "seed": 31001,
        "allow_smile": False,
        "segments": [(0.0, 0.30, "left"), (0.30, 1.0, "right")],
        "prompt": (
            "Photorealistic candid film scene in a cozy bright modern Chinese apartment living room. "
            "Both stay seated cleanly on the sofa and immediately turn their gaze away from the camera to face each other, dropping any smile. "
            "First (0% to 30%): ONLY the man on the left (dark grey short-sleeve T-shirt) speaks while the woman on the right keeps her mouth strictly closed; "
            "he sits upright outraged turning right toward her, eyes wide, eyebrows furrowed, gesturing in protest with strictly zero smile. "
            "Then (30% to 100%): the man closes his mouth looking speechless and indignant, and ONLY the woman on the right speaks; "
            "wearing thin gold round glasses with the open red chip bag in front of her knees, she looks left glancing him up and down, casually pointing one finger at him while speaking calmly and deadpan with strictly zero smile. "
            "Static locked-off camera, warm daylight, no subtitles, no text."
        ),
    },
    {
        "id": "11",
        "kf": "final_kf_11.png",
        "wav": "shot_11.wav",
        "trim_s": 0.0,
        "length": 105,
        "seed": 31101,
        "allow_smile": True,
        "segments": [(0.0, 1.0, "right")],
        "prompt": (
            "Photorealistic candid film scene in a cozy bright modern Chinese apartment living room. "
            "Both remain seated on the sofa and immediately turn their gaze away from the camera to look only at each other. "
            "Throughout the entire shot, ONLY the woman on the right speaks while the man on the left keeps his mouth strictly closed and silent. "
            "On the right, wearing thin gold round glasses and cream-white sweater, she turns smoothly left looking warmly at the man, "
            "eyes softening with playful warmth and natural blinking, lips curving into a gentle sweet comforting smirk as she speaks softly and reassuringly, tilting her head slightly at the end. "
            "On the left, the man (dark grey short-sleeve T-shirt) stares right at her completely stunned and silent, mouth strictly closed, strictly zero smile. "
            "Static locked-off camera, warm daylight, no subtitles, no text."
        ),
    },
    {
        "id": "12",
        "kf": "final_kf_12.png",
        "wav": None,
        "trim_s": 0.0,
        "length": 41,
        "seed": 31201,
        "allow_smile": False,
        "segments": [],
        "prompt": (
            "Photorealistic candid vertical medium close-up of the handsome young man (dark grey short-sleeve T-shirt) sitting on the light-grey sofa, "
            "keeping his gaze strictly off-frame to the LEFT (strictly NEVER looking at the camera). Completely silent, no speaking. "
            "He blinks once in disbelief, then his eyes widen further, eyebrows lift high, and his jaw drops slightly open frozen mid-breath with stiff shoulders and strictly zero smile, "
            "staring off to the left without moving. Smooth rapid camera push-in onto his utterly stunned face, then completely still. Warm daylight, no subtitles, no text."
        ),
    },
]


def log(msg):
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def run_cmd(cmd, check=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError(f"Command failed ({r.returncode}): {' '.join(cmd[:6])} | {r.stderr[-400:]}")
    return r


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


def get_wav_duration(wav_path):
    with wave.open(wav_path, "rb") as wf:
        return wf.getnframes() / float(wf.getframerate())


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
    wf["18"]["inputs"]["filename_prefix"] = f"live_action_480p_final/raw/shot_{shot['id']}_raw"
    wf["18"]["inputs"]["save_output"] = True

    res = queue_prompt(wf)
    pid = res["prompt_id"]
    log(f"Shot {shot['id']} Pass 1 (Wan2.2 480p, len={length}) queued: {pid}")
    hist, dur = wait_for_prompt(pid, timeout_s=1800)
    mp4 = find_video_in_outputs(hist)
    if not mp4 or not os.path.exists(mp4):
        raise RuntimeError(f"Shot {shot['id']} Pass 1 output mp4 not found")
    log(f"Shot {shot['id']} Pass 1 DONE in {dur:.1f}s -> {mp4}")
    return mp4, dur


def run_latentsync_clip(video_path, wav_path, prefix, seed):
    wf_ls = {
        "1": {
            "class_type": "VHS_LoadVideoPath",
            "inputs": {
                "video": video_path,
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
                "duration": 0,
            },
        },
        "3": {
            "class_type": "LatentSyncNode",
            "inputs": {
                "images": ["1", 0],
                "audio": ["2", 0],
                "seed": seed,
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
                "filename_prefix": prefix,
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
    hist, dur = wait_for_prompt(pid, timeout_s=1800)
    mp4 = find_video_in_outputs(hist)
    if not mp4 or not os.path.exists(mp4):
        raise RuntimeError(f"LatentSync output mp4 not found for {prefix}")
    return mp4, dur


def process_split_latentsync(raw_mp4, shot, final_mp4):
    """
    Physically prevents wrong-person lip movement in two-shots:
    - Converts raw_mp4 to exact 25fps 480x832 matching WAV duration.
    - Splits into exact speaker segments (left=boy, right=girl, full=solo, none=silent).
    - For left/right segments, crops 256x832 of ONLY the speaking half, runs LatentSync,
      then composites ONLY the 240px speaking half back onto the original untouched segment!
    - Concatenates all segments + applies -1.5dB audio headroom.
    """
    sid = shot["id"]
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found in PATH!")

    wav_src = os.path.join(WAV_DIR, shot["wav"]) if shot["wav"] else None
    shot_work = os.path.join(WORK_DIR, f"shot_{sid}")
    os.makedirs(shot_work, exist_ok=True)

    # Shot 12 (no audio)
    if not wav_src:
        run_cmd([
            ffmpeg, "-y", "-i", raw_mp4,
            "-r", "25", "-vf", "scale=480:832:flags=lanczos",
            "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
            final_mp4,
        ])
        return 0.0, "no_audio_25fps"

    wav_dur = shot["trim_s"] if shot["trim_s"] > 0 else get_wav_duration(wav_src)
    # Prepare trimmed/clean WAV
    clean_wav = os.path.join(shot_work, "clean.wav")
    run_cmd([ffmpeg, "-y", "-i", wav_src, "-t", f"{wav_dur:.3f}", "-ar", "16000", "-ac", "1", clean_wav])

    # Shot 07 (no lipsync, direct mux with -1.5dB headroom)
    if not shot["segments"]:
        run_cmd([
            ffmpeg, "-y", "-i", raw_mp4, "-i", clean_wav,
            "-map", "0:v:0", "-map", "1:a:0",
            "-r", "25", "-vf", "scale=480:832:flags=lanczos",
            "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
            "-af", "volume=-1.5dB", "-c:a", "aac", "-b:a", "128k",
            "-t", f"{wav_dur:.3f}",
            final_mp4,
        ])
        return 0.0, "direct_mux_no_lipsync"

    # Normalize raw video to exact 25fps, 480x832, padded/trimmed to wav_dur
    base_v = os.path.join(shot_work, "base_25fps.mp4")
    run_cmd([
        ffmpeg, "-y", "-i", raw_mp4,
        "-vf", "scale=480:832:flags=lanczos,tpad=stop_mode=clone:stop_duration=1.5",
        "-r", "25", "-t", f"{wav_dur:.3f}",
        "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p",
        base_v,
    ])

    seg_outputs = []
    total_ls_s = 0.0
    notes = []

    for idx, (f0, f1, speaker) in enumerate(shot["segments"]):
        t0 = round(wav_dur * f0, 3)
        t1 = round(wav_dur * f1, 3)
        seg_dur = max(0.2, round(t1 - t0, 3))

        seg_v = os.path.join(shot_work, f"seg{idx}_{speaker}_v.mp4")
        seg_a = os.path.join(shot_work, f"seg{idx}_{speaker}_a.wav")
        seg_done = os.path.join(shot_work, f"seg{idx}_{speaker}_done.mp4")

        run_cmd([
            ffmpeg, "-y", "-ss", f"{t0:.3f}", "-t", f"{seg_dur:.3f}", "-i", base_v,
            "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", seg_v,
        ])
        run_cmd([
            ffmpeg, "-y", "-ss", f"{t0:.3f}", "-t", f"{seg_dur:.3f}", "-i", clean_wav,
            "-ar", "16000", "-ac", "1", seg_a,
        ])

        if speaker == "none":
            run_cmd([
                ffmpeg, "-y", "-i", seg_v, "-i", seg_a,
                "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "128k", "-shortest", seg_done,
            ])
            seg_outputs.append(seg_done)
            notes.append(f"seg{idx}:none")
            continue

        if speaker == "full":
            log(f"Shot {sid} seg{idx} [FULL {t0:.2f}s-{t1:.2f}s] running LatentSync...")
            ls_mp4, dt = run_latentsync_clip(seg_v, seg_a, f"live_action_480p_final/ls/s{sid}_seg{idx}_full", shot["seed"] + idx)
            total_ls_s += dt
            run_cmd([
                ffmpeg, "-y", "-i", ls_mp4, "-i", seg_a,
                "-map", "0:v:0", "-map", "1:a:0",
                "-r", "25", "-vf", "scale=480:832:flags=lanczos",
                "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "128k", "-shortest", seg_done,
            ])
            seg_outputs.append(seg_done)
            notes.append(f"seg{idx}:full({dt:.0f}s)")
            continue

        # LEFT (boy only) or RIGHT (girl only) half-frame crop -> LatentSync -> composite back
        crop_x = 0 if speaker == "left" else 224  # 256px wide crop (divisible by 16)
        seg_crop = os.path.join(shot_work, f"seg{idx}_{speaker}_crop.mp4")
        run_cmd([
            ffmpeg, "-y", "-i", seg_v,
            "-vf", f"crop=256:832:{crop_x}:0",
            "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", seg_crop,
        ])
        log(f"Shot {sid} seg{idx} [{speaker.upper()} HALF {t0:.2f}s-{t1:.2f}s] running LatentSync...")
        try:
            ls_half, dt = run_latentsync_clip(seg_crop, seg_a, f"live_action_480p_final/ls/s{sid}_seg{idx}_{speaker}", shot["seed"] + idx)
            total_ls_s += dt
            # Overlay ONLY the inner 240px of the synced half onto untouched seg_v!
            if speaker == "left":
                fc = "[1:v]scale=256:832,crop=240:832:0:0[half];[0:v][half]overlay=0:0:shortest=1[v]"
            else:
                fc = "[1:v]scale=256:832,crop=240:832:16:0[half];[0:v][half]overlay=240:0:shortest=1[v]"
            run_cmd([
                ffmpeg, "-y", "-i", seg_v, "-i", ls_half, "-i", seg_a,
                "-filter_complex", fc,
                "-map", "[v]", "-map", "2:a:0",
                "-r", "25", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "128k", "-shortest", seg_done,
            ])
            seg_outputs.append(seg_done)
            notes.append(f"seg{idx}:{speaker}({dt:.0f}s)")
        except Exception as e:
            log(f"[WARN] Shot {sid} seg{idx} {speaker}-half LatentSync failed ({e}), keeping untouched video+audio")
            run_cmd([
                ffmpeg, "-y", "-i", seg_v, "-i", seg_a,
                "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "128k", "-shortest", seg_done,
            ])
            seg_outputs.append(seg_done)
            notes.append(f"seg{idx}:{speaker}_fallback")

    # Concatenate all segments + apply -1.5dB headroom
    if len(seg_outputs) == 1:
        run_cmd([
            ffmpeg, "-y", "-i", seg_outputs[0],
            "-c:v", "copy", "-af", "volume=-1.5dB", "-c:a", "aac", "-b:a", "128k",
            final_mp4,
        ])
    else:
        cmd = [ffmpeg, "-y"]
        for sp in seg_outputs:
            cmd += ["-i", sp]
        n = len(seg_outputs)
        concat_in = "".join([f"[{i}:v][{i}:a]" for i in range(n)])
        fc = f"{concat_in}concat=n={n}:v=1:a=1[v][a];[a]volume=-1.5dB[aout]"
        cmd += [
            "-filter_complex", fc,
            "-map", "[v]", "-map", "[aout]",
            "-r", "25", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k",
            final_mp4,
        ]
        run_cmd(cmd)

    return total_ls_s, ",".join(notes)


def extract_preview(video_path, out_png, frac=0.5):
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if ffmpeg:
        ts = "0.5"
        if ffprobe:
            r = subprocess.run(
                [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", video_path],
                capture_output=True, text=True,
            )
            if r.returncode == 0 and r.stdout.strip():
                ts = f"{max(0.08, float(r.stdout.strip()) * frac):.2f}"
        subprocess.run([ffmpeg, "-y", "-ss", ts, "-i", video_path, "-vframes", "1", "-q:v", "2", out_png], capture_output=True, text=True)


def build_contact_sheet(prev_dir, out_png):
    try:
        from PIL import Image, ImageDraw
        imgs = []
        for i in range(1, 13):
            p = os.path.join(prev_dir, f"shot_{i:02d}_mid.png")
            if os.path.exists(p):
                im = Image.open(p).convert("RGB").resize((240, 416), Image.LANCZOS)
            else:
                im = Image.new("RGB", (240, 416), (30, 30, 30))
            d = ImageDraw.Draw(im)
            d.rectangle([0, 0, 90, 28], fill=(0, 0, 0))
            d.text((8, 6), f"Shot {i:02d}", fill=(255, 255, 0))
            imgs.append(im)
        sheet = Image.new("RGB", (240 * 4, 416 * 3), (15, 15, 15))
        for idx, im in enumerate(imgs):
            sheet.paste(im, ((idx % 4) * 240, (idx // 4) * 416))
        sheet.save(out_png)
        return True
    except Exception as e:
        log(f"[WARN] Contact sheet failed: {e}")
        return False


def notify_github(state):
    """Automatically publish completion report + 12-shot contact sheet to GitHub for QA."""
    fb_dir = os.path.join(REPO_DIR, "comfyui_feedback")
    fb_prev = os.path.join(fb_dir, "previews_final_12shots")
    os.makedirs(fb_prev, exist_ok=True)

    # Copy contact sheet + key previews
    sheet_src = os.path.join(PREV_DIR, "all_12shots_contact_sheet.png")
    if os.path.exists(sheet_src):
        shutil.copy2(sheet_src, os.path.join(fb_prev, "all_12shots_contact_sheet.png"))
    for i in range(1, 13):
        p = os.path.join(PREV_DIR, f"shot_{i:02d}_mid.png")
        if os.path.exists(p):
            shutil.copy2(p, os.path.join(fb_prev, f"shot_{i:02d}_mid.png"))

    report_json = os.path.join(fb_dir, "final_12shots_report.json")
    with open(report_json, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

    lines = [
        "# 12-Shot 480p Live-Action (Glasses + Split-Screen LipSync) Completion Report",
        "",
        f"- **Status**: `{state['status']}`",
        f"- **Started**: `{state['started_at']}`",
        f"- **Finished**: `{state.get('finished_at')}`",
        f"- **Completed**: `{len(state['completed'])}/12` | **Failed**: `{len(state['failed'])}`",
        f"- **Output Dir**: `{FINAL_DIR}`",
        "",
        "| Shot | Size (KB) | Pass1 Wan2.2 (s) | Pass2 Split-LipSync (s) | Routing |",
        "|------|-----------|------------------|-------------------------|---------|",
    ]
    for i in range(1, 13):
        sid = f"{i:02d}"
        if sid in state["completed"]:
            c = state["completed"][sid]
            lines.append(f"| {sid} | {c.get('size_bytes',0)//1024} | {c.get('pass1_s',0)} | {c.get('pass2_s',0)} | `{c.get('routing','')}` |")
        else:
            lines.append(f"| {sid} | FAILED | - | - | `{state['failed'].get(sid,'unknown')[:60]}` |")

    report_md = os.path.join(fb_dir, "final_12shots_report.md")
    with open(report_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    # Push to GitHub (retry up to 3 times with pull --rebase in case bridge pushed simultaneously)
    for attempt in range(1, 4):
        try:
            subprocess.run(["git", "pull", "--rebase", "origin", "main"], cwd=REPO_DIR, capture_output=True, text=True)
            subprocess.run(
                ["git", "add", "comfyui_feedback/final_12shots_report.md", "comfyui_feedback/final_12shots_report.json", "comfyui_feedback/previews_final_12shots"],
                cwd=REPO_DIR, check=True, capture_output=True, text=True,
            )
            msg = f"chore(comfyui-final): 12-shot 480p live-action COMPLETE ({len(state['completed'])}/12) - ready for QA"
            subprocess.run(["git", "commit", "-m", msg], cwd=REPO_DIR, capture_output=True, text=True)
            r = subprocess.run(["git", "push", "origin", "main"], cwd=REPO_DIR, capture_output=True, text=True)
            if r.returncode == 0:
                log("Successfully pushed final 12-shot completion notification to GitHub!")
                return
            log(f"[WARN] git push attempt {attempt} failed: {r.stderr}")
        except Exception as e:
            log(f"[WARN] git notify attempt {attempt} exception: {e}")
        time.sleep(5)


def main():
    with open(PID_FILE, "w", encoding="utf-8") as f:
        f.write(str(os.getpid()))

    log("=== FINAL 12-SHOT FROM-SCRATCH 480P WORKER STARTED ===")
    input_dir = os.path.join(COMFY_DIR, "input")
    for i in range(1, 13):
        src = os.path.join(KF_SOURCE_DIR, f"kf_{i:02d}.png")
        dst = os.path.join(input_dir, f"final_kf_{i:02d}.png")
        if not os.path.exists(src):
            raise FileNotFoundError(f"Missing verified keyframe: {src}")
        shutil.copy2(src, dst)
    log("Force-copied all 12 verified glasses keyframes -> D:\\ComfyUI\\input\\final_kf_01..12.png")

    wf_path = os.path.join(COMFY_DIR, "workflows", "wan22_local_i2v_api.json")
    with open(wf_path, "r", encoding="utf-8") as f:
        template_wf = json.load(f)

    state = {
        "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "pid": os.getpid(),
        "version": "final_12shots_glasses_split_lipsync",
        "status": "running",
        "current_shot": None,
        "completed": {},
        "failed": {},
    }
    save_progress(state)

    for shot in SHOTS:
        sid = shot["id"]
        final_mp4 = os.path.join(FINAL_DIR, f"shot_{sid}.mp4")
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

            p2_s, routing = process_split_latentsync(raw_mp4, shot, final_mp4)
            extract_preview(final_mp4, os.path.join(PREV_DIR, f"shot_{sid}_mid.png"), frac=0.5)

            state["completed"][sid] = {
                "final_mp4": final_mp4,
                "size_bytes": os.path.getsize(final_mp4),
                "pass1_s": round(p1_s, 1),
                "pass2_s": round(p2_s, 1),
                "routing": routing,
                "finished_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            }
            save_progress(state)
            log(f"=== Shot {sid} COMPLETE ({os.path.getsize(final_mp4)} B | {routing}) ===")
        except Exception as e:
            log(f"[ERROR] Shot {sid} failed: {e}\n{traceback.format_exc()}")
            state["failed"][sid] = str(e)
            save_progress(state)

    build_contact_sheet(PREV_DIR, os.path.join(PREV_DIR, "all_12shots_contact_sheet.png"))
    state["current_shot"] = None
    state["status"] = "done" if not state["failed"] else "done_with_errors"
    state["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    save_progress(state)
    log(f"=== ALL 12 SHOTS FINISHED ({len(state['completed'])}/12) -> NOTIFYING GITHUB ===")
    notify_github(state)


if __name__ == "__main__":
    main()

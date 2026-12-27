import json
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request

COMFY_URL = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188").rstrip("/")
COMFY_DIR = os.environ.get("COMFYUI_DIR", r"D:\ComfyUI")
REPO_DIR = os.environ.get("COMFYUI_REPO_DIR", r"C:\Users\37510\.gemini\antigravity\scratch\gemini-chat")
FEEDBACK_DIR = os.environ.get("COMFYUI_FEEDBACK_DIR", os.path.join(REPO_DIR, "comfyui_feedback"))
PREVIEWS_DIR = os.path.join(FEEDBACK_DIR, "previews")
os.makedirs(PREVIEWS_DIR, exist_ok=True)

OUT_ROOT = os.path.join(COMFY_DIR, "output", "live_action_480p_final")
WORK_DIR = os.path.join(OUT_ROOT, "work")
FINAL_DIR = os.path.join(OUT_ROOT, "final")
MASTER_MP4 = os.path.join(OUT_ROOT, "he_nvpengyou_liao_ai_live_action_final.mp4")
REPO_MASTER_MP4 = os.path.join(REPO_DIR, "output", "he_nvpengyou_liao_ai_live_action_final.mp4")


def find_bin(name):
    p = shutil.which(name)
    if p:
        return p
    cand = os.path.join(COMFY_DIR, "venv", "Scripts", f"{name}.exe")
    if os.path.exists(cand):
        return cand
    raise FileNotFoundError(f"{name} not found in PATH or {cand}")


FFMPEG = find_bin("ffmpeg")
FFPROBE = find_bin("ffprobe")


def run_cmd(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"Command failed ({r.returncode}): {' '.join(cmd[:8])}\n{r.stderr[-600:]}")
    return r


def get_duration(mp4_path):
    r = run_cmd([
        FFPROBE, "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        mp4_path,
    ])
    return float(r.stdout.strip())


def http_get_json_retry(path, retries=5):
    last_err = None
    for _ in range(retries):
        try:
            with urllib.request.urlopen(f"{COMFY_URL}{path}", timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            last_err = e
            time.sleep(3.0)
    raise last_err


def queue_prompt(workflow):
    payload = json.dumps({"prompt": workflow}).encode("utf-8")
    req = urllib.request.Request(
        f"{COMFY_URL}/prompt",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def wait_for_prompt(prompt_id, timeout_s=1200):
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        hist = http_get_json_retry(f"/history/{prompt_id}")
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
    for node_out in outputs.values():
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


def patch_shot01_seg0():
    print("=== 1. Patching Shot 01 seg0 (Left-Half Boy LatentSync 0.00s-4.28s) ===")
    s1_work = os.path.join(WORK_DIR, "shot_01")
    seg0_v = os.path.join(s1_work, "seg0_left_v.mp4")
    seg0_a = os.path.join(s1_work, "seg0_left_a.wav")
    seg0_crop = os.path.join(s1_work, "seg0_left_crop.mp4")
    seg1_done = os.path.join(s1_work, "seg1_right_done.mp4")
    seg0_done = os.path.join(s1_work, "seg0_left_done_patched.mp4")
    shot01_final = os.path.join(FINAL_DIR, "shot_01.mp4")

    for p in (seg0_v, seg0_a, seg0_crop, seg1_done):
        if not os.path.exists(p):
            raise FileNotFoundError(f"Missing Shot 01 intermediate file: {p}")

    wf_ls = {
        "1": {
            "class_type": "VHS_LoadVideoPath",
            "inputs": {
                "video": seg0_crop,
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
                "audio_file": seg0_a,
                "seek_seconds": 0,
                "duration": 0,
            },
        },
        "3": {
            "class_type": "LatentSyncNode",
            "inputs": {
                "images": ["1", 0],
                "audio": ["2", 0],
                "seed": 30199,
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
                "filename_prefix": "live_action_480p_final/ls/s01_seg0_left_patch",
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
    print(f"Queued Shot 01 seg0 patch prompt_id={pid}")
    hist, dur = wait_for_prompt(pid, timeout_s=1200)
    ls_half = find_video_in_outputs(hist)
    print(f"Shot 01 seg0 LatentSync DONE in {dur:.1f}s -> {ls_half}")

    # Overlay inner 240px left half back onto untouched seg0_v
    fc = "[1:v]scale=256:832,crop=240:832:0:0[half];[0:v][half]overlay=0:0:shortest=1[v]"
    run_cmd([
        FFMPEG, "-y", "-i", seg0_v, "-i", ls_half, "-i", seg0_a,
        "-filter_complex", fc,
        "-map", "[v]", "-map", "2:a:0",
        "-r", "25", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-shortest",
        seg0_done,
    ])

    # Re-concat patched seg0 + already-synced seg1 + -1.5dB headroom
    run_cmd([
        FFMPEG, "-y", "-i", seg0_done, "-i", seg1_done,
        "-filter_complex", "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a];[a]volume=-1.5dB[aout]",
        "-map", "[v]", "-map", "[aout]",
        "-r", "25", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        shot01_final,
    ])
    print(f"Patched Shot 01 saved: {shot01_final} ({os.path.getsize(shot01_final)} B)")


def fmt_ass_time(sec):
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60.0
    return f"{h}:{m:02d}:{s:05.2f}"


def build_final_master():
    print("\n=== 2. Building Final 1080x1920 Live-Action Master MP4 (Subtitles + Shot 04 Pause + Shot 12 B&W Freeze) ===")
    build_dir = os.path.join(WORK_DIR, "master_build")
    os.makedirs(build_dir, exist_ok=True)

    # Normalize each shot to uniform 1080x1920 @ 25fps + 44100Hz stereo audio (Shot 04 +0.5s freeze, Shot 12 +1.5s B&W freeze)
    norm_clips = []
    shot_durs = {}
    for i in range(1, 13):
        sid = f"{i:02d}"
        src = os.path.join(FINAL_DIR, f"shot_{sid}.mp4")
        if not os.path.exists(src):
            raise FileNotFoundError(f"Missing final shot: {src}")
        dst = os.path.join(build_dir, f"norm_{sid}.mp4")
        raw_dur = get_duration(src)

        if i == 4:
            # Add 0.5s comedic stunned freeze at end of Shot 04
            run_cmd([
                FFMPEG, "-y", "-i", src,
                "-vf", "scale=1080:1920:flags=lanczos,tpad=stop_mode=clone:stop_duration=0.5",
                "-af", "apad=pad_dur=0.5",
                "-r", "25", "-t", f"{raw_dur + 0.5:.3f}",
                "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k",
                dst,
            ])
        elif i == 12:
            # 2.56s color push-in + 1.50s B&W freeze-frame (silent)
            color_part = os.path.join(build_dir, "s12_color.mp4")
            bw_part = os.path.join(build_dir, "s12_bw.mp4")
            last_png = os.path.join(build_dir, "s12_last.png")
            run_cmd([
                FFMPEG, "-y", "-i", src,
                "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                "-map", "0:v:0", "-map", "1:a:0",
                "-vf", "scale=1080:1920:flags=lanczos",
                "-r", "25", "-shortest",
                "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k",
                color_part,
            ])
            run_cmd([
                FFMPEG, "-y", "-sseof", "-0.12", "-i", color_part,
                "-vframes", "1", "-q:v", "2", last_png,
            ])
            run_cmd([
                FFMPEG, "-y", "-loop", "1", "-i", last_png,
                "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                "-t", "1.50",
                "-vf", "hue=s=0,eq=contrast=1.08:brightness=-0.03",
                "-r", "25", "-shortest",
                "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k",
                bw_part,
            ])
            run_cmd([
                FFMPEG, "-y", "-i", color_part, "-i", bw_part,
                "-filter_complex", "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]",
                "-map", "[v]", "-map", "[a]",
                "-r", "25", "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k",
                dst,
            ])
        else:
            run_cmd([
                FFMPEG, "-y", "-i", src,
                "-vf", "scale=1080:1920:flags=lanczos",
                "-r", "25",
                "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "128k",
                dst,
            ])
        d = get_duration(dst)
        shot_durs[sid] = (raw_dur, d)
        norm_clips.append(dst)
        print(f"  Norm Shot {sid}: {d:.3f}s")

    # Concat all 12 normalized clips into clean intermediate master (no subtitles yet)
    concat_list = os.path.join(build_dir, "concat.txt")
    with open(concat_list, "w", encoding="utf-8") as f:
        for p in norm_clips:
            f.write(f"file '{p.replace(os.sep, '/')}'\n")

    nosub_mp4 = os.path.join(build_dir, "master_nosub.mp4")
    run_cmd([
        FFMPEG, "-y", "-f", "concat", "-safe", "0", "-i", concat_list,
        "-c", "copy", nosub_mp4,
    ])

    # Build frame-accurate manually line-wrapped CJK ASS subtitles
    # (shot_id, start_frac_of_raw, end_frac_of_raw, style, text)
    sub_specs = [
        ("01", 0.00, 0.75, "Sub", "宝宝，我刚看个文章，\\N以后超级AI根本不会杀害人类。"),
        ("01", 0.76, 1.00, "Sub", "那它干嘛？"),
        ("02", 0.00, 0.56, "Sub", "它会把人类当成动物园里的黑猩猩，\\N关起来养供它们观赏！"),
        ("02", 0.56, 0.84, "Sub", "不要，我不要做黑猩猩。"),
        ("03", 0.00, 1.00, "Sub", "我要做长颈鹿。"),
        ("04", 0.00, 0.98, "Sub", "啊？什么？"),
        ("05", 0.00, 0.42, "Sub", "不是，重点是长颈鹿吗？！"),
        ("05", 0.42, 1.00, "Sub", "黑猩猩只是打比方，\\N我是说人类会被关在笼子里！"),
        ("06", 0.00, 0.46, "Sub", "关在笼子里……那还用上班吗？"),
        ("06", 0.46, 1.00, "Sub", "呃……那应该不用吧，\\NAI会管饭的。"),
        ("07", 0.00, 0.45, "Sub", "那还有这好事？！\\N不用上班包吃包住，"),
        ("07", 0.45, 1.00, "Sub", "每天就负责美美地吃树叶，\\N还不会胖！"),
        ("08", 0.00, 1.00, "Sub", "哎，那你帮我问问AI，\\N长颈鹿馆给装空调不？"),
        ("09", 0.00, 0.56, "Sub", "行行行，你是带空调的长颈鹿。\\N那被AI关起来养，我是什么？"),
        ("09", 0.56, 1.00, "Sub", "你刚才自己不是说了吗？\\N黑猩猩啊。"),
        ("10", 0.00, 0.30, "Sub", "啊？！凭啥你是长颈鹿\\N我是黑猩猩？！"),
        ("10", 0.30, 0.65, "Sub", "你看你平时往沙发上一瘫、\\N头发乱糟糟的样子，"),
        ("10", 0.65, 1.00, "Sub", "AI根本不用驯化，\\N直接丢进去就能开门营业了！"),
        ("11", 0.00, 0.42, "Sub", "放心啦，我就在隔壁长颈鹿馆。"),
        ("11", 0.42, 1.00, "Sub", "平时闲着没事，我伸长脖子看看你，\\N顺便给你丢根香蕉。"),
    ]

    # Compute exact timeline offset per shot
    offsets = {}
    cur = 0.0
    for i in range(1, 13):
        sid = f"{i:02d}"
        offsets[sid] = cur
        cur += shot_durs[sid][1]
    total_dur = cur

    ass_lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1080",
        "PlayResY: 1920",
        "WrapStyle: 2",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Sub,Microsoft YaHei,58,&H00FFFFFF,&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,1,0,1,4,2,2,60,60,210,1",
        "Style: FreezeFX,Microsoft YaHei,74,&H0000E5FF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,2,0,1,5,3,2,60,60,300,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for sid, f0, f1, style, text in sub_specs:
        base_t = offsets[sid]
        raw_d = shot_durs[sid][0]
        t0 = base_t + raw_d * f0
        t1 = base_t + raw_d * f1
        ass_lines.append(f"Dialogue: 0,{fmt_ass_time(t0)},{fmt_ass_time(t1)},{style},,0,0,0,,{text}")

    # Shot 12 B&W freeze comic caption
    s12_bw_start = offsets["12"] + shot_durs["12"][0]
    s12_bw_end = total_dur
    ass_lines.append(f"Dialogue: 0,{fmt_ass_time(s12_bw_start)},{fmt_ass_time(s12_bw_end)},FreezeFX,,0,0,0,,我成黑猩猩了？！")

    ass_path = os.path.join(build_dir, "subtitles.ass")
    with open(ass_path, "w", encoding="utf-8-sig") as f:
        f.write("\n".join(ass_lines) + "\n")

    # Burn ASS subtitles into final 1080x1920 master MP4 (use cwd=build_dir so ass=subtitles.ass avoids Windows drive-colon escaping issues!)
    r = subprocess.run(
        [
            FFMPEG, "-y", "-i", nosub_mp4,
            "-vf", "ass=subtitles.ass",
            "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-movflags", "+faststart",
            MASTER_MP4,
        ],
        cwd=build_dir,
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        raise RuntimeError(f"Subtitle burn failed:\n{r.stderr[-600:]}")

    os.makedirs(os.path.dirname(REPO_MASTER_MP4), exist_ok=True)
    shutil.copy2(MASTER_MP4, REPO_MASTER_MP4)

    final_dur = get_duration(MASTER_MP4)
    final_mb = os.path.getsize(MASTER_MP4) / (1024 * 1024)
    print(f"\n=== FINAL LIVE-ACTION MASTER MP4 READY ===")
    print(f"  Path 1: {MASTER_MP4}")
    print(f"  Path 2: {REPO_MASTER_MP4}")
    print(f"  Duration: {final_dur:.2f}s | Size: {final_mb:.2f} MB | Resolution: 1080x1920 @ 25fps | Zero BGM")

    # Extract 4 QA verification frames to comfyui_feedback/previews/
    qa_points = [
        ("final_qa_01_shot01_boy_sync.png", offsets["01"] + 2.0),
        ("final_qa_02_shot03_giraffe.png", offsets["03"] + 0.5),
        ("final_qa_03_shot07_clap.png", offsets["07"] + 3.0),
        ("final_qa_04_shot12_bw_freeze.png", total_dur - 0.5),
    ]
    for fname, ts in qa_points:
        out_png = os.path.join(PREVIEWS_DIR, fname)
        run_cmd([FFMPEG, "-y", "-ss", f"{ts:.2f}", "-i", MASTER_MP4, "-vframes", "1", "-q:v", "2", out_png])
        print(f"  Saved QA preview: {out_png}")


def main():
    patch_shot01_seg0()
    build_final_master()


if __name__ == "__main__":
    main()

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

COMFY_URL = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188").rstrip("/")
COMFY_DIR = os.environ.get("COMFYUI_DIR", r"D:\ComfyUI")
REPO_DIR = os.environ.get("COMFYUI_REPO_DIR", os.getcwd())
OUT_ROOT = os.path.join(COMFY_DIR, "output", "live_action_480p_final")


def post_json(path, data=None):
    body = json.dumps(data or {}).encode("utf-8")
    req = urllib.request.Request(
        f"{COMFY_URL}{path}",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status
    except Exception as e:
        return str(e)


def kill_old_workers():
    for folder in ("live_action_480p", "live_action_480p_glasses", "live_action_480p_final"):
        pf = os.path.join(COMFY_DIR, "output", folder, "worker.pid")
        if os.path.exists(pf):
            try:
                pid = open(pf, "r", encoding="utf-8").read().strip()
                if pid.isdigit():
                    r = subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True, text=True)
                    print(f"Stop old worker ({folder} PID {pid}): {r.stdout.strip() or r.stderr.strip()}")
            except Exception as e:
                print(f"Skip {pf}: {e}")
    print("Clear ComfyUI queue:", post_json("/queue", {"clear": True}))
    print("Interrupt ComfyUI current job:", post_json("/interrupt", {}))
    time.sleep(2.0)


def main():
    kill_old_workers()

    # Fresh clean start from scratch
    if os.path.exists(OUT_ROOT):
        shutil.rmtree(OUT_ROOT, ignore_errors=True)
    os.makedirs(OUT_ROOT, exist_ok=True)

    worker_script = os.path.join(REPO_DIR, "scripts", "batch_worker_12shots_final.py")
    log_file = os.path.join(OUT_ROOT, "batch_worker.log")
    if not os.path.exists(worker_script):
        raise FileNotFoundError(f"Worker script not found: {worker_script}")

    flags = (subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP) if os.name == "nt" else 0
    env = os.environ.copy()
    env["COMFYUI_REPO_DIR"] = REPO_DIR
    env["COMFYUI_DIR"] = COMFY_DIR
    env["COMFYUI_URL"] = COMFY_URL

    log_fh = open(log_file, "a", encoding="utf-8")
    proc = subprocess.Popen(
        [sys.executable, worker_script],
        cwd=COMFY_DIR,
        env=env,
        stdout=log_fh,
        stderr=subprocess.STDOUT,
        creationflags=flags,
        close_fds=True,
    )
    time.sleep(3.0)
    alive = proc.poll() is None
    print("=== LAUNCHED FINAL 12-SHOT FROM-SCRATCH WORKER ===")
    print(f"  PID: {proc.pid}")
    print(f"  Alive after 3s: {alive}")
    print(f"  Output dir: {OUT_ROOT}\\final\\shot_01.mp4 .. shot_12.mp4")
    print(f"  Log: {log_file}")
    print(f"  Auto-GitHub notify on completion: comfyui_feedback/final_12shots_report.md + previews_final_12shots/all_12shots_contact_sheet.png")
    if not alive:
        print(f"  [ERROR] Exited early with code {proc.returncode}")
        sys.exit(1)


if __name__ == "__main__":
    main()

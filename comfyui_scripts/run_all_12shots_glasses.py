import os
import subprocess
import sys
import time

REPO_DIR = os.environ.get("COMFYUI_REPO_DIR", os.getcwd())
COMFY_DIR = os.environ.get("COMFYUI_DIR", r"D:\ComfyUI")
OUT_ROOT = os.path.join(COMFY_DIR, "output", "live_action_480p_glasses")
os.makedirs(OUT_ROOT, exist_ok=True)

WORKER_SCRIPT = os.path.join(REPO_DIR, "scripts", "batch_worker_12shots.py")
LOG_FILE = os.path.join(OUT_ROOT, "batch_worker.log")


def main():
    if not os.path.exists(WORKER_SCRIPT):
        raise FileNotFoundError(f"Worker script not found: {WORKER_SCRIPT}")

    py_exe = sys.executable
    flags = 0
    if os.name == "nt":
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP

    log_fh = open(LOG_FILE, "a", encoding="utf-8")
    proc = subprocess.Popen(
        [py_exe, WORKER_SCRIPT],
        cwd=COMFY_DIR,
        stdout=log_fh,
        stderr=subprocess.STDOUT,
        creationflags=flags,
        close_fds=True,
    )
    time.sleep(3.0)
    alive = proc.poll() is None
    print("Launched GLASSES + ANTI-CAMERA-GAZE 12-shot batch worker:")
    print(f"  PID: {proc.pid}")
    print(f"  Alive after 3s: {alive}")
    print(f"  Keyframes source: D:\\ComfyUI\\output\\blender_assets\\keyframes -> input\\glasses_kf_01..12.png")
    print(f"  Output dir: {OUT_ROOT}")
    print(f"  Log: {LOG_FILE}")
    if not alive:
        print(f"  [ERROR] Worker exited early with code {proc.returncode}. Check {LOG_FILE}")
        sys.exit(1)


if __name__ == "__main__":
    main()

import json
import os
import subprocess
import urllib.request

COMFY_URL = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188").rstrip("/")
COMFY_DIR = os.environ.get("COMFYUI_DIR", r"D:\ComfyUI")
OUT_ROOT = os.path.join(COMFY_DIR, "output", "live_action_480p_final")
PROG = os.path.join(OUT_ROOT, "progress.json")
LOG = os.path.join(OUT_ROOT, "batch_worker.log")
PID_FILE = os.path.join(OUT_ROOT, "worker.pid")


def main():
    if os.path.exists(PID_FILE):
        pid = open(PID_FILE, "r", encoding="utf-8").read().strip()
        r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}"], capture_output=True, text=True)
        alive = pid in r.stdout
        print(f"Worker PID {pid} alive: {alive}")
    else:
        print("No worker.pid found.")

    try:
        with urllib.request.urlopen(f"{COMFY_URL}/queue", timeout=10) as resp:
            q = json.loads(resp.read().decode("utf-8"))
        print(f"ComfyUI /queue: running={len(q.get('queue_running', []))}, pending={len(q.get('queue_pending', []))}")
    except Exception as e:
        print(f"ComfyUI /queue error: {e}")

    if os.path.exists(PROG):
        print("\n=== progress.json ===")
        print(open(PROG, "r", encoding="utf-8").read())
    else:
        print("\nprogress.json not found yet.")

    if os.path.exists(LOG):
        lines = open(LOG, "r", encoding="utf-8", errors="replace").readlines()
        print("\n=== batch_worker.log (last 25 lines) ===")
        print("".join(lines[-25:]))


if __name__ == "__main__":
    main()

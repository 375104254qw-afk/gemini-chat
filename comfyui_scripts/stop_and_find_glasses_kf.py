import json
import os
import signal
import subprocess
import urllib.request

COMFY_URL = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188").rstrip("/")
COMFY_DIR = os.environ.get("COMFYUI_DIR", r"D:\ComfyUI")
PID_FILE = os.path.join(COMFY_DIR, "output", "live_action_480p", "worker.pid")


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


def main():
    print("=== 1. Stopping batch_worker_12shots.py & ComfyUI queue ===")
    if os.path.exists(PID_FILE):
        with open(PID_FILE, "r", encoding="utf-8") as f:
            pid = f.read().strip()
        print(f"Found worker PID: {pid}")
        if os.name == "nt":
            r = subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True, text=True)
            print("taskkill:", r.stdout.strip(), r.stderr.strip())
        else:
            try:
                os.kill(int(pid), signal.SIGTERM)
            except Exception as e:
                print("kill err:", e)
    else:
        print("No worker.pid found.")

    print("Clear ComfyUI queue:", post_json("/queue", {"clear": True}))
    print("Interrupt ComfyUI current job:", post_json("/interrupt", {}))

    print("\n=== 2. Searching for alternative keyframes / glasses ref images ===")
    roots = [
        os.path.join(COMFY_DIR, "assets"),
        os.path.join(COMFY_DIR, "input"),
        os.path.join(COMFY_DIR, "output"),
    ]
    for root in roots:
        if not os.path.exists(root):
            continue
        print(f"\n--- {root} ---")
        for dirpath, dirnames, filenames in os.walk(root):
            rel = os.path.relpath(dirpath, root)
            depth = 0 if rel == "." else rel.count(os.sep) + 1
            if depth > 2:
                dirnames[:] = []
                continue
            pngs = [fn for fn in filenames if fn.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))]
            if pngs:
                print(f"  [{rel}] ({len(pngs)} images): {sorted(pngs)[:15]}")


if __name__ == "__main__":
    main()

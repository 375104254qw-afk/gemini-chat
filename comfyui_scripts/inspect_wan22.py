"""
只读探测脚本 v2：读取本机已有的 wan22_local_i2v_api.json、LatentSync 节点参数以及 kf_01.png / tts_hybrid 路径。
"""
import json
import os
import urllib.request

comfy_dir = os.environ.get("COMFYUI_DIR", r"D:\ComfyUI")
comfy_url = os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188").rstrip("/")
repo_dir = os.environ.get("COMFYUI_REPO_DIR", "")

print("=== 1. wan22_local_i2v_api.json ===")
wf_path = os.path.join(comfy_dir, "workflows", "wan22_local_i2v_api.json")
if os.path.isfile(wf_path):
    with open(wf_path, "r", encoding="utf-8") as f:
        print(f.read())
else:
    print("NOT FOUND:", wf_path)

print("\n=== 2. 探测 kf_01.png 与 shot_01.wav 路径 ===")
home = os.path.expanduser("~")
search_roots = [
    os.path.join(comfy_dir, "input"),
    os.path.join(comfy_dir, "assets"),
    os.path.join(comfy_dir, "output"),
    repo_dir,
    os.path.join(home, "Desktop"),
    os.path.join(home, "Downloads"),
]
found_kf = []
for r in search_roots:
    if not r or not os.path.isdir(r):
        continue
    for dp, dns, fns in os.walk(r):
        depth = dp[len(r):].count(os.sep)
        if depth > 4:
            dns[:] = []
            continue
        if "kf_01.png" in fns:
            found_kf.append(os.path.join(dp, "kf_01.png"))
print("kf_01.png paths:", found_kf[:10])
print("tts_hybrid exists:", os.path.isfile(r"D:\ComfyUI\assets\tts_hybrid\shot_01.wav"))

print("\n=== 3. 探测 LatentSync / VHS 节点名称与必填参数 ===")
try:
    with urllib.request.urlopen(f"{comfy_url}/object_info", timeout=10) as resp:
        info = json.loads(resp.read().decode("utf-8"))
    for k in sorted(info.keys()):
        kl = k.lower()
        if "latentsync" in kl or "vhs_videocombine" in kl or "vhs_loadvideo" in kl or "vhs_loadaudio" in kl:
            req = list((info[k].get("input", {}).get("required", {}) or {}).keys())
            opt = list((info[k].get("input", {}).get("optional", {}) or {}).keys())
            print(f"  {k}: required={req} | optional={opt}")
except Exception as e:
    print("object_info err:", e)

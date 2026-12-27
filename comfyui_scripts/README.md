# ComfyUI 协作约定（Gemini 网页端 / App ↔ GitHub ↔ 本机 ComfyUI）

本目录用于接收 **Gemini 网页端 / App** 提交到 `375104254qw-afk/gemini-chat` 的 ComfyUI 任务文件，再由本机 `comfyui_bridge.mjs` 拉取并发送给本机 ComfyUI（默认 `http://127.0.0.1:8188`，目录 `D:\ComfyUI`）执行。

## 先看本机环境清单
提交工作流前，请先读取：
- `comfyui_feedback/env_info.md`（或 `env_info.json`）

里面记录了本机 GPU/显存、ComfyUI 版本、已安装模型、Custom Nodes 以及 `D:\ComfyUI\workflows\` 下已有的 API 工作流，**请仅使用清单里已有的模型和节点**。

## 提交规则（二选一）
1. **API 工作流 JSON（推荐）**：写入 `comfyui_scripts/latest.json`（或任意 `comfyui_scripts/*.json`），使用 ComfyUI API 格式（即节点 ID 为键的 JSON，或外包 `{"prompt": {...}}`）。
2. **Python 脚本**：写入 `comfyui_scripts/latest.py`（或任意 `comfyui_scripts/*.py`），桥接脚本会用 `D:\ComfyUI\venv\Scripts\python.exe` 运行，并注入环境变量：`COMFYUI_URL`、`COMFYUI_DIR`、`COMFYUI_FEEDBACK_DIR`、`COMFYUI_REPO_DIR`。

## 回传反馈目录
执行完成后，`comfyui_bridge.mjs` 会自动把结果写入 `comfyui_feedback/` 并推送回 GitHub：
- `comfyui_feedback/last_run.md` / `last_run.json`（状态、prompt_id、耗时、输出路径、报错信息）
- `comfyui_feedback/previews/`（生成的图片预览，<= 15 MB）

## 安全说明
- 本仓库为 **Public**，切勿写入任何 API Key、Token 或隐私信息。
- `start_comfyui_bridge.bat` 默认仅监听提醒；需要全自动执行请用 `start_comfyui_bridge_auto.bat` 或加 `--auto-run`。

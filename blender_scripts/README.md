# Blender 脚本协作约定（Gemini 网页端 / App → 本机 Blender）

本目录用于接收 **Gemini 网页端 / App** 提交到 GitHub 仓库 `375104254qw-afk/gemini-chat` 的 Blender Python 脚本，再由本机 `blender_bridge.mjs` 拉取并发送给本机 Blender（MCP 端口 `127.0.0.1:9876`）执行。

## 给 Gemini 的提交规则
1. **目标环境**：Blender `5.3.1`，使用标准 `bpy` API。
2. **文件位置**：把要执行的脚本写入本目录下的 **`blender_scripts/latest.py`**（覆盖更新），或在 `blender_scripts/` 下新建 `*.py` 文件。
3. **安全与可维护性**：
   - 不要调用 `sys.exit()` 或恢复出厂设置（`wm.read_factory_settings`）。
   - 不要包含任何 API Key、Token 或个人隐私（本仓库为 Public）。
   - 尽量在脚本末尾 `print(...)` 简短的执行结果（如创建的物体、位置、尺寸）。

## 本机运行方式
在仓库根目录运行：

```powershell
# 1) 检查本机 Blender MCP 是否在线
node blender_bridge.mjs ping

# 2) 拉取最新 main 并执行 blender_scripts/latest.py
node blender_bridge.mjs run

# 3) 执行指定脚本
node blender_bridge.mjs run blender_scripts/demo_scene.py

# 4) 持续监听 GitHub 新提交（默认仅提醒，更安全）
node blender_bridge.mjs watch --interval 5

# 5) 持续监听并自动执行新提交的 blender_scripts/*.py（确认信任来源时使用）
node blender_bridge.mjs watch --auto-run --interval 5
```

> 也可以直接双击根目录的 `start_blender_bridge.bat` 启动监听。

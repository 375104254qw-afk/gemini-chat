@echo off
title Gemini <-> GitHub <-> Blender Auto Bridge (2-Way Feedback)
cd /d "%~dp0"
echo [1/2] Running latest script and pushing feedback to GitHub...
"C:\Program Files\nodejs\node.exe" blender_bridge.mjs run
echo [2/2] Entering auto-watch mode (auto-run + auto-feedback)...
"C:\Program Files\nodejs\node.exe" blender_bridge.mjs watch --auto-run --interval 5
pause

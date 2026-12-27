@echo off
title Gemini <-> GitHub <-> ComfyUI Auto Bridge (2-Way Feedback)
cd /d "%~dp0"
echo Entering ComfyUI auto-watch mode (auto-run + auto-feedback)...
"C:\Program Files\nodejs\node.exe" comfyui_bridge.mjs watch --auto-run --interval 5
pause

@echo off
title Gemini <-> GitHub <-> ComfyUI Bridge (Notify Mode)
cd /d "%~dp0"
echo Starting ComfyUI Bridge (safe notify mode)...
echo Tip: use start_comfyui_bridge_auto.bat for automatic execution + feedback.
"C:\Program Files\nodejs\node.exe" comfyui_bridge.mjs watch --interval 5
pause

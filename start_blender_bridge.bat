@echo off
title Gemini -> GitHub -> Blender Bridge
cd /d "%~dp0"
echo Starting Gemini -> GitHub -> Blender Bridge...
echo Tip: add --auto-run to automatically execute newly pushed scripts.
"C:\Program Files\nodejs\node.exe" blender_bridge.mjs watch --interval 5
pause

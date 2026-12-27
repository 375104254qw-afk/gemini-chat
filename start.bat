@echo off
title Gemini Chat Server
cd /d "%~dp0"
start "" "http://127.0.0.1:3456"
"C:\Program Files\nodejs\node.exe" server.mjs
pause

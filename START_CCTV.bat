@echo off
cd /d "%~dp0"
if not exist "mediamtx.exe" (
  echo mediamtx.exe nahi mila. CAMERA_SETUP_HINDI.md ke steps follow karein.
  pause
  exit /b 1
)
if not exist "mediamtx.yml" (
  echo mediamtx.yml nahi mila. mediamtx.yml.example ko copy karke mediamtx.yml banayein aur RTSP URL bharein.
  pause
  exit /b 1
)
mediamtx.exe mediamtx.yml
pause

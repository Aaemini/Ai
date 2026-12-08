# Smart Dukaan AI V2 — Offline Starter (CP-E35A CCTV update)

## इस संस्करण में
- Local FastAPI + SQLite database
- मालिक/कर्मचारी login और role checks
- Product master, opening stock और low-stock alerts
- Stock adjustment log; sale, purchase, credit, payment और expense entries
- Customer credit balance
- Responsive dashboard
- CP Plus CP-E35A के लिए MediaMTX local live-view relay setup

## Windows 11 पर चलाएँ
Python 3.10+ install करें. Project folder में CMD खोलें:

```bat
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8000
```
Browser: http://127.0.0.1:8000

पहला login: `owner` / `ChangeMe123!`. यह demo password change सुविधा अभी नहीं देता; production से पहले security hardening जरूरी है।

## CP Plus CP-E35A CCTV
इस model के एक documented test report में VLC/ONVIF Device Manager से काम करने वाला RTSP format यह था:

```text
rtsp://CAMERA_USER:CAMERA_PASSWORD@CAMERA_IP:5543/live/channel1
```

पहले VLC में अपने camera IP और वास्तविक credentials से test करें। Firmware variation संभव है; अपने कैमरे में VLC सफल होने पर वही URL `mediamtx.yml` में डालें। पूरी हिंदी प्रक्रिया `CAMERA_SETUP_HINDI.md` में है। `mediamtx.yml.example` को copy करके `mediamtx.yml` बनाएं, Windows x64 MediaMTX release से `mediamtx.exe` रखें और `START_CCTV.bat` चलाएँ। Dashboard player: `http://127.0.0.1:8889/camera/`.

**सुरक्षा:** गलत password बार-बार न आजमाएँ; एक CP-E35A report में गलत first RTSP auth के बाद client IP block होने की बात है। RTSP credentials वाली `mediamtx.yml` निजी रखें और GitHub पर upload न करें। Camera port को internet पर forward न करें।

## Offline Voice और सीमाएँ
Offline voice अभी सक्रिय नहीं है; Vosk/whisper.cpp local model integration अलग काम है। Bluetooth mic Windows settings में pair करें। Item-wise billing/automatic stock decrement, camera AI object recognition/stock counting, GST invoice और production security hardening अभी शामिल नहीं हैं। यह localhost prototype है; daily `dukaan_v2.db` backup रखें।

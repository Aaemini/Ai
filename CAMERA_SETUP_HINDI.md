# Smart Dukaan AI — CP Plus CP-E35A Direct IP/Wi-Fi Camera Setup

यह गाइड **CP Plus CP-E35A, एक standalone IP/Wi-Fi camera** के लिए है। इंटरनेट की जरूरत नहीं; camera और Windows PC एक ही local router/network पर होने चाहिए।

## CP-E35A के लिए RTSP URL

इस exact model (CP-E35A) के एक documented user report में VLC और ONVIF Device Manager पर यह URL सफलतापूर्वक चला था:

```text
rtsp://CAMERA_USER:CAMERA_PASSWORD@CAMERA_IP:5543/live/channel1
```

इसलिए पहले इसी format को आजमाएँ:
- RTSP port: `5543`
- Stream path: `/live/channel1`
- `CAMERA_IP` को router/device list में मिले camera के local IP से बदलें।
- `CAMERA_USER` और `CAMERA_PASSWORD` को camera के वास्तविक local viewing credentials से बदलें। कोई default username/password मानकर न चलें।

**महत्वपूर्ण:** firmware/region के कारण settings बदल सकती हैं। यह model-specific reported working format है, manufacturer द्वारा हर firmware के लिए guaranteed URL नहीं। यदि आपके कैमरे में RTSP port/path अलग दिखता है तो camera settings/ONVIF discovery से वही लें।

## 1. Camera का IP पता करें
1. Camera को Wi-Fi से router में जोड़ें और Windows PC को उसी router से जोड़ें।
2. Router की connected devices/DHCP list या CP Plus app में CP-E35A का IP देखें (उदाहरण `192.168.1.50` केवल sample है)।
3. IP को router में DHCP reservation दें ताकि बार-बार न बदले।
4. Camera settings में RTSP/ONVIF सक्षम करें यदि toggle उपलब्ध हो। संभव हो तो अलग view-only user बनाएं।

## 2. पहले VLC में RTSP test करें
1. VLC Media Player खोलें → Media → Open Network Stream.
2. ऊपर दिया URL अपने IP और credentials के साथ डालें।
3. Play दबाकर live video देखें।
4. VLC में stream सफल होने के बाद ही MediaMTX में वही URL डालें।

**पासवर्ड सावधानी:** CP-E35A से संबंधित एक user report में गलत password के शुरुआती RTSP प्रयास के बाद client IP block होने की बात बताई गई। इसलिए password guess/repeated retries न करें। सही credentials camera app/settings से confirm करें; fail होने पर कुछ देर रुकें और camera/router की block list जाँचें।

## 3. MediaMTX Windows पर install करें
1. Official releases: https://github.com/bluenviron/mediamtx/releases
2. Windows x64 ZIP डाउनलोड करके extract करें। `mediamtx.exe` इस project folder में रखें।
3. `mediamtx.yml.example` की copy बनाकर उसका नाम `mediamtx.yml` रखें।
4. `mediamtx.yml` में `source:` line को VLC में सफल हुए उसी RTSP URL से बदलें। उदाहरण:

```yaml
paths:
  camera:
    source: rtsp://CAMERA_USER:CAMERA_PASSWORD@192.168.1.50:5543/live/channel1
    sourceOnDemand: yes
```

5. Password में `@`, `#`, `:` या `/` जैसे special characters हों तो URL में percent-encode करें। Credentials वाली `mediamtx.yml` किसी से share न करें और GitHub पर upload न करें।
6. `START_CCTV.bat` चलाएँ। Windows Firewall पूछे तो केवल Private network पर अनुमति दें।

## 4. Smart Dukaan AI में live video
1. एक CMD में Smart Dukaan AI चलाएँ:

```bat
.venv\Scripts\activate
uvicorn main:app --host 127.0.0.1 --port 8000
```

2. दूसरे CMD में `START_CCTV.bat` चलाएँ।
3. Browser में `http://127.0.0.1:8000` खोलकर login करें।
4. Dashboard के CP Plus camera panel में live player `http://127.0.0.1:8889/camera/` से video दिखाएगा। दोनों processes चालू रहने चाहिए।

## 5. Troubleshooting
- **VLC में stream नहीं खुलती:** पहले IP, RTSP enabled setting, port `5543`, path `/live/channel1`, credentials और camera-side block status जाँचें। गलत password बार-बार न डालें।
- **VLC चलता है, dashboard नहीं:** MediaMTX console error देखें; YAML indentation और `source:` URL ठीक करें। फिर `http://127.0.0.1:8889/camera/` सीधे खोलें।
- **काला video / codec issue:** Camera app में H.264 stream चुनें यदि उपलब्ध हो; कुछ browsers H.265 नहीं चलाते।
- **दूसरे मोबाइल पर नहीं दिखता:** यह setup localhost PC के लिए है। LAN multi-device access के लिए अलग secure host/WebRTC network configuration चाहिए।

## सुरक्षा और सीमाएँ
- RTSP credentials URL में plain text हो सकते हैं; YAML file private रखें।
- Port 5543 को internet पर port-forward न करें।
- Recording disabled है; यह केवल live view है।
- CCTV live feed अपने-आप माल पहचानता, गिनता या stock update नहीं करता। उसके लिए अलग computer-vision module और testing चाहिए।
- Camera का IP/RTSP URL सार्वजनिक chat या GitHub पर साझा न करें।

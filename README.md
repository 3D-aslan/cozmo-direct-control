# Cozmo Direct Control

**Control your Cozmo robot directly over WiFi — no Cozmo app or official SDK required.**

Built on [PyCozmo](https://github.com/zayfod/pycozmo), this project gives you full hardware-level control of Cozmo with an AI-powered personality, real-time keyboard/mouse driving, and a visual programming lab.

---

## 🎬 Demos

### 🧠 LLM Voice Chat — Speak to Cozmo, he talks back and follows commands

https://github.com/user-attachments/assets/61ea07bf-1b65-4cd7-a50a-5f3607554c10

### 🎮 Direct Drive — Keyboard + Mouse Control with Camera Feed

https://github.com/user-attachments/assets/4b4e400d-22bc-47d9-a8e9-916403b412a6

### 👁 Face Tracking — Cozmo follows your face

![Face Tracking Demo](Media/Cozmo%20face%20tracking.gif)

## ✨ Features

| Feature | Description |
|---------|-------------|
| **🎛 Control UI** | Central GUI with buttons for movement, speech, moods, face expressions, and original animations |
| **🧠 LLM Voice Chat** | Talk to Cozmo using Ollama (local) or Gemini (cloud) — he responds with speech, gestures, and actions |
| **🎮 Direct Drive** | Real-time keyboard + mouse control with camera feed, HUD, and voice passthrough |
| **🧪 Cozmo Lab** | Visual node-based programming (drag & drop actions, loops, speech triggers) |
| **👁 Face Tracking** | MediaPipe BlazeFace — Cozmo follows your face with head and wheels |
| **🗣 Robotic Speech** | Text-to-speech with tension-based pitch/speed/volume (calm → aggressive) |
| **🎭 Procedural Animations** | Body language that plays automatically during speech |

---

## 📋 Prerequisites

- **Python 3.10+** (tested on Windows)
- **WiFi connection to Cozmo** (connect to Cozmo's WiFi hotspot)
- **Windows** recommended (uses `pyttsx3` + `pythoncom` for TTS)
- **FFmpeg** for audio processing (see [FFmpeg Setup](#ffmpeg-setup))

---

## 🚀 Quick Start

### 1. Clone the repo
```bash
git clone https://github.com/3D-aslan/cozmo-direct-control.git
cd cozmo-direct-control
```

### 2. Install Python dependencies
```bash
pip install -r requirements.txt
```

### 3. Set up your configuration
```bash
copy .env.example .env
```
Edit `.env` with your settings (API keys, model preferences — see [LLM Setup](#llm-setup)).

### 4. Connect to Cozmo
1. Put Cozmo on the charger
2. Connect your PC to Cozmo's WiFi network (starts with `Cozmo_`)
3. Run the Control UI:
```bash
python control_UI.py
```
4. Click **"Connect to Cozmo"** — you're ready!

---

## 🧠 LLM Setup

Cozmo can chat with you using either a **local LLM** (Ollama) or **cloud LLM** (Google Gemini).

### Option A: Ollama (Local, Free, Private)
1. Install [Ollama](https://ollama.com)
2. Pull a model:
   ```bash
   ollama pull qwen2.5-coder:7b
   ```
3. Start ollama:
   ```bash
   ollama serve
   ```
4. In `.env`, set:
   ```
   OLLAMA_MODEL=qwen2.5-coder:7b
   OLLAMA_HOST=http://127.0.0.1:11434
   ```
   > **Tip:** You can use any Ollama model. Smaller models like `qwen2.5-coder:3b` are faster but less creative. Larger models like `llama3:8b` give better conversations.

### Option B: Google Gemini (Cloud, Fast)
1. Get a free API key at [Google AI Studio](https://aistudio.google.com/apikey)
2. In `.env`, set:
   ```
   GEMINI_API_KEY=your-key-here
   GEMINI_MODEL=gemini-2.5-flash
   ```

### Running LLM Modes
- **From Control UI:** Click **"🧠 Start Ollama"** or **"✨ Start Gemini"** after connecting
- **Standalone Ollama:** `python run_ollama.py`
- **Standalone Gemini:** `python run_gemini.py`

---

## 🤖 How the LLM Prompt Works

The LLM doesn't just chat — it **controls Cozmo's body** using a structured tag system defined in `COZMO_control.py`. The system prompt teaches the LLM to respond with special action tags that get parsed and executed in real-time.

### Action Tags

The LLM can use these tags in its responses:

| Tag | What it does | Example |
|-----|-------------|--------|
| `[speechX:text]` | Speak with tension X (1=calm, 10=angry). Controls pitch, speed, volume | `[speech8:Get away from me!]` |
| `[action:move:N]` | Move forward/backward N mm | `[action:move:500]` (forward 50cm) |
| `[action:turn_left:N]` | Turn left N degrees | `[action:turn_left:90]` |
| `[action:turn_right:N]` | Turn right N degrees | `[action:turn_right:180]` |
| `[action:arm:N]` | Raise/lower arm (0=down, 10=up) | `[action:arm:10]` |
| `[action:head:N]` | Look up/down (0=down, 10=up) | `[action:head:5]` |
| `[face_tracking:true/false]` | Toggle face tracking on/off | `[face_tracking:true]` |
| `[mood:TAG]` | Set mood animation (happy, angry, sad, idle, sleep, yawn) | `[mood:angry]` |

### Example LLM Response

When you say *"Move forward a little"*, the LLM might respond:
```
[mood:idle] [action:move:300] [speech5:Okay I am coming]
```
This gets parsed into: set mood to idle → drive 300mm forward → say "Okay I am coming" with tension 5.

### Customizing the Personality

Edit the `SYSTEM_PROMPT` variable in `COZMO_control.py` to change Cozmo's personality, behavior rules, and scenarios. You can:
- Change how Cozmo talks (short answers, long answers, specific vocabulary)
- Add scripted scenarios (e.g., "if the user asks X, respond with Y")
- Adjust the mood and tone (friendly, sarcastic, aggressive, etc.)
- Set memory rules for conversation history

---

## 📥 FFmpeg Setup

FFmpeg is required for the robotic voice processing (`pydub` dependency).

1. Download from [ffmpeg.org](https://ffmpeg.org/download.html) or [gyan.dev builds](https://www.gyan.dev/ffmpeg/builds/)
2. Place `ffmpeg.exe` and `ffprobe.exe` in the project root folder
3. Or add FFmpeg to your system PATH

---

## 🎭 Original Animations (Optional)

Cozmo has 900+ built-in animations (sleeping, dancing, reactions, etc.) stored in the Cozmo Android app. These are **optional** — the project works fully without them.

### How to get the animation files:
1. Download the Cozmo APK (search for `com.digitaldreamlabs.cozmo2` APK)
2. Extract/unzip the APK (it's just a ZIP file — rename to `.zip` and extract)
3. Find the `assets/cozmo_resources` folder inside
4. Copy the `cozmo_resources` folder to this project directory
   - Or set `COZMO_RESOURCE_DIR` in `.env` to point to wherever you placed it
5. In the Control UI, click **"📥 Load List"** to browse and play animations

---

## 📁 Project Structure

```
Cozmo Direct Control/
│
├── control_UI.py            # 🎛  Main GUI — launch everything from here
├── COZMO_control.py         # 🧠  LLM pipeline (prompt + parsing + actions)
├── run_gemini.py            # ✨  Standalone Gemini launcher
├── run_ollama.py            # 🧠  Standalone Ollama launcher
│
├── Keyboard Mause Control/
│   └── direct_drive.py      # 🎮  Real-time keyboard/mouse controller (Pygame)
│
├── LAB_Cozmo/               # 🧪  Visual programming system
│   ├── Lab_ui.py            #     Node editor UI (tkinter canvas)
│   ├── Lab_nodes.py         #     Node logic (head, arm, speech, loops)
│   └── Lab_speech.py        #     Voice command trigger for Lab nodes
│
├── animations/              # 🎭  Procedural animation modules
│   ├── head_anim.py         #     Head gestures per mood
│   ├── arm_anim.py          #     Arm gestures per mood
│   └── wheel_anim.py        #     Wheel movements per mood
│
├── face_tracker.py          # 👁  MediaPipe face detection + tracking
├── voice.py                 # 🗣  TTS → robotic voice processing
├── speech_anim.py           # 💃  Procedural body language during speech
├── Original_Animations.py   # 🎬  Play 900+ built-in Cozmo animations
├── robot_body.py            # 🤖  Simple movement helpers
│
├── .env.example             # ⚙️  Configuration template
├── requirements.txt         # 📦  Python dependencies
└── .gitignore               # 🚫  Files excluded from git
```

---

## 🏗 Architecture

```
                    ┌──────────────┐
                    │  control_UI  │  ← Central GUI
                    └──────┬───────┘
           ┌───────────────┼───────────────┐
           │               │               │
    ┌──────▼──────┐ ┌──────▼──────┐ ┌──────▼──────┐
    │ Direct Drive│ │ LLM Control │ │  Cozmo Lab  │
    │ (Pygame)    │ │ (Voice Chat)│ │ (Node Editor)│
    └─────────────┘ └──────┬──────┘ └─────────────┘
                           │
                    ┌──────▼──────┐
                    │COZMO_control│  ← Prompt + Parse + Execute
                    └──────┬──────┘
           ┌───────────────┼───────────────┐
           │               │               │
    ┌──────▼──────┐ ┌──────▼──────┐ ┌──────▼──────┐
    │    voice    │ │ speech_anim │ │face_tracker │
    │ (TTS+Robot) │ │(Body Lang.) │ │ (MediaPipe) │
    └─────────────┘ └─────────────┘ └─────────────┘
           │
    ┌──────▼──────┐
    │   pycozmo   │  ← WiFi → Cozmo hardware
    └─────────────┘
```

---

## ⚠️ Troubleshooting

| Problem | Solution |
|---------|----------|
| **Can't connect to Cozmo** | Make sure you're on Cozmo's WiFi and no other app is connected |
| **"GEMINI_API_KEY not set"** | Copy `.env.example` to `.env` and add your Gemini API key |
| **Ollama connection refused** | Run `ollama serve` first, then try again |
| **No audio / pydub error** | Make sure `ffmpeg.exe` is in the project folder or in your PATH |
| **"No module named X"** | Run `pip install -r requirements.txt` |
| **pyttsx3 COM error** | This is a Windows threading issue — the code handles it with `pythoncom.CoInitialize()` |

---

## 📄 License

This project uses [PyCozmo](https://github.com/zayfod/pycozmo) for direct hardware communication with Cozmo.

Cozmo is a trademark of Digital Dream Labs. This project is not affiliated with Digital Dream Labs.

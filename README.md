# 🗣️ Voice-to-Voice Chatbot with Web Search & FAQ Tools

![alt text](<Screenshot (125).png>)

A simple **Streamlit** app that converts your voice to text (**STT**), routes it through a small chatbot with tools (FAQ + Web Search), then speaks back the response (**TTS**).

## ✨ Features
- **Speech-to-Text (STT)**: Vosk (offline) or Whisper (optional)
- **Tools**:
  - **FAQ Tool**: local JSON knowledge
  - **Web Search Tool**: DuckDuckGo (no API key needed). Trigger with: `search: your topic`
- **Text-to-Speech (TTS)**: Coqui TTS model, with fallback to `pyttsx3` if Coqui isn't installed
- Upload audio files (WAV/MP3/M4A/OGG) **or** type directly

## 📦 Install (Python 3.10+ recommended)
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### Optional backends
- **Whisper STT** (heavier; GPU recommended): `pip install -U openai-whisper`
- **Coqui TTS**: `pip install TTS`
- **pyttsx3** (fallback TTS): `pip install pyttsx3`

> The app works with **Vosk + pyttsx3** only (all open-source), but quality is better with Coqui TTS and/or Whisper.

## ▶️ Run
```bash
streamlit run app.py
```
Open the local URL (typically http://localhost:8501).

## 🧠 Usage
- Speak or type **FAQ** like: *What is AI?* → answered from `faq.json`
- For live info: say or type `search: latest AI news`
- If no tool triggered, the bot replies with a friendly default.

## 🔧 Notes
- **Vosk model** (~50MB) downloads automatically on first use into `./models/`.
- If your audio isn't mono 16 kHz, Vosk path attempts basic conversion in Python. For better fidelity, preprocess with `ffmpeg`.
- Coqui TTS downloads the selected voice model at first run.
- On Windows, if `pyttsx3` can't save to WAV, run the terminal as Administrator.

## 📁 Project Layout
```
app.py
tools.py
chatbot.py
faq.json
models/          # auto-downloaded Vosk model goes here
requirements.txt
README.md
```

## 🔒 License
MIT

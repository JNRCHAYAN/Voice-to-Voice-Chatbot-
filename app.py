
import os
import io
import json
import time
import tempfile
from pathlib import Path

import streamlit as st
from tools import transcribe_audio, synthesize_tts, VOSK_AVAILABLE, WHISPER_AVAILABLE, COQUI_AVAILABLE, PYTTSX3_AVAILABLE
from chatbot import route

HERE = Path(__file__).parent.resolve()

st.set_page_config(page_title="Voice-to-Voice Chatbot", page_icon="🗣️", layout="centered")
st.title("🗣️ Voice-to-Voice Chatbot (STT + Tools + TTS)")

st.markdown("""
**Flow:** Upload/record audio → **STT** (speech-to-text) → **Chat logic & tools** (FAQ / Web search) → **TTS** (text-to-speech).
- Trigger web search by saying or typing: `search: your topic`
- FAQs are built-in.
""")

# Backend status
st.sidebar.header("Backends")
st.sidebar.write(f"STT Vosk: {'✅' if VOSK_AVAILABLE else '❌'}")
st.sidebar.write(f"STT Whisper: {'✅' if WHISPER_AVAILABLE else '❌'}")
st.sidebar.write(f"TTS Coqui: {'✅' if COQUI_AVAILABLE else '❌'}")
st.sidebar.write(f"TTS pyttsx3: {'✅' if PYTTSX3_AVAILABLE else '❌'}")

st.sidebar.header("Preferences")
stt_pref = st.sidebar.selectbox("STT preference", ["vosk", "whisper"])
tts_pref = st.sidebar.selectbox("TTS preference", ["coqui", "pyttsx3"])

# Load FAQ
with open(HERE / "faq.json", "r", encoding="utf-8") as f:
    FAQ = json.load(f)

st.header("🎤 Input Audio")
audio = st.file_uploader("Upload WAV/MP3/M4A audio", type=["wav", "mp3", "m4a", "ogg"])

# Optional: text box to test without audio
st.text_input("Or type your message here", key="typed_text", placeholder="e.g., search: latest AI news")

if st.button("Run Chat"):
    user_text = ""

    # If typed text provided, use that
    if st.session_state.get("typed_text"):
        user_text = st.session_state["typed_text"]
    elif audio is not None:
        # Save upload to temp WAV (transcribers handle several formats, but we'll normalize)
        with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as tmp:
            tmp_path = tmp.name
            tmp.write(audio.read())
        # Transcribe
        with st.spinner("Transcribing..."):
            user_text = transcribe_audio(tmp_path, prefer=stt_pref)
    else:
        st.warning("Please upload audio or type a message.")
        st.stop()

    st.subheader("📝 Recognized Text")
    st.write(user_text)

    # Route through chatbot logic
    with st.spinner("Thinking..."):
        reply = route(user_text, FAQ)

    st.subheader("🤖 Chatbot Reply")
    st.write(reply)

    # Synthesize TTS
    with st.spinner("Synthesizing speech..."):
        out_wav = os.path.join(tempfile.gettempdir(), f"tts_out_{int(time.time())}.wav")
        ok, msg = synthesize_tts(reply, out_wav, prefer=tts_pref)

    if ok:
        st.audio(out_wav)
        with open(out_wav, "rb") as f:
            st.download_button("Download reply audio", data=f.read(), file_name="reply.wav", mime="audio/wav")
    else:
        st.error(msg)

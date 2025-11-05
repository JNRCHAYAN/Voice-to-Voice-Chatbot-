
import os
import io
import json
import wave
import zipfile
import requests
import tempfile
from pathlib import Path
from typing import Optional, Tuple, List

# --- STT backends ---
# 1) Vosk (offline, lightweight)
try:
    import vosk  # pip install vosk
    VOSK_AVAILABLE = True
except Exception:
    VOSK_AVAILABLE = False

# 2) Whisper (optional)
try:
    import whisper  # pip install -U openai-whisper
    WHISPER_AVAILABLE = True
except Exception:
    WHISPER_AVAILABLE = False

# --- TTS backends ---
# 1) Coqui TTS (open-source)
try:
    from TTS.api import TTS  # pip install TTS
    COQUI_AVAILABLE = True
except Exception:
    COQUI_AVAILABLE = False

# 2) Fallback: pyttsx3 (offline system voices)
try:
    import pyttsx3  # pip install pyttsx3
    PYTTSX3_AVAILABLE = True
except Exception:
    PYTTSX3_AVAILABLE = False

# --- Web search ---
try:
    from duckduckgo_search import DDGS  # pip install duckduckgo-search
    DDG_AVAILABLE = True
except Exception:
    DDG_AVAILABLE = False

THIS_DIR = Path(__file__).parent.resolve()
MODELS_DIR = THIS_DIR / "models"

# -------------------------
# Web Search
# -------------------------
def ddg_search(query: str, max_results: int = 5) -> List[str]:
    if not DDG_AVAILABLE:
        return ["DuckDuckGo search library not installed. Install: pip install duckduckgo-search"]
    results = []
    with DDGS() as ddgs:
        for r in ddgs.text(query, max_results=max_results):
            title = r.get("title") or ""
            href = r.get("href") or ""
            body = r.get("body") or ""
            if title or body:
                snippet = f"{title}: {body}".strip(": ").strip()
                if href:
                    snippet += f" (Source: {href})"
                results.append(snippet)
    if not results:
        results = ["No results found. Try a different query."]
    return results

# -------------------------
# STT: Vosk
# -------------------------
VOSK_MODEL_URL = "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip"
VOSK_MODEL_DIRNAME = "vosk-model-small-en-us-0.15"

def ensure_vosk_model(model_dir: Path = MODELS_DIR / VOSK_MODEL_DIRNAME) -> Optional[Path]:
    try:
        model_dir.mkdir(parents=True, exist_ok=True)
        # If model already extracted (contains conf/model.conf), assume OK
        if (model_dir / "conf" / "model.conf").exists():
            return model_dir
        # Download and extract
        zip_path = MODELS_DIR / "vosk_small_en.zip"
        if not zip_path.exists():
            MODELS_DIR.mkdir(parents=True, exist_ok=True)
            resp = requests.get(VOSK_MODEL_URL, stream=True, timeout=120)
            resp.raise_for_status()
            with open(zip_path, "wb") as f:
                for chunk in resp.iter_content(chunk_size=1<<20):
                    if chunk:
                        f.write(chunk)
        # Extract
        with zipfile.ZipFile(zip_path, "r") as z:
            z.extractall(MODELS_DIR)
        # If extracted with top-level folder, move/normalize
        extracted = MODELS_DIR / VOSK_MODEL_DIRNAME
        if extracted.exists():
            return extracted
        # Try to guess the folder
        for p in MODELS_DIR.iterdir():
            if p.is_dir() and (p / "conf" / "model.conf").exists():
                return p
        return None
    except Exception as e:
        return None

def stt_transcribe_vosk(wav_path: str) -> str:
    if not VOSK_AVAILABLE:
        return "[STT] Vosk not available"
    model_path = ensure_vosk_model()
    if not model_path:
        return "[STT] Could not download/prepare Vosk model"
    wf = wave.open(wav_path, "rb")
    if wf.getnchannels() != 1 or wf.getsampwidth() != 2:
        # Convert to mono 16-bit 16k using simple python (requires ffmpeg for full generality, but we try basic fallback)
        import audioop
        # Read all frames, convert to mono
        frames = wf.readframes(wf.getnframes())
        if wf.getnchannels() == 2:
            frames = audioop.tomono(frames, wf.getsampwidth(), 0.5, 0.5)
        # Resample to 16k using audioop.ratecv
        converted, _ = audioop.ratecv(frames, 2, 1, wf.getframerate(), 16000, None)
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
        with wave.open(tmp.name, "wb") as wfo:
            wfo.setnchannels(1)
            wfo.setsampwidth(2)
            wfo.setframerate(16000)
            wfo.writeframes(converted)
        wf.close()
        wav_path = tmp.name
        wf = wave.open(wav_path, "rb")
    model = vosk.Model(str(model_path))
    rec = vosk.KaldiRecognizer(model, wf.getframerate())
    text = ""
    while True:
        data = wf.readframes(4000)
        if len(data) == 0:
            break
        if rec.AcceptWaveform(data):
            pass
    res = rec.FinalResult()
    try:
        import json as _json
        j = _json.loads(res)
        text = j.get("text", "")
    except Exception:
        text = res
    wf.close()
    return text.strip()

# -------------------------
# STT: Whisper (optional)
# -------------------------
def stt_transcribe_whisper(wav_path: str, model_name: str = "base") -> str:
    if not WHISPER_AVAILABLE:
        return "[STT] Whisper not available"
    model = whisper.load_model(model_name)
    result = model.transcribe(wav_path)
    return (result.get("text") or "").strip()

# -------------------------
# TTS: Coqui → wav
# -------------------------
def tts_speak_coqui(text: str, out_wav: str, model_name: str = "tts_models/en/ljspeech/tacotron2-DDC") -> Tuple[bool, str]:
    if not COQUI_AVAILABLE:
        return False, "Coqui TTS not installed"
    try:
        tts = TTS(model_name)
        tts.tts_to_file(text=text, file_path=out_wav)
        return True, out_wav
    except Exception as e:
        return False, f"Coqui error: {e}"

# -------------------------
# TTS: pyttsx3 → wav (fallback)
# -------------------------
def tts_speak_pyttsx3(text: str, out_wav: str) -> Tuple[bool, str]:
    if not PYTTSX3_AVAILABLE:
        return False, "pyttsx3 not installed"
    try:
        engine = pyttsx3.init()
        engine.save_to_file(text, out_wav)
        engine.runAndWait()
        return True, out_wav
    except Exception as e:
        return False, f"pyttsx3 error: {e}"

# -------------------------
# Orchestrators
# -------------------------
def transcribe_audio(wav_path: str, prefer: str = "vosk") -> str:
    if prefer == "whisper" and WHISPER_AVAILABLE:
        return stt_transcribe_whisper(wav_path)
    # default to vosk
    if VOSK_AVAILABLE:
        return stt_transcribe_vosk(wav_path)
    if WHISPER_AVAILABLE:
        return stt_transcribe_whisper(wav_path)
    return "[STT] No STT backend available. Install vosk or whisper."

def synthesize_tts(text: str, out_wav: str, prefer: str = "coqui") -> Tuple[bool, str]:
    if prefer == "coqui" and COQUI_AVAILABLE:
        ok, msg = tts_speak_coqui(text, out_wav)
        if ok:
            return ok, msg
    if PYTTSX3_AVAILABLE:
        return tts_speak_pyttsx3(text, out_wav)
    return False, "[TTS] No TTS backend available. Install TTS or pyttsx3."

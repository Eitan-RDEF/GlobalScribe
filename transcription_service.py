import os
import time
from typing import Optional
import streamlit as st
from openai import OpenAI
from dotenv import load_dotenv
from config import OPENAI_MODEL, OPENAI_TIMEOUT

# --------------------------------------------------
# Load environment variables from .env (OPENAI_API_KEY=...)
# --------------------------------------------------
load_dotenv()

# --------------------------------------------------
# OpenAI Client initialization
# --------------------------------------------------
def get_client() -> OpenAI:
    """
    Initialize and return an OpenAI client, ensuring the API key exists.
    """
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        st.error(
            "OPENAI_API_KEY is not set.\n\n"
            "Please create a `.env` file in the same folder as this app, and add:\n\n"
            "    OPENAI_API_KEY=your_api_key_here\n\n"
            "Then restart the app."
        )
        st.stop()

    return OpenAI(api_key=api_key)


# --------------------------------------------------
# Helper: transcribe a single chunk using GPT-4o-transcribe
# --------------------------------------------------
def transcribe_chunk(client: OpenAI, audio_file_path: str, language_hint: Optional[str], prompt: Optional[str] = None) -> str:
    """
    Transcribe a single audio chunk using GPT-4o-transcribe.

    :param client: OpenAI client instance
    :param audio_file_path: Path to the chunk's audio file
    :param language_hint: Optional language code (e.g. 'ru', 'en') or None
    :param prompt: Optional text to provide context (previous chunk's end)
    :return: Transcribed text
    """
    import io
    
    # Read file content
    with open(audio_file_path, "rb") as af:
        file_content = af.read()
    
    # Create file-like object from bytes
    audio_file_obj = io.BytesIO(file_content)
    audio_file_obj.name = os.path.basename(audio_file_path)
    
    # Transcribe using text format (simpler and more reliable)
    # Transcribe using text format (simpler and more reliable)
    max_retries = 3
    last_error = None
    
    for attempt in range(max_retries):
        try:
            transcription = client.audio.transcriptions.create(
                model=OPENAI_MODEL,
                file=audio_file_obj,
                language=language_hint,
                prompt=prompt,
                response_format="text",
                timeout=OPENAI_TIMEOUT,
            )
            return transcription
        except Exception as e:
            last_error = e
            if attempt < max_retries - 1:
                time.sleep(2 * (attempt + 1))  # Simple backoff
                # Reset file pointer for retry
                audio_file_obj.seek(0)
            else:
                raise last_error





# --------------------------------------------------
# Helper: Language selection mapping (UI -> language code)
# --------------------------------------------------
def get_language_hint_code(selection: str) -> Optional[str]:
    """
    Map the UI selection string to a language code (or None for auto-detect).
    """
    mapping = {
        "Russian (ru)": "ru",
        "English (en)": "en",
        "French (fr)": "fr",
        "German (de)": "de",
        "Spanish (es)": "es",
        "Italian (it)": "it",
        "Chinese (zh)": "zh",
        "Japanese (ja)": "ja",
        "Hebrew (he)": "he",
        "Kazakh (kk)": "kk",
        "Arabic (ar)": "ar",
        "Persian (fa)": "fa",
        "Turkish (tr)": "tr",
        "Korean (ko)": "ko",
        "Portuguese (pt)": "pt",
        "Hindi (hi)": "hi",
        "Dutch (nl)": "nl",
        "Indonesian (id)": "id",
        "Polish (pl)": "pl",
        "Ukrainian (uk)": "uk",
        "Swedish (sv)": "sv",
        "Vietnamese (vi)": "vi",
        "Thai (th)": "th",
        "Greek (el)": "el",
        "Czech (cs)": "cs",
        "Romanian (ro)": "ro",
        "Hungarian (hu)": "hu",
        "Danish (da)": "da",
        "Norwegian (no)": "no",
        "Finnish (fi)": "fi",
        "Tagalog (tl)": "tl",
        "Malay (ms)": "ms",
        "Urdu (ur)": "ur",
        "Tamil (ta)": "ta",
        "Swahili (sw)": "sw",
        "Bengali (bn)": "bn",
        "Punjabi (pa)": "pa",
        "Marathi (mr)": "mr",
        "Telugu (te)": "te",
        "Catalan (ca)": "ca",
        "Bulgarian (bg)": "bg",
        "Croatian (hr)": "hr",
        "Serbian (sr)": "sr",
        "Slovak (sk)": "sk",
        "Lithuanian (lt)": "lt",
        "Latvian (lv)": "lv",
        "Estonian (et)": "et",
    }
    if selection == "Auto-detect":
        return None
    return mapping.get(selection, None)

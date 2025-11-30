import os
import tempfile
from typing import List, Tuple
from pathlib import Path

import streamlit as st
from pydub import AudioSegment
from pydub.utils import which
from dotenv import load_dotenv

# Try to import toml (use tomli/tomli_w for Python 3.11+, otherwise toml)
try:
    import tomli as toml_read
    import tomli_w as toml_write
    USE_TOMLI = True
except ImportError:
    import toml
    USE_TOMLI = False

# Load environment variables from .env file
load_dotenv()

# Configure FFmpeg paths for both development and frozen app modes
import ffmpeg_config
ffmpeg_config.configure_pydub_ffmpeg()

# Import from new modules
from config import (
    CHUNK_TARGET_SEC,
    CHUNK_OVERLAP_SEC,
    MAX_CHUNK_MB,
    COMPRESSED_BITRATE,
)
from audio_processing import (
    load_audio_from_upload,
    compute_chunks,
    get_audio_duration_fast,
)
from transcription_service import (
    get_client,
    transcribe_chunk,
    get_language_hint_code,
)
from document_writer import build_combined_doc, save_stitched_doc
from stitching_service import stitch_transcripts


# --------------------------------------------------
# Streamlit App
# --------------------------------------------------
st.set_page_config(page_title="Audio to Transcript", page_icon="🎧")
st.markdown(
    "<h1 style='text-align: center;'>🎧 Global Scribe: AI Transcription for Large Audio/Video Files</h1>",
    unsafe_allow_html=True
)

# Check if FFmpeg is installed and accessible
def check_ffmpeg():
    """Check if FFmpeg is installed and accessible in PATH or bundled."""
    import sys
    
    if getattr(sys, 'frozen', False):
        # Running as frozen executable - check if bundled FFmpeg exists
        ffmpeg_path = ffmpeg_config.get_ffmpeg_path()
        ffprobe_path = ffmpeg_config.get_ffprobe_path()
        return os.path.exists(ffmpeg_path) and os.path.exists(ffprobe_path)
    else:
        # Running in development - check system PATH
        ffmpeg_path = which("ffmpeg")
        ffprobe_path = which("ffprobe")
        return ffmpeg_path is not None and ffprobe_path is not None

if not check_ffmpeg():
    st.error(
        "🚫 **FFmpeg Not Found**\n\n"
        "This application requires **FFmpeg** to process audio and video files, "
        "but it's not currently installed or not accessible on your system."
    )
    
    st.markdown(
        """
        ### 📥 How to Install FFmpeg:
        
        **Windows (Recommended - Automatic):**
        - **Option 1:** `winget install ffmpeg` *(auto-adds to PATH)*
        - **Option 2:** `choco install ffmpeg` *(if you have Chocolatey, auto-adds to PATH)*
        
        **Windows (Manual):**
        - Download from [ffmpeg.org](https://ffmpeg.org/download.html) and extract to a folder (e.g., `C:/ffmpeg/`)
        - Add the `bin` folder (e.g., `C:/ffmpeg/bin/`) to your **PATH environment variable**
        
        **macOS:**
        ```bash
        brew install ffmpeg
        ```
        *(Automatically adds to PATH)*
        
        **Linux (Ubuntu/Debian):**
        ```bash
        sudo apt update && sudo apt install ffmpeg
        ```
        
        **Linux (Fedora/RHEL):**
        ```bash
        sudo dnf install ffmpeg
        ```
        
        ---
        
        ⚠️ **Verify Installation:** After installing, confirm FFmpeg is accessible by running:
        ```bash
        ffmpeg -version
        ```
        If this works, you're all set! If not, FFmpeg may not be in your PATH (mainly an issue with manual Windows installation).
        
        ✅ After installation, **restart this application** and FFmpeg will be detected automatically.
        """
    )
    st.stop()

# --------------------------------------------------
# API Key Configuration (supports both .env and UI input)
# --------------------------------------------------
def validate_api_key(api_key):
    """Validate OpenAI API key format."""
    if not api_key:
        return False, "missing"
    
    # OpenAI keys start with "sk-" (legacy) or "sk-proj-" (project keys)
    if not (api_key.startswith("sk-") or api_key.startswith("sk-proj-")):
        return False, "invalid_format"
    
    # Basic length check (OpenAI keys are typically 50+ characters)
    if len(api_key) < 40:
        return False, "too_short"
    
    return True, "valid"

# Try to load API key from environment (.env file for development)
api_key_from_env = os.getenv("OPENAI_API_KEY")

# Initialize session state for API key if needed
if "api_key" not in st.session_state:
    st.session_state["api_key"] = api_key_from_env

# Check if we have a valid API key
current_api_key = st.session_state["api_key"]
is_valid, reason = validate_api_key(current_api_key)

if not is_valid:
    # Distinguish between dev mode (.env exists but invalid) and EXE mode (no .env)
    if api_key_from_env:
        # DEV MODE: .env file has a key but it's invalid - tell developer to fix it
        st.error(
            "🚫 **Invalid API Key in .env File**\n\n"
            f"The API key found in your `.env` file is invalid:\n\n"
        )
        
        if reason == "invalid_format":
            st.error(
                "**Error:** Key must start with `sk-` or `sk-proj-`\n\n"
                "Please check your `.env` file and ensure your `OPENAI_API_KEY` "
                "has the correct format."
            )
        elif reason == "too_short":
            st.error(
                "**Error:** Key appears too short (must be at least 40 characters)\n\n"
                "Please check your `.env` file and ensure your `OPENAI_API_KEY` "
                "is complete and not truncated."
            )
        else:
            st.error("**Error:** Unknown validation issue\n\nPlease verify your API key in the `.env` file.")
        
        st.info(
            "**To fix this:**\n"
            "1. Open the `.env` file in the same directory as this app\n"
            "2. Update the line: `OPENAI_API_KEY=your_actual_key_here`\n"
            "3. Restart this application\n\n"
            "Get a valid API key from [OpenAI Platform](https://platform.openai.com/api-keys)"
        )
        st.stop()
    
    # EXE MODE: No .env file - show UI for entering key
    st.sidebar.header("🔑 API Configuration")
    
    st.sidebar.info(
        "**No API key detected in environment.**\n\n"
        "Please enter your OpenAI API key below to use this application.\n\n"
        "🔒 *Your API key will be stored on your computer only (in memory) "
        "and is never uploaded or saved anywhere.*"
    )
    
    # Input field for API key
    user_input_key = st.sidebar.text_input(
        "OpenAI API Key",
        type="password",
        placeholder="sk-proj-...",
        help="Get your API key from https://platform.openai.com/api-keys"
    )
    
    if user_input_key:
        # Validate the entered key
        key_valid, key_reason = validate_api_key(user_input_key)
        
        if key_valid:
            # Store in session state and environment
            st.session_state["api_key"] = user_input_key
            os.environ["OPENAI_API_KEY"] = user_input_key
            st.sidebar.success("✅ API key validated and set for this session!")
            st.rerun()  # Reload to apply the key
        else:
            # Show validation error
            if key_reason == "invalid_format":
                st.sidebar.error("❌ Invalid format. Key should start with 'sk-' or 'sk-proj-'")
            elif key_reason == "too_short":
                st.sidebar.error("❌ Key appears too short. Please check and try again.")
    
    # Show helpful instructions
    with st.sidebar.expander("📖 How to get an API key"):
        st.markdown(
            """
            1. **Sign up/Login** at [OpenAI Platform](https://platform.openai.com)
            2. **Navigate to** [API Keys](https://platform.openai.com/api-keys)
            3. **Create a new secret key** and copy it
            4. **Add credits** at [Billing](https://platform.openai.com/settings/organization/billing/overview)
               - Minimum \$5-10 recommended
               - Cost: ~\$0.07 for 15 min, ~\$0.44 for 60 min with stitching
            5. **Paste the key** in the field above
            
            ⚠️ **Keep your key secret!** Never share it publicly.
            """
        )
    
    st.warning("⚠️ Please enter your OpenAI API key in the sidebar to continue.")
    st.stop()
else:
    # Valid API key exists - show confirmation in sidebar
    if api_key_from_env:
        # Key loaded from .env (development mode)
        st.sidebar.success("✅ API key loaded from environment")
    else:
        # Key entered via UI (.exe mode)
        st.sidebar.success("✅ API key configured for this session")
        st.sidebar.caption("🔒 Your key is stored only in memory and will not be saved to disk.")

# Ensure Streamlit config has appropriate maxUploadSize
def ensure_streamlit_config():
    """Ensure Streamlit config exists with 5GB maxUploadSize for large video files."""
    try:
        home_dir = Path.home()
        streamlit_dir = home_dir / ".streamlit"
        config_path = streamlit_dir / "config.toml"
        
        # Create .streamlit directory if it doesn't exist
        streamlit_dir.mkdir(exist_ok=True)
        
        # Default config with 5GB limit
        default_config = {
            "server": {
                "maxUploadSize": 5000  # 5GB in MB
            }
        }
        
        if not config_path.exists():
            # Create new config file
            if USE_TOMLI:
                with open(config_path, 'wb') as f:
                    toml_write.dump(default_config, f)
            else:
                with open(config_path, 'w') as f:
                    toml.dump(default_config, f)
            return "created", 5000
        else:
            # Check existing config
            if USE_TOMLI:
                with open(config_path, 'rb') as f:
                    config = toml_read.load(f)
            else:
                with open(config_path, 'r') as f:
                    config = toml.load(f)
            
            current_limit = config.get("server", {}).get("maxUploadSize", 200)
            
            if current_limit < 5000:
                # Update the config
                if "server" not in config:
                    config["server"] = {}
                config["server"]["maxUploadSize"] = 5000
                
                if USE_TOMLI:
                    with open(config_path, 'wb') as f:
                        toml_write.dump(config, f)
                else:
                    with open(config_path, 'w') as f:
                        toml.dump(config, f)
                return "updated", current_limit
            
            return "ok", current_limit
    except Exception as e:
        return "error", str(e)

# Check and configure Streamlit settings
config_status, config_value = ensure_streamlit_config()

if config_status == "created":
    st.warning(
        "⚠️ **Streamlit Configuration Created - Restart Required**\n\n"
        f"A Streamlit config file has been automatically created with a 5GB upload limit "
        "to support large video files.\n\n"
        "**Please restart this application** for the new upload limit to take effect. "
        "The current session is still limited to 200MB."
    )
    st.stop()
elif config_status == "updated":
    st.warning(
        "⚠️ **Streamlit Configuration Updated - Restart Required**\n\n"
        f"Your upload limit has been increased from {config_value}MB to 5000MB (5GB) "
        "to support large video files.\n\n"
        "**Please restart this application** for the new upload limit to take effect. "
        f"The current session is still limited to {config_value}MB."
    )
    st.stop()
elif config_status == "error":
    st.warning(
        "⚠️ **Config Update Failed**\n\n"
        f"Could not update Streamlit configuration: {config_value}\n\n"
        "You may need to manually set `maxUploadSize = 5000` in "
        "`~/.streamlit/config.toml` to upload large files."
    )
    st.stop()

st.markdown(
    """
    <p style='font-size: 1.1em; color: #8B00FF; font-weight: bold; margin-top: 15px; margin-bottom: 20px; text-align: center;'>
    High-quality AI transcriptions with full multilingual support. We handle the entire pipeline: 
    extraction, compression, smart chunking, overlap protection, and seamless stitching for a perfect document.
    </p>
    """,
    unsafe_allow_html=True
)
st.markdown(
    """
    <p style='font-size: 1.05em; color: #DC143C; font-weight: bold; margin-top: -15px; margin-bottom: 25px; text-align: center;'>
    Powered by OpenAI's models: GPT-4o-transcribe for accurate speech-to-text and GPT-4o for intelligent stitching.
    </p>
    """,
    unsafe_allow_html=True
)

# Custom CSS for expander titles
st.markdown(
    """
    <style>
    .streamlit-expanderHeader {
        font-size: 1.1em !important;
        font-weight: bold !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)

with st.expander("**📋 How It Works**"):
    st.markdown(
        """
        <div style='text-align: justify;'>
        
Upload an audio or video file (MP3, WAV, M4A, OGG, WEBM, MP4, MOV, MKV, AVI).

- The app automatically extracts the **audio track** if you upload a video.
- For optimal accuracy and to handle large files within API constraints (2,048 token output limit and 20MB file size), it intelligently splits the audio into chunks of up to **7.5 minutes** with **30 seconds overlap** between consecutive chunks (to avoid cutting sentences and ensure continuity).
- You can give an optional **language hint** or let the model auto-detect.
- The hint only *biases* the model toward a language – it **does not force** it. If you're not sure, just keep *Auto-detect*.
- You can optionally **compress** the audio sent to the model (mono, 16 kHz, 64 kbps MP3) to reduce size while keeping speech clear.
- The app analyzes your file (size + length) and advises you for compression.
- You receive a **Word (.docx) file** with the complete transcript, where each chunk is clearly marked for your review.
- **Optionally**, use the **Seamless Stitching** feature to generate a second polished document where overlaps are intelligently merged into continuous, natural text. The app automatically tests the stitching to assess success.
        </div>
        """,
        unsafe_allow_html=True
    )

with st.expander("**💡 Important Info**"):
    st.markdown(
        r"""
        <div style='text-align: justify;'>
        
- **Please be patient:** transcription may take several minutes depending on your file's size and the number of chunks.
- 💡 **Cost Notice**: This app uses OpenAI's paid API. Typical cost: about \$0.07 for 15 min audio, \$0.44 for 60 min with stitching. You'll need your own API key.
- **Tip:** In rare cases where speech is very dense and you cannot see the overlap between chunks, try to reduce the chunk duration in **Advanced Settings** (try 5 or 2.5 minutes).
        </div>
        """,
        unsafe_allow_html=True
    )


# ---------------- Advanced Settings ----------------
with st.expander("Advanced Settings (Chunk Size & Overlap)"):
    col_adv1, col_adv2 = st.columns(2)
    with col_adv1:
        chunk_size_selection = st.selectbox(
            "Chunk Size (minutes)",
            options=[7.5, 5.0, 2.5],
            index=0,
            help="Smaller chunks can help with very dense audio or if you experience timeouts. Default is 7.5 mins."
        )
    with col_adv2:
        overlap_selection = st.selectbox(
            "Overlap Duration (seconds)",
            options=[30, 40, 60],
            index=0,
            help="Longer overlap ensures better continuity for fast speakers. Default is 30s."
        )

# Convert selection to seconds for internal logic
selected_chunk_sec = int(chunk_size_selection * 60)
selected_overlap_sec = int(overlap_selection)

# ---------------- Language controls in main area ----------------
st.markdown("### Language (optional hint)")

col1, col2 = st.columns([1, 1])
with col1:
    language_mode = st.radio(
        "Language mode",
        ["Auto-detect", "Choose language manually"],
        index=0,
        horizontal=False,
    )

language_selection = "Auto-detect"
with col2:
    if language_mode == "Auto-detect":
        st.write("Language hint: **Auto-detect**")
    else:
        language_selection = st.selectbox(
            "Language hint",
            [
                "English (en)",
                "Arabic (ar)",
                "Bengali (bn)",
                "Bulgarian (bg)",
                "Catalan (ca)",
                "Chinese (zh)",
                "Croatian (hr)",
                "Czech (cs)",
                "Danish (da)",
                "Dutch (nl)",
                "Estonian (et)",
                "Finnish (fi)",
                "French (fr)",
                "German (de)",
                "Greek (el)",
                "Hebrew (he)",
                "Hindi (hi)",
                "Hungarian (hu)",
                "Indonesian (id)",
                "Italian (it)",
                "Japanese (ja)",
                "Kazakh (kk)",
                "Korean (ko)",
                "Latvian (lv)",
                "Lithuanian (lt)",
                "Malay (ms)",
                "Marathi (mr)",
                "Norwegian (no)",
                "Persian (fa)",
                "Polish (pl)",
                "Portuguese (pt)",
                "Punjabi (pa)",
                "Romanian (ro)",
                "Russian (ru)",
                "Serbian (sr)",
                "Slovak (sk)",
                "Spanish (es)",
                "Swahili (sw)",
                "Swedish (sv)",
                "Tagalog (tl)",
                "Tamil (ta)",
                "Telugu (te)",
                "Thai (th)",
                "Turkish (tr)",
                "Ukrainian (uk)",
                "Urdu (ur)",
                "Vietnamese (vi)",
            ],
            index=0,
        )

language_hint = get_language_hint_code(language_selection)

# ---------------- File upload ----------------
uploaded_file = st.file_uploader(
    "Upload an audio or video file",
    type=["mp3", "wav", "m4a", "ogg", "webm", "mp4", "mov", "mkv", "avi"],
)

audio_info = None  # (duration_sec, num_chunks, est_chunk_mb_no_comp, est_chunk_mb_comp, audio_size_mb)

if uploaded_file is not None:
    st.audio(uploaded_file, format="audio")

    # --- Analyze audio immediately after upload (no transcription yet) ---
    tmp_path = None
    try:
        uploaded_file.seek(0)
        original_name = uploaded_file.name
        base_name, ext = os.path.splitext(original_name)
        if not ext:
            ext = ".mp3"

        # Size of the original uploaded container (audio or video)
        container_size_bytes = uploaded_file.size
        container_size_mb = container_size_bytes / (1024.0 ** 2)

        # Save uploaded file to disk (container: mp4, mkv, mp3, etc.)
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
            tmp.write(uploaded_file.read())
            tmp_path = tmp.name


        # Get duration using fast metadata extraction (100x+ faster for large files)
        # Only loads file header instead of entire multi-GB file
        duration_sec = get_audio_duration_fast(tmp_path)
        duration_ms = int(duration_sec * 1000)
        
        if duration_ms <= 0:
            st.error("The audio file appears to be empty or invalid.")
        else:
            chunks = compute_chunks(
                duration_ms, 
                chunk_target_sec=selected_chunk_sec, 
                chunk_overlap_sec=selected_overlap_sec
            )
            num_chunks = len(chunks) if chunks else 0

            # Estimate audio-only size
            # For audio files, use original size directly (preserves original bitrate/quality)
            # For video files, use ffprobe to get audio stream bitrate for accurate estimation
            ext_lower = (ext or "").lower()
            
            if ext_lower in {".mp3", ".wav", ".m4a", ".ogg"}:
                # Already an audio file - use original size directly
                audio_size_mb = container_size_mb
            else:
                # Video file - get audio stream bitrate using ffprobe
                audio_size_mb = container_size_mb  # fallback
                try:
                    import subprocess
                    import json
                    
                    # Use ffprobe to get audio stream info specifically
                    # Get the correct ffprobe path (bundled or system)
                    ffprobe_cmd = ffmpeg_config.get_ffprobe_path()
                    result = subprocess.run(
                        [
                            ffprobe_cmd, '-v', 'quiet', '-print_format', 'json',
                            '-show_streams', '-select_streams', 'a:0', tmp_path
                        ],
                        capture_output=True,
                        text=True,
                        timeout=10
                    )
                    
                    if result.returncode == 0:
                        data = json.loads(result.stdout)
                        if 'streams' in data and len(data['streams']) > 0:
                            audio_stream = data['streams'][0]
                            # Get audio bitrate in bits per second
                            audio_bitrate = float(audio_stream.get('bit_rate', 0))
                            if audio_bitrate > 0:
                                # Calculate audio size: (bitrate in bits/sec) / 8 * duration / (1024^2)
                                audio_size_mb = (audio_bitrate / 8.0) * duration_sec / (1024.0 ** 2)
                            
                except Exception:
                    # If ffprobe approach fails, estimate ~10% of video size as audio (rough estimate)
                    audio_size_mb = container_size_mb * 0.1

            st.write(
                "Total duration: **{:.1f} minutes**. "
                "This will be split into **{}** chunk(s) of up to **{:.1f} minutes** each "
                "with **{} seconds overlap**."
                .format(
                    duration_sec / 60.0,
                    num_chunks,
                    chunk_size_selection,
                    selected_overlap_sec,
                )
            )

            if duration_sec > 0:
                data_rate_mb_per_sec = audio_size_mb / duration_sec
                est_chunk_mb_no_comp = data_rate_mb_per_sec * selected_chunk_sec

                bytes_per_sec_comp = COMPRESSED_BITRATE / 8.0
                est_chunk_mb_comp = (
                    bytes_per_sec_comp * selected_chunk_sec / (1024.0 ** 2)
                )

                audio_info = (
                    duration_sec,
                    num_chunks,
                    est_chunk_mb_no_comp,
                    est_chunk_mb_comp,
                    audio_size_mb,
                )

                if est_chunk_mb_no_comp > MAX_CHUNK_MB:
                    st.warning(
                        "File size analysis:\n"
                        f"- Original file size (container): **{container_size_mb:.1f} MB**\n"
                        f"- Estimated audio-only size (used for chunks): "
                        f"**{audio_size_mb:.1f} MB**\n"
                        f"- Estimated size per {chunk_size_selection}-minute chunk "
                        f"without extra compression: **~{est_chunk_mb_no_comp:.1f} MB** "
                        f"(> {MAX_CHUNK_MB} MB)\n"
                        f"- With compression (64 kbps), each chunk is expected to be "
                        f"**~{est_chunk_mb_comp:.1f} MB**.\n\n"
                        "👉 **Recommendation:** Turn ON compression for best reliability "
                        "and to avoid hitting upload limits."
                    )
                else:
                    st.info(
                        "File size analysis:\n"
                        f"- Original file size (container): **{container_size_mb:.1f} MB**\n"
                        f"- Estimated audio-only size (used for chunks): "
                        f"**{audio_size_mb:.1f} MB**\n"
                        f"- Estimated size per {chunk_size_selection}-minute chunk "
                        f"without extra compression: **~{est_chunk_mb_no_comp:.1f} MB**\n"
                        f"- With compression (64 kbps), each chunk is expected to be "
                        f"**~{est_chunk_mb_comp:.1f} MB**.\n\n"
                        "👉 **Compression is optional here**, but still generally a good idea."
                    )

    except Exception as e:
        st.error(
            "An error occurred while analyzing the uploaded file:\n\n"
            f"**{e}**"
        )
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass

# ---------------- Compression choice ----------------
st.markdown("### Compression")

compress_audio = st.checkbox(
    "Compress audio before sending to OpenAI "
    "(mono, 16 kHz, 64 kbps MP3 – recommended for large/long files)",
    value=True,
)

st.caption(
    "Compression converts each chunk to mono, 16 kHz, 64 kbps MP3 before "
    "sending it to the model. This strongly reduces file size while keeping "
    "speech quality good.\n\n"
    "Use the analysis above to decide: if the estimated uncompressed chunk "
    "size is close to or above ~20 MB, you should keep compression enabled."
)

# ---------------- Transcription and Reset buttons ----------------
col_btn1, col_btn2 = st.columns([3, 1])

with col_btn1:
    transcribe_clicked = st.button("Transcribe and generate combined Word file", use_container_width=True)

with col_btn2:
    reset_clicked = st.button("🔄 Reset", use_container_width=True)

# Handle reset button
if reset_clicked:
    # Clear all session state
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.success("✅ All data cleared! You can upload a new file.")
    st.rerun()

# Handle transcribe button
if transcribe_clicked:
    if uploaded_file is None:
        st.warning("Please upload an audio or video file first.")
        st.stop()
    
    # Immediate feedback to user
    st.info("🚀 Starting transcription... Please wait, this may take a few moments.")

    # Clear previous results when starting a new transcription
    for key in ("transcripts", "time_ranges", "combined_doc", "audio_info", "stitched_doc", "stitched_text"):
        if key in st.session_state:
            del st.session_state[key]

    tmp_path = None
    try:
        client = get_client()

        uploaded_file.seek(0)
        original_name = uploaded_file.name
        base_name, ext = os.path.splitext(original_name)
        if not ext:
            ext = ".mp3"

        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
            tmp.write(uploaded_file.read())
            tmp_path = tmp.name

        # Load audio, then slice
        audio = load_audio_from_upload(tmp_path, ext)
        duration_ms = len(audio)
        if duration_ms <= 0:
            st.error("The audio file appears to be empty or invalid.")
            st.stop()

        duration_sec = float(duration_ms) / 1000.0
        
        duration_sec = float(duration_ms) / 1000.0
        
        chunks = compute_chunks(
            duration_ms,
            chunk_target_sec=selected_chunk_sec,
            chunk_overlap_sec=selected_overlap_sec
        )
        num_chunks = len(chunks) if chunks else 0

        if num_chunks == 0:
            st.error("The audio file appears to be empty or could not be chunked.")
            st.stop()

        if language_hint:
            st.write(f"Language hint: **{language_selection}**")
        else:
            st.write("Language hint: **Auto-detect**")

        if compress_audio:
            st.write(
                "Compression: **Enabled** (mono, 16 kHz, 64 kbps MP3 per chunk)"
            )
        else:
            st.write("Compression: **Disabled** (using original quality per chunk)")

        transcripts: List[str] = []
        time_ranges: List[Tuple[float, float]] = []
        chunk_files: List[str] = []  # Keep track of temp files to delete

        progress = st.progress(0.0)
        status_text = st.empty()

        # Prepare all chunks first (extract and export)
        status_text.text("Preparing audio chunks...")
        for i, (start_ms, end_ms) in enumerate(chunks):
            start_sec = float(start_ms) / 1000.0
            end_sec = float(end_ms) / 1000.0
            time_ranges.append((start_sec, end_sec))

            # Extract chunk - simple pydub slice
            chunk_audio = audio[start_ms:end_ms]

            if compress_audio:
                chunk_to_export = chunk_audio.set_frame_rate(16000).set_channels(1)
                export_kwargs = {"format": "mp3", "bitrate": "64k"}
            else:
                chunk_to_export = chunk_audio
                export_kwargs = {"format": "mp3"}

            chunk_path = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3").name
            chunk_to_export.export(chunk_path, **export_kwargs)
            
            # Check file size limit (OpenAI API has 25MB limit)
            file_size_mb = os.path.getsize(chunk_path) / (1024 * 1024)
            if file_size_mb > 25:
                st.error(f"❌ Chunk {i+1} file is {file_size_mb:.2f} MB, exceeds OpenAI 25MB limit!")
                st.error("This file cannot be transcribed. Need to reduce chunk size or compression.")
                # Clean up temp files
                for cf in chunk_files:
                    try:
                        os.remove(cf)
                    except OSError:
                        pass
                st.stop()
            
            chunk_files.append(chunk_path)

        # Parallel transcription with 3 concurrent workers
        from concurrent.futures import ThreadPoolExecutor, as_completed
        
        status_text.text("Transcribing chunks in parallel (3 at a time)...")
        
        # Create jobs list with (index, chunk_path) tuples
        jobs = list(enumerate(chunk_files))
        completed_count = 0
        transcripts_dict = {}  # Store by index to maintain order
        
        def transcribe_with_index(index, chunk_path):
            """Transcribe a chunk and return (index, transcript)"""
            # For now, we don't use prompt context with parallel processing
            # Could be enhanced to use completed chunks as context
            return index, transcribe_chunk(client, chunk_path, language_hint, prompt=None)
        
        with ThreadPoolExecutor(max_workers=3) as executor:
            # Submit all jobs
            future_to_index = {
                executor.submit(transcribe_with_index, idx, path): idx 
                for idx, path in jobs
            }
            
            # Process as they complete
            for future in as_completed(future_to_index):
                idx = future_to_index[future]
                try:
                    index, transcript = future.result()
                    transcripts_dict[index] = transcript
                    completed_count += 1
                    
                    # Update progress
                    progress.progress(float(completed_count) / float(num_chunks))
                    start_sec, end_sec = time_ranges[index]
                    
                    # Show overlap information
                    overlap_info = ""
                    if index > 0:
                        prev_start_sec, prev_end_sec = time_ranges[index-1]
                        if start_sec < prev_end_sec:
                            overlap_duration = prev_end_sec - start_sec
                            overlap_info = f" (overlaps with chunk {index} by {overlap_duration:.1f}s)"
                    
                    status_text.text(
                        f"✅ Completed chunk {index + 1}/{num_chunks} ({start_sec:.1f}–{end_sec:.1f} s{overlap_info})"
                    )
                    
                except Exception as e:
                    st.error(f"❌ Error transcribing chunk {idx + 1}: {e}")
                    # Clean up temp files
                    for cf in chunk_files:
                        try:
                            os.remove(cf)
                        except OSError:
                            pass
                    st.stop()
        
        # Reconstruct transcripts in original order
        transcripts = [transcripts_dict[i] for i in range(len(transcripts_dict))]
        
        # Clean up all temp chunk files
        for chunk_path in chunk_files:
            try:
                os.remove(chunk_path)
            except OSError:
                pass
        
        status_text.empty()

        st.info("Building combined Word file…")
        combined_doc_bytes = build_combined_doc(
            transcripts=transcripts,
            time_ranges=time_ranges,
            original_name=original_name,
            handle_overlap=True,
            overlap_sec=selected_overlap_sec,
        )

        st.session_state["transcripts"] = transcripts
        st.session_state["time_ranges"] = time_ranges
        st.session_state["combined_doc"] = combined_doc_bytes
        st.session_state["audio_info"] = {
            "name": original_name,
            "duration_sec": duration_sec,
            "num_chunks": num_chunks,
            "chunk_size_min": chunk_size_selection,
            "overlap_sec": selected_overlap_sec,
        }

        st.success("Transcription completed!")

    except Exception as e:
        st.error(
            "An error occurred while transcribing the file:\n\n"
            f"**{e}**"
        )
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass

# ---------------- Display results if available ----------------
if (
    "transcripts" in st.session_state
    and "time_ranges" in st.session_state
    and "combined_doc" in st.session_state
    and "audio_info" in st.session_state
):
    info = st.session_state["audio_info"]
    transcripts = st.session_state["transcripts"]
    time_ranges = st.session_state["time_ranges"]
    combined_doc_bytes = st.session_state["combined_doc"]

    st.subheader("Transcription Result")

    st.write(f"**File:** {info['name']}")
    st.write(
        "**Duration:** {:.1f} minutes  |  **Chunks:** {} (each ≤ {} min, {} s overlap)"
        .format(
            info["duration_sec"] / 60.0,
            info["num_chunks"],
            info["duration_sec"] / 60.0,
            info["num_chunks"],
            info.get("chunk_size_min", 7.5),
            info.get("overlap_sec", 30),
        )
    )

    # Show overlap information in UI
    for i, (text, (start, end)) in enumerate(
        zip(transcripts, time_ranges),
        start=1,
    ):
        # Check for overlap with previous chunk
        overlap_note = ""
        if i > 1:
            prev_start, prev_end = time_ranges[i-2]
            if start < prev_end:
                overlap_duration = prev_end - start
                overlap_note = f" (overlaps with chunk {i-1} by {overlap_duration:.1f}s)"
        
        with st.expander(
            "Chunk {} ({:.1f}–{:.1f} s{})".format(i, start, end, overlap_note),
            expanded=(i == 1),
        ):
            if overlap_note:
                st.info(
                    f"⚠️ This chunk overlaps with the previous chunk. "
                    f"The overlap region ({start:.1f}–{prev_end:.1f} s) may appear in both chunks."
                )
            st.text_area(
                "Transcript for chunk {}:".format(i),
                value=text,
                height=200,
                key="chunk_{}_text".format(i),
            )

    base_name = os.path.splitext(info["name"])[0]
    st.download_button(
        label="⬇️ Download combined transcript (.docx)",
        data=combined_doc_bytes,
        file_name=f"{base_name}_transcript.docx",
        mime=(
            "application/vnd.openxmlformats-"
            "officedocument.wordprocessingml.document"
        ),
        key="combined_transcript_download",
    )

    # ---------------- Stitching ----------------
    st.divider()
    st.subheader("Seamless Stitching (Optional)")
    st.write(
        "Use AI to merge overlapping chunks into a single continuous text. "
        "This removes the overlap regions and smooths transitions."
    )

    if st.button("Stitch Chunks Seamlessly"):
        if len(transcripts) <= 1:
            st.warning("Only one chunk available. Nothing to stitch!")
        else:
            with st.spinner("Stitching chunks... This may take a minute."):
                client = get_client()
                stitched_text, all_overlaps_found = stitch_transcripts(client, transcripts)
                
                stitched_doc_bytes = save_stitched_doc(stitched_text, info["name"])
                
                st.session_state["stitched_text"] = stitched_text
                st.session_state["stitched_doc"] = stitched_doc_bytes
                st.session_state["all_overlaps_found"] = all_overlaps_found
                
                # Display appropriate message based on validation
                if all_overlaps_found:
                    st.success("✅ Stitching likely successful! All overlaps appear to have been detected and merged.")
                else:
                    st.warning(
                        "⚠️ Stitching completed, but some overlaps may not have been clearly identified. "
                        "The document has been generated, but for better results, "
                        "try reducing the chunk duration in Advanced Settings (use 5 or 2.5 minutes)."
                    )

    if "stitched_text" in st.session_state and "stitched_doc" in st.session_state:
        st.text_area(
            "Stitched Transcript Preview:",
            value=st.session_state["stitched_text"],
            height=300,
            key="stitched_preview"
        )
        
        st.download_button(
            label="⬇️ Download seamless transcript (.docx)",
            data=st.session_state["stitched_doc"],
            file_name=f"{base_name}_seamless.docx",
            mime=(
                "application/vnd.openxmlformats-"
                "officedocument.wordprocessingml.document"
            ),
            key="stitched_download",
        )

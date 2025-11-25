import os
import math
import tempfile
from typing import List, Tuple
import streamlit as st
from pydub import AudioSegment
from pydub.utils import mediainfo

from config import (
    CHUNK_TARGET_SEC,
    CHUNK_OVERLAP_SEC,
    MAX_CHUNK_MB,
    COMPRESSED_BITRATE,
    AUDIO_EXTENSIONS,
    VIDEO_EXTENSIONS,
)

# --------------------------------------------------
# Audio loading
# --------------------------------------------------
def load_audio_from_upload(tmp_path: str, ext: str) -> AudioSegment:
    """
    Load audio from an uploaded file.

    - If the extension indicates a video (mp4, mov, mkv, avi, webm),
      explicitly extract the audio track.
    - If it's a standard audio file, just load it.
    - On failure, show a helpful error message and stop the app.
    """
    ext_lower = (ext or "").lower()

    try:
        # Load audio from original container (audio or video)
        if ext_lower in VIDEO_EXTENSIONS:
            st.info(
                f"Detected video file (**{ext_lower}**). "
                "Extracting the audio track for transcription…"
            )
            audio = AudioSegment.from_file(tmp_path)
        else:
            audio = AudioSegment.from_file(tmp_path)

        if len(audio) <= 0:
            st.error("The extracted audio appears to be empty or invalid.")
            st.stop()

        return audio

    except Exception as e:
        error_msg = str(e)
        if "ffmpeg" in error_msg.lower() or "avlib" in error_msg.lower():
            st.error(
                "Failed to read or extract audio from the file.\n\n"
                "It looks like **FFmpeg is not installed or not available**.\n\n"
                "Please install FFmpeg on the server/machine running this app "
                "and make sure it is in the system PATH."
            )
        else:
            st.error(
                "Could not read or extract audio from the uploaded file:\n\n"
                f"**{error_msg}**"
            )
        st.stop()


def get_audio_duration_fast(file_path: str) -> float:
    """
    Get audio duration in seconds using metadata (fast) with fallback to full load.
    
    This is significantly faster than loading the entire audio file, especially for
    large video files (100x+ speedup for multi-GB files).
    
    Args:
        file_path: Path to the audio/video file
        
    Returns:
        Duration in seconds
    """
    try:
        # Try fast metadata approach first (reads file header only)
        info = mediainfo(file_path)
        duration_sec = float(info.get('duration', 0))
        
        if duration_sec > 0:
            return duration_sec
        else:
            # Metadata missing duration, fallback to full load
            raise KeyError("Duration not in metadata")
            
    except (KeyError, Exception):
        # Fallback: load full audio (slower but works for edge cases)
        # This handles corrupted files, raw streams, or files without proper headers
        audio = AudioSegment.from_file(file_path)
        return len(audio) / 1000.0


def compute_chunks(
    duration_ms: int,
    chunk_target_sec: int = CHUNK_TARGET_SEC,
    chunk_overlap_sec: int = CHUNK_OVERLAP_SEC,
) -> List[Tuple[int, int]]:
    """
    Compute start/end (in ms) for each audio chunk with overlap.

    Uses chunk_target_sec as the maximum chunk length and chunk_overlap_sec
    as the overlap between consecutive chunks.

    If overlap is zero or invalid (>= chunk length), falls back to simple
    non-overlapping chunking.
    """
    if duration_ms <= 0:
        return []

    chunk_ms = int(chunk_target_sec * 1000)
    overlap_ms = int(chunk_overlap_sec * 1000)

    # Fallback to simple non-overlapping splitting if overlap is disabled or invalid
    if overlap_ms <= 0 or overlap_ms >= chunk_ms:
        num_chunks = max(1, int(math.ceil(float(duration_ms) / float(chunk_ms))))
        chunks: List[Tuple[int, int]] = []
        for i in range(num_chunks):
            start_ms = i * chunk_ms
            end_ms = min(start_ms + chunk_ms, duration_ms)
            chunks.append((start_ms, end_ms))
        return chunks

    step_ms = chunk_ms - overlap_ms
    chunks: List[Tuple[int, int]] = []
    start_ms = 0

    while start_ms < duration_ms:
        end_ms = min(start_ms + chunk_ms, duration_ms)
        chunks.append((start_ms, end_ms))
        if end_ms >= duration_ms:
            break
        start_ms += step_ms

    return chunks

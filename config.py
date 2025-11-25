# --------------------------------------------------
# Configuration Constants
# --------------------------------------------------

# Chunking Settings
CHUNK_TARGET_SEC = 7.5 * 60  # 7.5 minutes per chunk (max) - API has 2048 output token limit
CHUNK_OVERLAP_SEC = 30       # 30 seconds overlap between consecutive chunks
MAX_CHUNK_MB = 20            # advisory target: try to keep chunks under ~20 MB

# Audio Settings
COMPRESSED_BITRATE = 64_000  # bits per second for compressed MP3 (64 kbps)
AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".ogg"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".webm"}

# OpenAI Settings
OPENAI_MODEL = "gpt-4o-transcribe"
OPENAI_TIMEOUT = 600.0       # 10 minute timeout for large files
PROMPT_CONTEXT_CHARS = 200   # Number of characters from previous chunk to use as context

# Stitching Settings
STITCHING_MODEL = "gpt-4o"
STITCHING_CONTEXT_TOKENS = 4000 # Context window for stitching prompt

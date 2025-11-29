"""
FFmpeg path configuration for development and frozen app modes.

When running as a development app, FFmpeg is expected to be in the system PATH.
When running as a frozen PyInstaller executable, FFmpeg binaries are bundled
and located in the _MEIPASs temporary directory.
"""

import sys
import os
from pathlib import Path


def get_ffmpeg_path() -> str:
    """
    Get the path to ffmpeg.exe based on execution mode.
    
    Returns:
        Path to ffmpeg executable (full path if frozen, 'ffmpeg' if development)
    """
    if getattr(sys, 'frozen', False):
        # Running as PyInstaller executable
        # FFmpeg is bundled in the ffmpeg/ subdirectory
        base_path = sys._MEIPASS
        ffmpeg_path = os.path.join(base_path, 'ffmpeg', 'ffmpeg.exe')
        return ffmpeg_path
    else:
        # Running in development mode - use system PATH
        return 'ffmpeg'


def get_ffprobe_path() -> str:
    """
    Get the path to ffprobe.exe based on execution mode.
    
    Returns:
        Path to ffprobe executable (full path if frozen, 'ffprobe' if development)
    """
    if getattr(sys, 'frozen', False):
        # Running as PyInstaller executable
        # FFprobe is bundled in the ffmpeg/ subdirectory
        base_path = sys._MEIPASS
        ffprobe_path = os.path.join(base_path, 'ffmpeg', 'ffprobe.exe')
        return ffprobe_path
    else:
        # Running in development mode - use system PATH
        return 'ffprobe'


def configure_pydub_ffmpeg():
    """
    Configure pydub to use the correct FFmpeg paths.
    
    This should be called early in the application startup,
    before any pydub audio processing occurs.
    """
    from pydub import AudioSegment
    from pydub.utils import which
    import pydub.utils
    
    if getattr(sys, 'frozen', False):
        # Set the FFmpeg paths for pydub when running as frozen app
        ffmpeg_path = get_ffmpeg_path()
        ffprobe_path = get_ffprobe_path()
        
        # Set AudioSegment converter and ffprobe paths
        AudioSegment.converter = ffmpeg_path
        AudioSegment.ffmpeg = ffmpeg_path
        AudioSegment.ffprobe = ffprobe_path
        
        # Also set the ffprobe path for pydub.utils.mediainfo
        pydub.utils.FFPROBE_PATH = ffprobe_path
        
        # Add the ffmpeg directory to PATH for subprocess calls
        # This ensures any subprocess.run() calls can find ffmpeg/ffprobe
        ffmpeg_dir = os.path.dirname(ffmpeg_path)
        if ffmpeg_dir not in os.environ.get('PATH', ''):
            os.environ['PATH'] = ffmpeg_dir + os.pathsep + os.environ.get('PATH', '')

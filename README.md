# Global Scribe: Audio to Transcript App

A powerful Streamlit application for transcribing long audio and video files using OpenAI's GPT-4o-transcribe model.

## Features

- **Multi-format Support**: Upload MP3, WAV, M4A, OGG, WEBM, MP4, MOV, MKV, AVI.
- **Smart Chunking**: Automatically splits long files into chunks (default 7.5 mins) with overlap to ensure continuity.
- **Customizable Parameters**: Adjust chunk size (7.5, 5, or 2.5 mins) and overlap (30, 40, or 60s) via Advanced Settings.
- **Audio Extraction**: Automatically extracts audio tracks from video files.
- **Compression**: Optional compression to reduce file size and upload times.
- **Language Support**: Auto-detects language or accepts manual hints.
- **Combined Output**: Generates a single Word (.docx) file with the full transcript, marking overlap regions.
- **Seamless Stitching**: Optional AI-powered post-processing to merge overlapping chunks into a single, smooth text without repetitions.

## Model Limitations & Defaults

The app uses the **`gpt-4o-transcribe`** model, one of the most advanced and accurate transcription models available to this date (November 2025), but it has specific constraints:
- **Context Window**: 16,000 tokens (approx. 20 minutes of audio, but varies by density).
- **Max Output Tokens**: 2,048 tokens (approx. 1,500 words).
- **File Size Limit**: 20 MB per request.

**Why 7.5 minutes?**
The default chunk size of **7.5 minutes** is carefully chosen to stay safely within these limits:
- It produces well under 2,048 tokens of text (avoiding cutoff).
- It keeps file sizes manageable (especially with compression).
- It ensures high accuracy without overwhelming the model's context.

If you increase the chunk size (e.g., to 10+ minutes), you risk hitting the output token limit, which would result in incomplete transcripts for that chunk.

## System Requirements

- **Python:** Version 3.10 or higher (required by Streamlit 1.51.0+)
- **RAM:** Minimum 4GB, recommended 8GB+ for large files (2GB+)
- **Disk Space:** At least 2x the size of your largest file for temporary processing
- **FFmpeg:** Must be installed and in your system PATH

## Setup for development mode

1.  **Verify Python Version**:
    ```bash
    python --version
    ```
    Make sure you have **Python 3.10 or higher**. If not, download and install the latest version from [python.org](https://www.python.org/downloads/).

2.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```
    You also need **FFmpeg** installed and in your system PATH.

3.  **Configure OpenAI API Key**:
    Create a `.env` file in the project root:
    ```env
    OPENAI_API_KEY=your_api_key_here
    ```

4.  **Run the App**:
    ```bash
    streamlit run app.py
    ```

## Standalone Executable Version

A standalone Windows executable (.exe) version of this application is also available for users who prefer not to set up Python and dependencies. The .exe version:

- **Bundles all Python dependencies** - No need to install Python or run `pip install`
- **FFmpeg included** - FFmpeg binaries are bundled inside the .exe, so no separate installation is required
- **Direct API key input** - Enter your OpenAI API key directly in the application interface (no `.env` file needed)
- **Same features** - Identical functionality to the source code version
- **Ready to use** - Just download and run the .exe file

The .exe version is ideal for non-technical users who want a simple double-click experience without any setup or installation requirements.

## Important: Streamlit Upload Limit

By default, Streamlit limits file uploads to 200MB. **This application automatically configures the upload limit to 5GB (5120MB) when you first run it**, so in most cases you don't need to do anything manually.

However, if the automatic configuration fails or if you need to adjust the limit, you can manually configure it:

1.  Navigate to your user directory (e.g., `C:\Users\YourName`).
2.  Create a folder named `.streamlit` if it doesn't exist.
3.  Inside `.streamlit`, create a file named `config.toml`.
4.  Add the following content to `config.toml`:

    ```toml
    [server]
    maxUploadSize = 5120
    ```

    This sets the upload limit to **5GB (5120MB)**. You can adjust this value as needed.

## Configuration

You can adjust internal settings in `config.py`. Note that **Chunk Size** and **Overlap** can also be adjusted directly in the app's UI.

- `CHUNK_TARGET_SEC`: Default target duration for each chunk (7.5 minutes).
- `CHUNK_OVERLAP_SEC`: Default overlap duration between chunks (30 seconds).
- `MAX_CHUNK_MB`: Advisory chunk size limit.
- `OPENAI_MODEL`: The model used for transcription (default: gpt-4o-transcribe).
- `STITCHING_MODEL`: Model used for stitching (default: gpt-4o).

## Estimated Costs

Based on current pricing for `gpt-4o` and `gpt-4o-transcribe` (**$2.50 / 1M input tokens**, **$10.00 / 1M output tokens**), here is an estimated breakdown.

**Assumptions:**
- **Audio Input**: ~2,000 tokens per minute (high-density audio features).
- **Text Output**: ~200 tokens per minute (approx. 150 words/min).
- **Stitching**: Occurs once every 7.5 minutes.

| Scenario | Base Cost (Transcription) | Stitching Cost (Optional) | **Total Estimated Cost** |
| :--- | :--- | :--- | :--- |
| **15 Min Audio** | ~$0.105 | + ~$0.003 | **~$0.11** |
| **60 Min Audio** | ~$0.420 | + ~$0.018 | **~$0.44** |

*Note: Stitching adds a negligible cost (~4%) for a significant improvement in readability.*

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Disclaimer

This software is provided "as is", without warranty of any kind, express or implied, including but not limited to the warranties of merchantability, fitness for a particular purpose, and noninfringement. In no event shall the authors or copyright holders be liable for any claim, damages, or other liability, whether in an action of contract, tort, or otherwise, arising from, out of, or in connection with the software or the use or other dealings in the software.

**Use at your own risk.** This application uses third-party services (OpenAI API, FFmpeg) and the quality of results depends on these external services. Always review transcripts for accuracy before using them for critical purposes.


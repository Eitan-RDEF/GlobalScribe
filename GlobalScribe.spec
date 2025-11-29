# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for GlobalScribe
Handles bundling of Streamlit app with lxml and protobuf dependencies
"""

import sys
import os
import glob
import site
from PyInstaller.utils.hooks import collect_data_files, collect_submodules
import sys

block_cipher = None

# Function to collect Python standard library DLLs and their dependencies
def collect_stdlib_binaries():
    """Collect Python standard library binary modules and their DLL dependencies"""
    binaries = []
    try:
        # Try multiple locations for DLLs (prioritize venv, then base Python, then Anaconda)
        possible_dll_dirs = [
            os.path.join(sys.prefix, 'DLLs'),  # Virtual environment DLLs
            os.path.join(os.path.dirname(sys.executable), 'DLLs'),  # Executable directory
            os.path.join(sys.base_prefix, 'DLLs'),  # Base Python installation
        ]
        
        # Also check Anaconda if it exists (since .pyd files might be from there)
        # Anaconda DLLs can be in DLLs or Library\bin
        if 'anaconda' in sys.base_prefix.lower():
            anaconda_dlls = os.path.join(sys.base_prefix, 'DLLs')
            anaconda_lib_bin = os.path.join(sys.base_prefix, 'Library', 'bin')
            if os.path.exists(anaconda_dlls):
                possible_dll_dirs.append(anaconda_dlls)
            if os.path.exists(anaconda_lib_bin):
                possible_dll_dirs.append(anaconda_lib_bin)
        
        # List of required DLLs for Python standard library modules
        # Try both exact names and case-insensitive variations
        required_dll_patterns = [
            ('libexpat', 'libexpat.dll'),      # For pyexpat.pyd (XML parsing)
            ('liblzma', 'liblzma.dll'),        # For _lzma.pyd (compression)
            ('LIBBZ2', 'LIBBZ2.dll'),          # For _bz2.pyd (compression)
            ('bz2', 'bz2.dll'),                # Alternative name
            ('libcrypto', 'libcrypto-3-x64.dll'),  # For _hashlib.pyd and _ssl.pyd (crypto)
            ('libssl', 'libssl-3-x64.dll'),    # For _ssl.pyd (SSL/TLS)
            ('ffi', 'ffi.dll'),                # For _ctypes.pyd (C types)
            ('sqlite3', 'sqlite3.dll'),        # For _sqlite3.pyd (SQLite)
        ]
        
        # Also collect the .pyd files that need these DLLs
        required_pyds = [
            'pyexpat*.pyd',
            '_lzma*.pyd',
            '_bz2*.pyd',
            '_hashlib*.pyd',
            '_ssl*.pyd',
            '_ctypes*.pyd',
            '_sqlite3*.pyd',
        ]
        
        # Find all existing DLL directories
        found_dlls = set()
        for dll_dir in possible_dll_dirs:
            if os.path.exists(dll_dir):
                # Collect required DLLs (try exact match first, then case-insensitive)
                for pattern_key, dll_name in required_dll_patterns:
                    dll_path = os.path.join(dll_dir, dll_name)
                    if os.path.exists(dll_path) and dll_path not in found_dlls:
                        binaries.append((dll_path, '.'))
                        found_dlls.add(dll_path)
                    else:
                        # Try case-insensitive search
                        for file in os.listdir(dll_dir):
                            if file.lower().startswith(pattern_key.lower()) and file.lower().endswith('.dll'):
                                full_path = os.path.join(dll_dir, file)
                                if full_path not in found_dlls:
                                    binaries.append((full_path, '.'))
                                    found_dlls.add(full_path)
                                    break
                
                # Collect required .pyd files
                for pyd_pattern in required_pyds:
                    pyd_files = glob.glob(os.path.join(dll_dir, pyd_pattern))
                    for pyd_file in pyd_files:
                        if pyd_file not in found_dlls:
                            binaries.append((pyd_file, '.'))
                            found_dlls.add(pyd_file)
    except Exception as e:
        print(f"Warning: Could not collect all stdlib binaries: {e}")
    return binaries

# Function to collect package metadata (.dist-info directories)
def collect_metadata(package_name):
    """Collect package metadata for importlib.metadata"""
    metadata_files = []
    try:
        # Normalize package name (e.g., 'python-docx' -> 'docx', 'python-dotenv' -> 'dotenv')
        normalized_name = package_name.replace('python-', '').replace('_', '-')
        
        # Get all site-packages directories
        for site_packages in site.getsitepackages():
            # Look for .dist-info directories (package names can have different formats)
            patterns = [
                os.path.join(site_packages, f"{package_name}-*.dist-info"),
                os.path.join(site_packages, f"{normalized_name}-*.dist-info"),
            ]
            for pattern in patterns:
                for dist_info_dir in glob.glob(pattern):
                    if os.path.isdir(dist_info_dir):
                        # Get the actual directory name to preserve version info
                        dir_name = os.path.basename(dist_info_dir)
                        metadata_files.append((dist_info_dir, dir_name))
        # Also check in user site-packages
        user_site = site.getusersitepackages()
        if user_site:
            patterns = [
                os.path.join(user_site, f"{package_name}-*.dist-info"),
                os.path.join(user_site, f"{normalized_name}-*.dist-info"),
            ]
            for pattern in patterns:
                for dist_info_dir in glob.glob(pattern):
                    if os.path.isdir(dist_info_dir):
                        dir_name = os.path.basename(dist_info_dir)
                        metadata_files.append((dist_info_dir, dir_name))
    except Exception:
        pass
    return metadata_files

# Collect all Streamlit data files (templates, static files, etc.)
streamlit_datas = collect_data_files('streamlit', include_py_files=True)
streamlit_hiddenimports = collect_submodules('streamlit')

# Collect altair data files (used by Streamlit)
altair_datas = collect_data_files('altair')

# Collect jaraco submodules (dependencies of pkg_resources)
jaraco_hiddenimports = collect_submodules('jaraco')

# Collect tornado submodules (used by streamlit, has relative import issues)
tornado_hiddenimports = collect_submodules('tornado')

# Collect package metadata for importlib.metadata (needed by streamlit.version)
package_metadata = []
for pkg in ['streamlit', 'openai', 'python-docx', 'pydub', 'python-dotenv', 'toml', 'altair', 'pandas', 'numpy']:
    package_metadata.extend(collect_metadata(pkg))

# Collect all our application modules
app_modules = [
    'app',
    'config',
    'audio_processing',
    'transcription_service',
    'document_writer',
    'stitching_service',
    'ffmpeg_config',
]

# Additional hidden imports for dependencies
additional_hiddenimports = [
    # OpenAI
    'openai',
    'openai.types',
    'openai.resources',
    
    # Audio processing
    'pydub',
    'pydub.utils',
    
    # Document generation (depends on lxml)
    'docx',
    'docx.oxml',
    'docx.opc',
    
    # Environment variables
    'dotenv',
    
    # TOML parsing
    'tomli',
    'tomli_w',
    'toml',
    
    # Streamlit dependencies
    'altair',
    'altair.vegalite.v5',
    'pandas',
    'numpy',
    'pyarrow',
    'PIL',
    'PIL.Image',
    
    # Tornado (used by streamlit, needs explicit imports for relative imports)
    'tornado',
    'tornado.web',
    'tornado.concurrent',
    'tornado.log',
    'tornado.ioloop',
    'tornado.httpserver',
    'tornado.netutil',
    'tornado.gen',
    'tornado.escape',
    'tornado.util',
    'tornado.platform',
    'tornado.platform.asyncio',
    
    # importlib.metadata support (needed by streamlit.version)
    'importlib.metadata',
    'importlib.metadata._adapters',
    'importlib.metadata._collections',
    'importlib.metadata._functools',
    'importlib.metadata._itertools',
    'importlib.metadata._meta',
    'importlib.metadata._text',
    
    # XML parsing support (needed by pkg_resources/plistlib)
    'xml.parsers.expat',
    'pyexpat',
    'plistlib',
    
    # lxml (critical - our custom hook handles binaries)
    'lxml',
    'lxml.etree',
    'lxml._elementpath',
    'lxml.builder',
    'lxml.objectify',
    'lxml.html',
    'lxml.html.__init__',
    'lxml.html._diffcommand',
    'lxml.html.clean',
    'lxml.html.defs',
    'lxml.html.diff',
    'lxml.html.formfill',
    'lxml.html.html5parser',
    'lxml.html.soupparser',
    'lxml.html.usedoctest',
    'lxml.sax',
    'lxml.isoschematron',
    
    # protobuf (critical - our custom hook handles binaries)
    'google.protobuf',
    'google.protobuf.pyext',
    'google.protobuf.pyext._message',
    
    # pkg_resources dependencies (jaraco packages)
    'pkg_resources',
    'pkg_resources.py2_warn',
    'pkg_resources.extern',
    'pkg_resources.extern.packaging',
    'pkg_resources.extern.packaging.version',
    'pkg_resources.extern.packaging.specifiers',
    'pkg_resources.extern.packaging.requirements',
    'setuptools',
    'setuptools.command',
    'setuptools.dist',
    'setuptools.extension',
    'jaraco.text',
    'jaraco.functools',
    'jaraco.context',
    'jaraco.collections',
    'jaraco.classes',
    'jaraco.itertools',
]

# Collect Python standard library binaries (pyexpat, etc.)
stdlib_binaries = collect_stdlib_binaries()

# Collect FFmpeg binaries for bundling
ffmpeg_binaries = []
ffmpeg_dir = os.path.join(os.getcwd(), 'ffmpeg')
if os.path.exists(ffmpeg_dir):
    ffmpeg_exe = os.path.join(ffmpeg_dir, 'ffmpeg.exe')
    ffprobe_exe = os.path.join(ffmpeg_dir, 'ffprobe.exe')
    
    if os.path.exists(ffmpeg_exe):
        # Bundle ffmpeg.exe into ffmpeg/ subdirectory in frozen app
        ffmpeg_binaries.append((ffmpeg_exe, 'ffmpeg'))
    if os.path.exists(ffprobe_exe):
        # Bundle ffprobe.exe into ffmpeg/ subdirectory in frozen app
        ffmpeg_binaries.append((ffprobe_exe, 'ffmpeg'))

# Filter function to exclude .env files from data collection
def filter_env_files(datas):
    """Remove .env files from collected data to prevent API key leakage."""
    filtered = []
    for src, dst in datas:
        # Check if source path contains .env file
        src_lower = src.lower() if isinstance(src, str) else ""
        # Exclude any .env or .env.* files
        if '.env' in src_lower and (src_lower.endswith('.env') or '/.env' in src_lower or '\\.env' in src_lower):
            print(f"EXCLUDED .env file: {src}")
            continue
        filtered.append((src, dst))
    return filtered

# Apply filter to all collected data
streamlit_datas = filter_env_files(streamlit_datas)
altair_datas = filter_env_files(altair_datas)
package_metadata = filter_env_files(package_metadata)

a = Analysis(
    ['pyinstaller_entry_point.py'],
    pathex=[],
    binaries=stdlib_binaries + ffmpeg_binaries,
    # CRITICAL: Filter out .env files to prevent API key leakage
    # Apply filter to all data sources
    datas=filter_env_files(
        streamlit_datas + altair_datas + package_metadata + [
            ('README.md', '.'),      # Include README
            ('app.py', '.'),         # Main application file
            ('config.py', '.'),      # Configuration module
            ('audio_processing.py', '.'),  # Audio processing module
            ('transcription_service.py', '.'),  # Transcription service module
            ('document_writer.py', '.'),  # Document writer module
            ('stitching_service.py', '.'),  # Stitching service module
            ('ffmpeg_config.py', '.'),  # FFmpeg configuration module
        ]
    ),
    hiddenimports=app_modules + streamlit_hiddenimports + additional_hiddenimports + jaraco_hiddenimports + tornado_hiddenimports,
    hookspath=['.'],  # Use hooks in current directory (hook-lxml.py, hook-google.protobuf.py)
    hooksconfig={},
    runtime_hooks=['rthook_lxml.py'],  # Runtime hooks: fix imports, then lxml DLL loading
    excludes=[
        # Exclude list is minimal since we're using a clean virtual environment
        # with only the packages from requirements.txt installed.
        # No additional exclusions needed - PyInstaller will only bundle what's actually installed.
        # 
        # NOTE: pip and wheel are NOT excluded - they may be dependencies of setuptools/pkg_resources
        # NOTE: setuptools is NOT excluded - needed for pkg_resources and jaraco packages
        # NOTE: jaraco packages are NOT excluded - they are dependencies of pkg_resources
        # NOTE: tornado is NOT excluded - it's used by streamlit
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='GlobalScribe',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)


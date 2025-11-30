import os
import sys

# CRITICAL: Set protobuf to use pure Python BEFORE importing anything else
# This must happen before streamlit imports, as streamlit imports protobuf immediately
# Setting this environment variable forces protobuf to skip the C extension
os.environ['PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION'] = 'python'

# Also set it as early as possible in the protobuf module if we can
# This is a workaround for PyInstaller builds where the C extension DLL fails to load
try:
    # Monkey-patch the api_implementation before any protobuf imports
    import types
    # Create a mock module that will be used when protobuf tries to determine implementation
    _original_import = __import__
    def _patched_import(name, *args, **kwargs):
        mod = _original_import(name, *args, **kwargs)
        if name == 'google.protobuf.internal.api_implementation':
            # Force pure Python implementation
            if hasattr(mod, '_default_implementation_type'):
                mod._default_implementation_type = 'python'
            if hasattr(mod, '_implementation_type'):
                mod._implementation_type = 'python'
        return mod
    # Note: We can't actually patch __import__ here as it's too late
    # The environment variable should be sufficient
except:
    pass

# Note: Relative import fixes for lxml.html are handled by rthook_imports.py runtime hook
# which runs before this file is executed

import streamlit.web.cli as stcli

def resolve_path(path):
    if getattr(sys, "frozen", False):
        basedir = sys._MEIPASS
    else:
        basedir = os.path.dirname(__file__)
    return os.path.join(basedir, path)

if __name__ == "__main__":
    # Resolve the path to the main app file
    app_path = resolve_path("app.py")
    
    # Mock the command line arguments for streamlit
    sys.argv = [
        "streamlit",
        "run",
        app_path,
        "--global.developmentMode=false",
    ]
    
    # Run streamlit
    sys.exit(stcli.main())

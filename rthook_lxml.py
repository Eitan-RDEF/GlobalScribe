"""
Runtime hook for lxml to ensure DLLs are found in PyInstaller bundle.

This hook runs before the application starts and ensures that lxml's
C extension modules can find their dependencies when running from a
PyInstaller bundle.
"""
import os
import sys

# When running from PyInstaller bundle, add lxml directory to DLL search path
if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
    # We're running in a PyInstaller bundle
    lxml_path = os.path.join(sys._MEIPASS, 'lxml')
    
    if os.path.exists(lxml_path):
        # On Windows, add to DLL search path
        if sys.platform == 'win32':
            # Python 3.8+ uses os.add_dll_directory
            if hasattr(os, 'add_dll_directory'):
                try:
                    os.add_dll_directory(lxml_path)
                except (OSError, AttributeError):
                    pass
            
            # Also add to PATH as fallback for older Python versions
            os.environ['PATH'] = lxml_path + os.pathsep + os.environ.get('PATH', '')

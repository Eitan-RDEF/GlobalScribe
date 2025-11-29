from PyInstaller.utils.hooks import collect_all, collect_dynamic_libs
import os
import glob

# Collect all protobuf data and binaries
datas, binaries, hiddenimports = collect_all('google.protobuf')

# Explicitly collect the _message binary
binaries += collect_dynamic_libs('google.protobuf')

# Additional manual collection of _message extension
# This ensures we catch the DLL even if collect_dynamic_libs misses it
try:
    import google.protobuf.pyext
    pyext_dir = os.path.dirname(google.protobuf.pyext.__file__)
    
    # Look for _message.pyd (Windows) or _message.so (Linux/Mac)
    message_files = glob.glob(os.path.join(pyext_dir, '_message*.pyd'))
    if not message_files:
        message_files = glob.glob(os.path.join(pyext_dir, '_message*.so'))
    
    for msg_file in message_files:
        # Add to binaries with correct destination path
        binaries.append((msg_file, 'google/protobuf/pyext'))
except Exception:
    # If we can't find it, that's okay - collect_dynamic_libs should handle it
    pass

# Add critical hidden imports
hiddenimports += [
    'google.protobuf.pyext._message',
    'google.protobuf.pyext',
    'google.protobuf.internal.api_implementation',
    'google.protobuf.message',
    'google.protobuf.descriptor',
]

from PyInstaller.utils.hooks import collect_all, collect_dynamic_libs, collect_submodules, collect_data_files
import os
import sys

# Collect all lxml data, binaries, and hidden imports
datas, binaries, hiddenimports = collect_all('lxml')

# Explicitly collect all dynamic libraries
binaries += collect_dynamic_libs('lxml')

# CRITICAL: Explicitly add all lxml .pyd files with correct paths
# This is the most reliable way to ensure lxml's C extensions are bundled
try:
    import lxml
    lxml_dir = os.path.dirname(lxml.__file__)
    
    # List of all lxml C extension modules (.pyd on Windows, .so on Linux/Mac)
    lxml_extensions = [
        'etree',
        'objectify', 
        'builder',
        'sax',
        '_elementpath'
    ]
    
    for ext_name in lxml_extensions:
        # Find the actual compiled extension file
        if sys.platform == 'win32':
            # Windows: .pyd files with Python version suffix
            import glob
            pattern = os.path.join(lxml_dir, f'{ext_name}.*.pyd')
            matches = glob.glob(pattern)
            for match in matches:
                binaries.append((match, 'lxml'))
        else:
            # Linux/Mac: .so files
            import glob
            pattern = os.path.join(lxml_dir, f'{ext_name}.*.so')
            matches = glob.glob(pattern)
            for match in matches:
                binaries.append((match, 'lxml'))
                
except Exception as e:
    # If manual collection fails, rely on collect_dynamic_libs
    print(f"Warning: Could not manually collect lxml extensions: {e}")
    pass

# Collect all lxml submodules to ensure nothing is missed
hiddenimports += collect_submodules('lxml')

# Add critical lxml modules explicitly (belt and suspenders approach)
hiddenimports += [
    'lxml.etree',
    'lxml._elementpath',
    'lxml.builder',
    'lxml.objectify',
    'lxml.sax',
    'lxml.html',
    'lxml.html._diffcommand',
    'lxml.html.clean',
    'lxml.html.defs',
    'lxml.html.diff',
    'lxml.html.formfill',
    'lxml.html.html5parser',
    'lxml.html.soupparser',
    'lxml.html.usedoctest',
    'lxml.isoschematron',
]





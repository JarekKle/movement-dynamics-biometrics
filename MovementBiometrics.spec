# -*- mode: python ; coding: utf-8 -*-
# Build with:  python build.py   (or: pyinstaller --noconfirm --clean MovementBiometrics.spec)
from PyInstaller.utils.hooks import collect_submodules

# comtypes generates COM wrappers (comtypes.gen) at runtime; include the ones already generated
# (run the program with the Kinect once in this environment before building).
hiddenimports = collect_submodules("pykinect2") + collect_submodules("comtypes.gen")

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=[],
    datas=[("assets", "assets")],          # read-only resources, available through app_paths.resource_path()
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="MovementBiometrics",
    console=False,                          # no console window; errors go to logs/app.log
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="MovementBiometrics", upx=False)

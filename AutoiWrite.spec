# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec for AutoiWrite
Build: pyinstaller AutoiWrite.spec
"""

import sys
from pathlib import Path

block_cipher = None

# 需要打包的资源文件
datas = [
    # config/config.json 不嵌入 exe（需要运行时写入），
    # 由构建脚本手动复制到 dist/config/config.json
]

# 隐藏导入（PyQt6 有部分动态模块）
hiddenimports = [
    'PyQt6.QtCore',
    'PyQt6.QtGui',
    'PyQt6.QtWidgets',
    'logging',
]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'cidaren-main',
        'docs',
        'test',
        'unittest',
        'pytest',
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
    name='AutoiWrite',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,  # 显示终端窗口，用户可看到日志
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)

# PyInstaller spec. Run from the repo root: pyinstaller scripts/v2t.spec
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

hidden = (
    collect_submodules("transformers.models.cohere_asr_v2")
    + collect_submodules("pynput")
    + ["sounddevice", "pyperclip"]
)
datas = collect_data_files("transformers", includes=["**/*.json", "**/*.txt"])

a = Analysis(
    ["v2t/cli.py"],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hidden,
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter.test", "matplotlib", "torch.utils.tensorboard"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="v2t",
    console=True,
    upx=False,
)

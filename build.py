"""Build a Windows x64 zip in dist/. Run inside a clean build venv."""
import hashlib
import importlib.metadata as md
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'dist'
NAME = 'Dayline-v1.0-Windows-x64'
BUNDLE = OUT / (NAME + '.zip')
VERSION = """VSVersionInfo(
  ffi=FixedFileInfo(filevers=(1,0,0,0), prodvers=(1,0,0,0), mask=0x3f, flags=0, OS=0x40004, fileType=1, subtype=0, date=(0,0)),
  kids=[StringFileInfo([StringTable('040904B0',[
    StringStruct('FileDescription','Dayline - 昼序'),
    StringStruct('FileVersion','1.0.0.0'),
    StringStruct('ProductName','Dayline'),
    StringStruct('ProductVersion','1.0'),
    StringStruct('OriginalFilename','Dayline.exe')])]),
    VarFileInfo([VarStruct('Translation',[1033,1200])])])"""

def notices(app):
    folder = app / 'licenses'
    folder.mkdir()
    shutil.copyfile(Path(sys.base_prefix) / 'LICENSE.txt', folder / 'Python.txt')
    for pkg in ('psutil','beautifulsoup4','soupsieve','pywin32','typing_extensions','pyinstaller'):
        dist = md.distribution(pkg)
        docs = [f for f in dist.files if f.name.lower().split('.')[0] in ('license','copying')]
        if not docs:
            raise RuntimeError(f'Missing license: {pkg}')
        for i, f in enumerate(docs):
            shutil.copyfile(dist.locate_file(f),folder / f'{pkg}-{dist.version}-{i}.txt')

def build():
    if sys.platform!='win32' or platform.machine().upper()!='AMD64' or sys.maxsize<=2**32:
        sys.exit('Use 64-bit Python for Windows x64')
    os.chdir(ROOT)
    subprocess.run([sys.executable,'-B','test_dayline.py'],check=True)
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='dayline-',dir=OUT) as tmp:
        staging=Path(tmp)
        ver=staging/'version.txt'
        ver.write_text(VERSION,encoding='utf-8')
        command=[sys.executable,'-B','-m','PyInstaller','--noconfirm','--noupx','--onedir','--windowed',
                 '--name','Dayline','--icon',str(ROOT/'dayline.ico'),'--version-file',str(ver),
                 '--specpath',tmp,'--distpath',str(staging/'bundle'),'--workpath',str(staging/'build')]
        for file in ('index.html','style.css','ui.js','logo.png','dayline.ico'):
            command.extend(['--add-data',str(ROOT/file)+os.pathsep+'.'])
        subprocess.run(command+[str(ROOT/'main.pyw')],check=True)
        app=staging/'bundle'/'Dayline'
        notices(app)
        (app/'README.txt').write_text((ROOT/'README.md').read_text(encoding='utf-8'),encoding='utf-8-sig')
        with ZipFile(staging/BUNDLE.name,'w',ZIP_DEFLATED,compresslevel=8) as z:
            for f in sorted(app.rglob('*')):
                if f.is_file(): z.write(f, Path('Dayline')/f.relative_to(app))
        (staging/BUNDLE.name).replace(BUNDLE)
    digest=hashlib.sha256(BUNDLE.read_bytes()).hexdigest()
    (OUT/'SHA256SUMS.txt').write_text(f'{digest}  {BUNDLE.name}\n',encoding='ascii')
    print(BUNDLE.name, digest)

if __name__ == '__main__':
    build()

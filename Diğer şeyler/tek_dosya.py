"""Windows x64 tek dosya derlemesi. Paketleri indirmez, yerel kopyaları kullanır."""
from pathlib import Path
import hashlib
import os
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent


def compact_runtime(source, target):
    # Only the offline GUI runtime is trimmed. Keep the development ZIP intact.
    omit = ("Lib/site-packages/PIL/_avif.", "DLLs/_decimal.", "DLLs/_lzma.",
            "Lib/site-packages/PIL/_webp.", "Lib/site-packages/PIL/_imagingcms.",
            "Lib/site-packages/numpy/f2py/", "Lib/site-packages/numpy/_core/include/",
            "Lib/pydoc_data/", "Lib/sqlite3/", "Lib/_pyrepl/", "Lib/multiprocessing/",
            "Lib/xmlrpc/", "Lib/turtle.py", "Lib/pdb.py", "Lib/ctypes/macholib/",
            "DLLs/libcrypto-", "DLLs/libssl-", "DLLs/_ssl.", "DLLs/_hashlib.",
            "DLLs/sqlite3.", "DLLs/_sqlite3.", "DLLs/_remote_debugging.", "DLLs/_zstd.")
    with ZipFile(source) as src, ZipFile(target, "w", ZIP_DEFLATED, compresslevel=9) as dst:
        for item in src.infolist():
            name = item.filename
            if name.startswith(omit) or name.endswith((".pyi", ".pxd", ".h")):
                continue
            dst.writestr(name, src.read(item))


def build():
    compiler = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    build_dir = ROOT / ".exe-build"
    build_dir.mkdir(exist_ok=True)
    target = ROOT.parent / "Yapı.exe"
    app = build_dir / "app.zip"
    with ZipFile(app, "w", ZIP_DEFLATED) as archive:
        for name in ("ekran.pyw", "arayuz.py", "alan.py", "izleme.py", "konum.py",
                     "motor.py", "tani.py", "paket_kontrol.py", "assets/yapi.ico",
                     "assets/yapi.png", "assets/yapi.svg", "README.md"):
            archive.write((ROOT.parent if name == "README.md" else ROOT) / name, name)
    resources = [app]
    for name in ("python", "stockfish"):
        payload = ROOT / "paketler" / (name + ".zip")
        if hashlib.sha256(payload.read_bytes()).hexdigest() != payload.with_suffix(".sha256").read_text().strip():
            raise ValueError("Paket doğrulanamadı: " + name)
        if name == "python":
            compact_runtime(payload, build_dir / "python.zip")
            payload = build_dir / "python.zip"
        resources.append(payload)
    exe = build_dir / target.name
    subprocess.run([str(compiler), "/nologo", "/target:winexe", "/platform:x64",
                    "/optimize+", "/codepage:65001", "/win32icon:assets/yapi.ico",
                    "/reference:System.IO.Compression.dll",
                    "/reference:System.IO.Compression.FileSystem.dll",
                    "/reference:System.Windows.Forms.dll",
                    "/out:" + str(exe), *["/resource:" + str(p) + "," + p.name for p in resources],
                    "YapiLauncher.cs"], cwd=ROOT, check=True)
    env = os.environ.copy()
    env["PATH"] = os.environ["WINDIR"] + r"\System32"
    subprocess.run([str(exe), "--test"], cwd=build_dir, env=env, check=True, timeout=90)
    if exe.stat().st_size >= 100 * 1024 * 1024:
        raise ValueError("EXE GitHub dosya sınırını aştı")
    exe.replace(target)
    print(target, target.stat().st_size, "bytes")


if __name__ == "__main__":
    build()

"""Windows x64 tek dosya derlemesi. Paketleri indirmez, yerel kopyaları kullanır."""
from pathlib import Path
import hashlib
import os
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent


def build():
    compiler = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    build_dir = ROOT / ".exe-build"
    build_dir.mkdir(exist_ok=True)
    target = ROOT / "dist" / "Yapı.exe"
    target.parent.mkdir(exist_ok=True)
    app = build_dir / "app.zip"
    with ZipFile(app, "w", ZIP_DEFLATED) as archive:
        for name in ("ekran.pyw", "arayuz.py", "alan.py", "izleme.py", "konum.py",
                     "motor.py", "tani.py", "paket_kontrol.py", "assets/yapi.ico",
                     "assets/yapi.png", "assets/yapi.svg", "README.md"):
            archive.write(ROOT / name, name)
    resources = [app]
    for name in ("python", "stockfish"):
        payload = ROOT / "paketler" / (name + ".zip")
        if hashlib.sha256(payload.read_bytes()).hexdigest() != payload.with_suffix(".sha256").read_text().strip():
            raise ValueError("Paket doğrulanamadı: " + name)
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
    exe.replace(target)
    print(target, target.stat().st_size, "bytes")


if __name__ == "__main__":
    build()

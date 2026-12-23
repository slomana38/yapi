"""Bakım aracı. Yerel Windows x64 dağıtımlarından çevrimdışı paketleri üretir."""
import argparse
import base64
import hashlib
import importlib.metadata as metadata
from pathlib import Path
import sys
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "paketler"
PY = Path(sys.base_prefix)
ENGINE = "stockfish-windows-x86-64-universal.exe"


def add(z, name, data):
    entry = ZipInfo(str(name).replace("\\", "/"))
    entry.compress_type = ZIP_DEFLATED
    z.writestr(entry, data)


def package(z, name, folders):
    dist = metadata.distribution(name)
    for file in sorted(dist.files):
        parts = file.parts
        if not (parts[0] in folders or (parts[0].endswith(".dist-info") and parts[1] == "licenses")):
            continue
        if set(parts) & {"tests", "test", "__pycache__"} or file.suffix == ".pyc":
            continue
        data = file.locate().read_bytes()
        digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=")
        if not file.hash or file.hash.mode != "sha256" or file.hash.value != digest:
            raise ValueError(f"Paket doğrulanamadı: {file}")
        add(z, "Lib/site-packages/" + file.as_posix(), data)
    print(name, dist.version)


def runtime(z):
    for name in ("python.exe", "pythonw.exe", "python3.dll", "python314.dll",
                 "vcruntime140.dll", "vcruntime140_1.dll", "LICENSE.txt"):
        add(z, name, (PY / name).read_bytes())
    add(z, "python314._pth", b"Lib\nDLLs\nLib/site-packages\n../../.\n")
    for f in sorted((PY / "Lib").rglob("*.py")):
        if set(f.relative_to(PY).parts) & {"site-packages", "test", "tests", "ensurepip",
                                           "idlelib", "venv", "turtledemo", "__pycache__"}:
            continue
        add(z, f.relative_to(PY), f.read_bytes())
    for f in sorted((PY / "DLLs").iterdir()):
        if f.suffix in {".dll", ".pyd"} and "test" not in f.name:
            add(z, f.relative_to(PY), f.read_bytes())
    for f in sorted((PY / "tcl").glob("lib*.zip")):
        add(z, f.relative_to(PY), f.read_bytes())
    package(z, "numpy", {"numpy", "numpy.libs"})
    package(z, "Pillow", {"PIL", "pillow.libs"})


def stockfish(z, folder):
    for name in (ENGINE, "AUTHORS", "Copying.txt", "README.md"):
        add(z, name, (folder / name).read_bytes())
    for sub in ("src", "scripts"):
        for f in sorted((folder / sub).rglob("*")):
            if f.is_file() and f.suffix in {"", ".cpp", ".h", ".sh", ".awk"}:
                add(z, f.relative_to(folder), f.read_bytes())
    add(z, "SOURCE.txt", b"Stockfish 19 - GPLv3 - https://github.com/official-stockfish/Stockfish/tree/sf_19\n"
        b"Source and build scripts included. Embedded network: use the UCI export_net command\n"
        b"or https://tests.stockfishchess.org/api/nn/nn-1a298aa575a0.nnue\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stockfish_dir", type=Path)
    args = parser.parse_args()
    if sys.platform != "win32" or sys.version_info[:2] != (3, 14) or sys.maxsize < 2**32:
        parser.error("Windows x64 Python 3.14 gerekli")
    OUT.mkdir(exist_ok=True)
    for name in ("python", "stockfish"):
        target = OUT / (name + ".zip")
        temp = target.with_suffix(".tmp")
        with ZipFile(temp, "w") as z:
            if name == "python":
                runtime(z)
            else:
                stockfish(z, args.stockfish_dir)
        digest = hashlib.sha256(temp.read_bytes()).hexdigest()
        temp.replace(target)
        target.with_suffix(".sha256").write_text(digest + "\n", encoding="ascii")
        print(name, target.stat().st_size, digest)

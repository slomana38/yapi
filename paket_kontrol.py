"""Baslat.cmd --test ile taşınabilir paketi ağ ve ekran yakalama olmadan sınar."""
from pathlib import Path
import json
import os
import sys
import tempfile
import tkinter as tk
import runpy
from unittest.mock import patch
from PIL import Image
import numpy as np
from motor import Engine, DEFAULT, PORTABLE
from konum import Position

root = Path(__file__).resolve().parent
assert all(Path(p).resolve().is_relative_to(root) for p in sys.path), sys.path
assert DEFAULT == PORTABLE and PORTABLE.is_file()
assert np.asarray(Image.new("RGB", (8, 8))).shape == (8, 8, 3)
window = tk.Tk()
window.withdraw()
app = runpy.run_path(str(root / "ekran.pyw"))["App"](window)
try:
    window.update_idletasks()
    assert Path(app.path).is_file()
    if not os.environ.get("YAPI_EXE_DATA") and not (root / "ayarlar.json").exists():
        assert Path(app.path) == PORTABLE
    print("Tk", window.tk.call("info", "patchlevel"), "Python", sys.version.split()[0], "NumPy", np.__version__)
finally:
    app.exit()

if os.environ.get("YAPI_EXE_DATA"):
    # Use an isolated profile so the packaged test cannot overwrite user settings.
    with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {"YAPI_EXE_DATA": folder}):
        profile = Path(folder).resolve()
        app_type = runpy.run_path(str(root / "ekran.pyw"))["App"]
        assert app_type.__init__.__globals__["CONFIG"] == profile / "ayarlar.json"

        def descendants(widget):
            for child in widget.winfo_children():
                yield child
                yield from descendants(child)

        window = tk.Tk()
        window.withdraw()
        app = app_type(window)
        try:
            window.update_idletasks()
            assert any(hasattr(w, "logo") and str(w.cget("image")) == str(w.logo)
                       for w in descendants(window)), "Logo yüklenmedi"
            app.box = [10, 20, 610, 620]
            app.rev.set(True)
            app.path = str(PORTABLE)
            app.save()
            config = profile / "ayarlar.json"
            saved = json.loads(config.read_text(encoding="utf8"))
            assert saved["path"] == "" and saved["box"] == app.box and saved["reverse"] is True
        finally:
            app.exit()
        window = tk.Tk()
        window.withdraw()
        app = app_type(window)
        try:
            assert Path(app.path) == PORTABLE
            assert app.box == saved["box"] and app.rev.get() is True
            assert json.loads(config.read_text(encoding="utf8")) == saved
            print("EXE logo ve profil OK")
        finally:
            app.exit()

engine = Engine(PORTABLE)
try:
    pos = Position()
    engine.submit((1, pos.fen(), [], True))
    token, result, error = engine.results.get(timeout=30)
    assert not error and result[0] in dict(pos.moves()), (error, result)
    print("Stockfish OK", result)
finally:
    engine.close()

"""Baslat.cmd --test ile taşınabilir paketi ağ ve ekran yakalama olmadan sınar."""
from pathlib import Path
import sys
import tkinter as tk
import runpy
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
    if not (root / "ayarlar.json").exists():
        assert Path(app.path) == PORTABLE
    print("Tk", window.tk.call("info", "patchlevel"), "Python", sys.version.split()[0], "NumPy", np.__version__)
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

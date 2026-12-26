import json
from pathlib import Path
import tempfile
import time
import tkinter as tk
import unittest
from unittest.mock import patch
from konum import Position
from motor import Settings, Engine, DEFAULT, MAX_THREADS
from test_ekran import ui


def controls(parent):
    for item in parent.winfo_children():
        yield item
        yield from controls(item)


def click(parent,title):
    next(b for b in controls(parent) if isinstance(b,tk.Button) and b['text']==title).invoke()
    parent.update_idletasks() if parent.winfo_exists() else None


class SettingsTest(unittest.TestCase):
    def test_limits(self):
        for bad in [dict(threads=MAX_THREADS+1),dict(ms=99),dict(ms=30001),
                    dict(mode='invalid'),dict(skill=-1),dict(elo=3191),dict(threads=True)]:
            with self.assertRaises(ValueError):
                Settings(**bad)
        self.assertEqual(Settings().options(),{'Threads':1,'Skill Level':20,'UCI_LimitStrength':'false'})
        self.assertEqual(Settings(mode='skill',skill=3).options()['Skill Level'],3)
        opt=Settings(mode='elo',elo=1680).options()
        self.assertEqual((opt['UCI_LimitStrength'],opt['UCI_Elo']),('true',1680))

    def test_dialog(self):
        with tempfile.TemporaryDirectory(dir='.') as folder:
            cfg=Path(folder)/'ayarlar.json'
            base=dict(box=[10,20,610,620],reverse=True,path=str(DEFAULT))
            cfg.write_text(json.dumps(base))
            with patch.dict(ui['App'].__init__.__globals__,CONFIG=cfg,REF=Path(folder)/'ref.npy'):
                root=tk.Tk()
                root.withdraw()
                app=ui['App'](root)
                try:
                    def open_dialog():
                        app.settings_dialog()
                        return next(w for w in root.winfo_children() if isinstance(w,tk.Toplevel))
                    w=open_dialog()
                    click(w,'Hedef Elo')
                    next(c for c in controls(w) if isinstance(c,tk.ttk.Checkbutton)
                         and 'Tam güç hamlesini göster' in c['text']).invoke()
                    items={c.winfo_name():c for c in controls(w) if isinstance(c,tk.Spinbox)}
                    elo,ms,threads=(items[k] for k in ('elo','ms','threads'))
                    for item,value in [(elo,1660),(ms,50),(threads,min(2,MAX_THREADS))]:
                        item.delete(0,'end')
                        item.insert(0,str(value))
                    click(w,'Kaydet')
                    self.assertEqual(json.loads(cfg.read_text()),base)
                    ms.delete(0,'end')
                    ms.insert(0,'550')
                    click(w,'Kaydet')
                    data=json.loads(cfg.read_text())
                    self.assertEqual(data.pop('engine'),dict(mode='elo',skill=20,elo=1660,ms=550,threads=min(2,MAX_THREADS),show_full=True))
                    self.assertIs(data.pop('topmost'),False)
                    # Portable launcher stores its bundled engine as a relative default.
                    expected=dict(base,path='' if ui['EXE_DATA'] else str(DEFAULT))
                    self.assertEqual(data,expected)
                    self.assertEqual(app.path,str(DEFAULT))
                    self.assertIn('GÜÇ SINIRLI',app.mode_label['text'])
                    self.assertIn('1660 ELO',app.mode_label['text'])
                    self.assertEqual(app.mode_label['fg'],ui['WARN'])
                    w=open_dialog()
                    click(w,'Seviye')
                    next(c for c in controls(w) if c.winfo_name()=='skill_slider').set(3)
                    w.update()
                    click(w,'Kaydet')
                    self.assertEqual(app.settings.skill,3)
                    self.assertTrue(app.settings.show_full)
                    self.assertIn('3/20',app.mode_label['text'])
                    self.assertEqual(app.mode_label['fg'],ui['WARN'])
                    w=open_dialog()
                    click(w,'Varsayılanlar')
                    click(w,'İptal')
                    self.assertEqual(app.settings.mode,'skill')
                    w=open_dialog()
                    click(w,'Varsayılanlar')
                    click(w,'Kaydet')
                    self.assertEqual(app.settings,Settings())
                    self.assertIn('TAM GÜÇ',app.mode_label['text'])
                    self.assertEqual(app.mode_label['fg'],ui['DIM'])
                finally:
                    app.exit()

    def test_topmost_preserves_analysis(self):
        with tempfile.TemporaryDirectory(dir='.') as folder:
            cfg=Path(folder)/'ayarlar.json'
            with patch.dict(ui['App'].__init__.__globals__,CONFIG=cfg,REF=Path(folder)/'ref.npy'):
                root=tk.Tk()
                root.withdraw()
                app=ui['App'](root)
                try:
                    ui['paint'](app.canvas,app.preview,False,move='e2e4')
                    items=app.canvas.find_all()
                    self.assertEqual(app.canvas.type(items[-1]),'line')
                    coords=app.canvas.coords(items[-1])
                    for enabled in (True,False):
                        app.toggle_topmost()
                        self.assertIs(json.loads(cfg.read_text())['topmost'],enabled)
                        self.assertEqual(app.canvas.find_all(),items)
                        self.assertEqual(app.canvas.coords(items[-1]),coords)
                        self.assertEqual(bool(root.attributes('-topmost')),enabled)
                finally:
                    app.exit()

    @unittest.skipUnless(DEFAULT.exists(),'Stockfish gerekli')
    def test_modes(self):
        for mode in ['full','skill','elo']:
            with self.subTest(mode=mode):
                e=Engine(DEFAULT,Settings(mode=mode,ms=300,skill=0,elo=1320,threads=min(2,MAX_THREADS)))
                try:
                    p=Position()
                    for token in range(2):
                        e.submit((token,p.fen(),[],p.white))
                        seq,result,error=e.results.get(timeout=18)
                        self.assertIsNone(error)
                        self.assertEqual(seq,token)
                        self.assertIn(result[0],dict(p.moves()))
                        p=dict(p.moves())[result[0]]
                finally:
                    e.close()
                self.assertFalse(e.thread.is_alive())

    @unittest.skipUnless(DEFAULT.exists(),'Stockfish gerekli')
    def test_interrupt(self):
        e=Engine(DEFAULT,Settings(ms=30000))
        try:
            e.submit((1,Position().fen(),[],True))
            end=time.monotonic()+12
            while not e.searching and time.monotonic()<end:
                time.sleep(.05)
            self.assertTrue(e.searching)
            time.sleep(.2)
        finally:
            e.close()
        self.assertEqual(e.proc.poll(),0)


if __name__=='__main__':
    unittest.main(verbosity=2)


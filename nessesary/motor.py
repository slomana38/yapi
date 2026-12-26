from dataclasses import dataclass
import os
from pathlib import Path
import queue
import subprocess
import threading
import time

PORTABLE=Path(__file__).resolve().parent/'.yapi'/'stockfish'/'stockfish-windows-x86-64-universal.exe'
LEGACY=Path(r'C:\workspace\Stockfish-19\stockfish\stockfish-windows-x86-64-universal.exe')
DEFAULT=PORTABLE if PORTABLE.is_file() or not LEGACY.is_file() else LEGACY
MAX_THREADS=min(1024,os.cpu_count() or 1)
MODES={'full':'Tam güç','skill':'Seviye','elo':'Hedef Elo'}
RANGES={'skill':(0,20),'elo':(1320,3190),'ms':(100,30000),'threads':(1,MAX_THREADS)}


@dataclass(frozen=True)
class Settings:
    mode: str='full'
    skill: int=20
    elo: int=1800
    ms: int=700
    threads: int=1
    show_full: bool=False

    def __post_init__(self):
        if type(self.show_full) is not bool:
            raise ValueError('Tam güç gösterimi açık veya kapalı olmalı.')
        if self.mode not in MODES:
            raise ValueError('Güç modunu seçin.')
        for key,(low,high) in RANGES.items():
            value=getattr(self,key)
            if type(value) is not int or not low<=value<=high:
                raise ValueError(f'{low} ile {high} arasında bir tam sayı girin.')

    @property
    def title(self):
        return {'full':'Tam güç','skill':f'Seviye {self.skill}/20','elo':f'{self.elo} Elo'}[self.mode]

    @property
    def limited(self):
        return self.mode=='elo' or (self.mode=='skill' and self.skill<20)

    def options(self):
        options={'Threads':self.threads,'Skill Level':self.skill if self.mode=='skill' else 20,
                 'UCI_LimitStrength':'true' if self.mode=='elo' else 'false'}
        if self.mode=='elo':
            options['UCI_Elo']=self.elo
        # With weakening Stockfish may select any of four candidate moves.
        if self.mode!='full':
            options['MultiPV']=4
        return options


class Engine:
    def __init__(self,path,settings=Settings()):
        self.settings=settings
        self.lines=queue.Queue()
        self.results=queue.Queue()
        self.jobs=queue.Queue()
        self.closed=False
        self.path=path
        self.proc=None
        self.lock=threading.Lock()
        self.searching=False
        self.thread=threading.Thread(target=self.run,daemon=True)
        self.thread.start()

    def send(self,cmd):
        self.proc.stdin.write(cmd+'\n')
        self.proc.stdin.flush()

    def read(self):
        for line in self.proc.stdout:
            self.lines.put(line.strip())
        self.lines.put(None)

    def until(self,word,seconds=12):
        end=time.monotonic()+seconds
        while True:
            try:
                line=self.lines.get(timeout=max(0,end-time.monotonic()))
            except queue.Empty:
                raise RuntimeError('Motor zamanında yanıt vermedi.')
            if line is None:
                raise RuntimeError('Motor kapandı. Dosyayı kontrol edin.')
            yield line
            if line.split()[:1]==[word]:
                return

    def configure(self,lines):
        for key,value in self.settings.options().items():
            option=next((s for s in lines if s.startswith('option name '+key+' type ')),None)
            if not option:
                raise RuntimeError(f'Motor {key} ayarını desteklemiyor.')
            parts=option.split()
            if isinstance(value,int):
                low=int(parts[parts.index('min')+1])
                high=int(parts[parts.index('max')+1])
                if not low<=value<=high:
                    raise RuntimeError(f'{key} için motorun aralığı {low}–{high}.')
            self.send(f'setoption name {key} value {value}')

    def submit(self,job):
        with self.lock:
            self.jobs.put(job)
            if self.searching:
                try:
                    self.send('stop')
                except OSError:
                    pass

    def read_search(self,ms,white):
        scores={}
        bounds={}
        for line in self.until('bestmove',12+ms/1000):
            t=line.split()
            if t[:1]==['info'] and 'score' in t and 'pv' in t:
                i=t.index('score')
                n=int(t[i+2])*(1 if white else -1)
                move=t[t.index('pv')+1]
                depth=t[t.index('depth')+1]
                if 'lowerbound' in t or 'upperbound' in t:
                    if t[i+1]=='cp':
                        sign='≥' if ('lowerbound' in t)==white else '≤'
                        bounds[move]=(move,sign,n,depth)
                else:
                    scores[move]=(move,t[i+1],n,depth)
        best=t[1]
        return best,scores.get(best) or bounds.get(best) or (best,None,0,'')

    def run(self):
        try:
            self.proc=subprocess.Popen([str(self.path)],cwd=str(Path(self.path).parent),
                creationflags=subprocess.CREATE_NO_WINDOW,stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding='utf-8',errors='replace')
            threading.Thread(target=self.read,daemon=True).start()
            self.send('uci')
            lines=list(self.until('uciok'))
            if not any(x.startswith('id name Stockfish') for x in lines):
                raise RuntimeError('Seçilen motor Stockfish değil.')
            self.configure(lines)
            self.send('isready')
            list(self.until('readyok'))
            while not self.closed:
                job=self.jobs.get()
                with self.lock:
                    while not self.jobs.empty():
                        job=self.jobs.get()
                    if job is None or self.closed:
                        break
                    token,start,moves,white=job
                    position='position fen '+start+(' moves '+' '.join(moves) if moves else '')
                    self.send(position)
                    check_ms=self.settings.ms//4 if self.settings.mode!='full' else 0
                    self.send(f'go movetime {self.settings.ms-check_ms}')
                    self.searching=True
                best,score=self.read_search(self.settings.ms-check_ms,white)
                with self.lock:
                    self.searching=False
                    if self.closed or not self.jobs.empty():
                        continue
                    if check_ms and best not in ('0000','(none)'):
                        # A weakened search can emit a synthetic 0 for a move
                        # outside its last PV set. Evaluate only the chosen move.
                        self.send('setoption name UCI_LimitStrength value false')
                        self.send('setoption name Skill Level value 20')
                        self.send('setoption name MultiPV value 1')
                        self.send(position)
                        self.send(f'go movetime {check_ms} searchmoves {best}')
                        self.searching=True
                    else:
                        check_ms=0
                if check_ms:
                    checked,score=self.read_search(check_ms,white)
                    if checked!=best:
                        score=(best,None,0,'')
                    with self.lock:
                        self.searching=False
                        for key,value in self.settings.options().items():
                            if key!='Threads':
                                self.send(f'setoption name {key} value {value}')
                self.results.put((token,score,None))
        except Exception as exc:
            if not self.closed:
                self.results.put((None,None,'Motor hatası · '+str(exc)))
        finally:
            if self.proc:
                try:
                    self.send('quit')
                    self.proc.wait(1)
                except Exception:
                    self.proc.kill()
                    self.proc.wait()
                self.proc.stdin.close()
                self.proc.stdout.close()

    def close(self):
        self.closed=True
        self.submit(None)
        self.thread.join(1.6)
        if self.proc and self.proc.poll() is None:
            self.proc.kill()
            self.thread.join(1)


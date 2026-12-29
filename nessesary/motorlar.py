"""Offline, versioned engine bundles sharing the same NNUE network."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import threading

PACK=Path(__file__).resolve().parent/'.yapi'/'engines'
CACHE=Path(os.environ.get('LOCALAPPDATA') or Path.home())/'Yapi'/'engines'
YAPI={'@yapi-040':'Yapı 0.4.0','@yapi-041':'Yapı 0.4.1'}
_lock=threading.Lock()

def title(path,default):
    return YAPI.get(str(path)) or ('Stockfish 19' if Path(path)==default else 'Özel motor')

def available(path):
    return str(path) in YAPI or bool(path and Path(path).is_file())

def native_cpu():
    try:
        from numpy._core._multiarray_umath import __cpu_features__ as features
        return all(features.get(k) for k in ('X86_V3','AVX512_ICL','AVX512VPOPCNTDQ','AVX512BF16'))
    except (ImportError,AttributeError):
        return False

def verify(file,expected):
    with file.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()==expected

def resolve(path):
    if str(path) not in YAPI:
        return Path(path)
    key=str(path)[-3:]+('-native' if native_cpu() else '-portable')
    with _lock:
        try:
            expected=json.loads((PACK/'manifest.json').read_text('utf8'))[key]
            if len(expected)!=64 or any(c not in '0123456789abcdef' for c in expected):
                raise ValueError
            CACHE.mkdir(parents=True,exist_ok=True)
            dest=CACHE/f'Yapi-{key}-{expected[:12]}.exe'
            if dest.is_file() and verify(dest,expected):
                return dest
            parts=[key+'.head','network.0','network.1',key+'.tail']
            tmp=None
            try:
                with tempfile.NamedTemporaryFile(dir=CACHE,delete=False) as out:
                    tmp=Path(out.name)
                    h=hashlib.sha256()
                    for part in parts:
                        with (PACK/part).open('rb') as f:
                            while chunk:=f.read(1024*1024):
                                h.update(chunk)
                                out.write(chunk)
                if h.hexdigest()!=expected:
                    raise ValueError
                try:
                    tmp.replace(dest)
                except PermissionError:
                    if not dest.is_file() or not verify(dest,expected):
                        raise
                return dest
            finally:
                if tmp is not None:
                    tmp.unlink(missing_ok=True)
        except (ValueError,KeyError,FileNotFoundError) as e:
            raise RuntimeError('Motor paketi eksik veya bozuk. ZIP’in tamamını yeniden çıkarın.') from e
        except OSError as e:
            raise RuntimeError('Motor hazırlanamadı. Disk alanını ve klasör izinlerini kontrol edin.') from e

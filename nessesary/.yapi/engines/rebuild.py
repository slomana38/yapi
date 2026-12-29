"""Rebuild one bundled GPL engine with MinGW GCC 15.2 on Windows x64.
Run with a full Python 3.11+ installation. No network access required.
"""
import argparse, hashlib, os, shutil, subprocess
from pathlib import Path

here=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
p.add_argument('version',choices=['040','041'])
p.add_argument('mode',choices=['portable','native'])
p.add_argument('output',type=Path,help='New working directory')
args=p.parse_args()
work=args.output.resolve()
shutil.copytree(here/'source'/args.version,work)
net=work/'nn-684d0e60e71d.nnue'
with net.open('wb') as out:
    for part in ['network.0','network.1']:
        with (here/part).open('rb') as f:
            shutil.copyfileobj(f,out)
with net.open('rb') as f:
    if hashlib.file_digest(f,'sha256').hexdigest()!='684d0e60e71dc6a995cc5026fa623d46b96ae52931894609e981914cf3dd3d94':
        raise ValueError('NNUE integrity check failed')

def run(*cmd):
    subprocess.run(cmd,cwd=work,check=True,env=dict(os.environ,TMP='.',TEMP='.'))

gcc=shutil.which('g++')
link=['-static','-lpthread','-mcrtdll=ucrt']
if args.mode=='portable':
    run(gcc,'-O3','-std=c++17','-DNDEBUG','-DIS_64BIT','-DUSE_SSE2','-march=x86-64',
        '-mtune=generic','-fno-exceptions','-c','unity_all.cpp','-o','unity_all.o')
    run(gcc,'-o','portable.exe','unity_all.o',*link)
else:
    flags=['-Wall', '-Wcast-qual', '-fno-exceptions', '-std=c++17', '-fno-peel-loops', '-fno-tracer', '-pedantic', '-Wextra', '-Wshadow', '-Wmissing-declarations', '-fipa-cp-clone', '-DNDEBUG', '-O3', '-funroll-loops', '-fno-stack-protector', '-DIS_64BIT', '-DUSE_POPCNT', '-DUSE_AVX2', '-DUSE_AVX512', '-DUSE_VNNI', '-DUSE_AVX512ICL', '-DUSE_SSE41', '-DUSE_SSSE3', '-DUSE_SSE2', '-DUSE_PEXT', '-DARCH=x86-64-avx512icl', '-march=znver4', '-mtune=znver4', '-fwhole-program', '-fvisibility=hidden', '-fno-semantic-interposition']
    for stage in ('generate','use'):
        options=flags+['-fprofile-'+stage+'=profdir']
        run(gcc,*options,'-c','-o','unity_all.o','unity_all.cpp')
        run(gcc,'-o','stockfish.exe','unity_all.o','-lgcov',*link,*options)
        if stage=='generate':
            run(str(work/'stockfish.exe'),'bench')
            profile=work/'profdir'
            dest=profile/str(work).replace(':','~')
            dest.mkdir(exist_ok=True,parents=True)
            for f in list(profile.rglob('*.gcda')):
                if dest!=f.parent:
                    shutil.copyfile(f,dest/f.name)

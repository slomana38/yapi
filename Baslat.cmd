@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
set "PYTHONHOME="
set "PYTHONPATH="
set "TCL_LIBRARY="
set "TK_LIBRARY="
set "PY=.yapi\python"
set "SF=.yapi\stockfish\stockfish-windows-x86-64-universal.exe"
if not exist "ekran.pyw" goto missing
if not exist "paketler\python.zip" goto missing
if not exist "paketler\stockfish.zip" goto missing
if not exist "%PY%\pythonw.exe" goto prepare
if not exist "%SF%" goto prepare
"%SystemRoot%\System32\fc.exe" /b "paketler\python.sha256" ".yapi\python.sha256" >nul 2>&1 || goto prepare
"%SystemRoot%\System32\fc.exe" /b "paketler\stockfish.sha256" ".yapi\stockfish.sha256" >nul 2>&1 || goto prepare
goto launch

:prepare
echo Yapi ilk acilis icin hazirlaniyor. Lutfen bekleyin...
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoLogo -NoProfile -NonInteractive -Command ^
 "$ErrorActionPreference='Stop'; Add-Type -AssemblyName System.IO.Compression.FileSystem; $root=[Environment]::CurrentDirectory; $dest=Join-Path $root '.yapi'; [void][IO.Directory]::CreateDirectory($dest);" ^
 "foreach($n in 'python','stockfish'){ $p=Join-Path $root ('paketler\'+$n); $zip=$p+'.zip'; $hash=$p+'.sha256'; $stream=[IO.File]::OpenRead($zip); try { $actual=[BitConverter]::ToString([Security.Cryptography.SHA256]::Create().ComputeHash($stream)).Replace('-','') } finally { $stream.Dispose() }; if($actual -ne [IO.File]::ReadAllText($hash).Trim()){ throw ('Paket bozuk: '+$n) };" ^
 "$dir=Join-Path $dest $n; $stage=Join-Path $dest ([guid]::NewGuid().ToString()); [IO.Compression.ZipFile]::ExtractToDirectory($zip,$stage); if([IO.Directory]::Exists($dir)){ [IO.Directory]::Move($dir,$stage+'.old') }; [IO.Directory]::Move($stage,$dir); [IO.File]::Copy($hash,(Join-Path $dest ($n+'.sha256')),$true) }"
if errorlevel 1 goto failed
:launch
if /i "%~1"=="--test" goto test
start "" "%PY%\pythonw.exe" -I -B "ekran.pyw"
if errorlevel 1 goto failed
exit /b 0

:test
"%PY%\python.exe" -I -B "paket_kontrol.py"
exit /b %errorlevel%

:missing
echo ZIP dosyasinin tamamini bir klasore cikarin.
goto error
:failed
echo Yapi baslatilamadi. Uygulamayi kapatin ve ZIP'i yazilabilir yeni bir klasore cikarin.
:error
if /i not "%~1"=="--test" pause
exit /b 1

# [⬇ Download Yapı 1.3.0 Windows x64 ZIP](https://github.com/slomana38/yapi/releases/download/v1.3.0/Yapi-Windows-x64.zip)

<p align="center">
  <img src="nessesary/assets/yapi.png" width="88" alt="Yapı logo">
</p>

[Alternatively, download the main branch ZIP](https://github.com/slomana38/yapi/archive/refs/heads/main.zip)

Yapı is a local chess analysis application for Windows. It reads the board on your screen and analyzes it with your chosen engine. You make the moves yourself. The application does not click on websites or require an account or network connection.

> The invisible hand. It is behind everything. (A nod to Ali Koç's famous “yapı”.)

## Getting started

Extract the entire ZIP into a folder. Double-click **Yapı.exe** and keep the adjacent **nessesary** folder with it. Python and the engines are in that folder. The EXE is not digitally signed. Settings and learned examples are stored in local user data.

## Usage

1. Open the chessboard in a separate Chrome or Edge window. Click **Start Yapı (Yapıyı başlat)**. Yapı tries to select the largest visible board.
2. If several boards are visible, use **Next (Sonraki)** to switch between them. You can also select the area manually with **Select board (Tahta seç)**. The outline and small preview show the monitored area.
3. Yapı attempts to recognize pieces locally and can start midgame without saved examples. Orientation and side to move are reassessed for new games. If needed, use **Correct pieces (Taşları düzelt)** to fix uncertain squares. Remove incorrectly learned examples in **Memory (Hafıza)**.
4. Confirm the requested information if board orientation, side to move, castling or en passant rights are unclear. You do not need to copy a FEN. Suggestions stay hidden until the position is verified.
5. **Stop (Durdur)** ends monitoring. Make moves yourself.

## Background monitoring

You can switch to another application with Alt+Tab. Yapı tries to monitor the selected window. **Always on top (Üstte tut)** keeps the main window in front and saves the preference. If minimizing the chess window interrupts capture, Yapı tries to restore it in the background without taking focus. If Windows or the browser does not provide an image, you may need to restore the window yourself. Switching tabs in the same window can make the chess image unavailable. The position is verified again when the image returns.

## Engine settings

Under **Settings → Analysis engine (Ayarlar → Analiz motoru)**, choose Stockfish 19 (default), Yapı 0.4.0 or Yapı 0.4.1. You can also select an external engine file. The same section lets you adjust strength mode, analysis time and thread count. Level and target Elo limits are available. Target Elo is not a measured rating on this computer. With strength limited, enable **Show full-strength move (Tam güç hamlesini göster)** to display the full-strength move in green and the limited-strength move in red. Evaluation is shown from White's perspective.

Yapı 0.4.1 preserves the move selected by the reference vote. Greater playing strength is not guaranteed. Each Yapı engine is prepared offline on first analysis under %LOCALAPPDATA%\Yapi\engines and uses approximately 142 MB. The rebuild script and shared network parts under engines can be used to rebuild offline.

## Limitations and local data

Automatic recognition cannot be guaranteed for every piece set. Animations, overlays, low resolution or unfamiliar pieces may require correction. A single image cannot always establish the side to move or special rights. Missing move history may leave repetition and the 50-move counter incomplete. Windows may request screen capture permission. Use the engine only where permitted.

## Licenses

The Stockfish license is at `nessesary/.yapi/stockfish/Copying.txt` and its source at `nessesary/.yapi/stockfish/src`. Yapı engine sources and license are at `nessesary/.yapi/engines/source` and `nessesary/.yapi/engines/Copying.txt`. The Python license is at `nessesary/.yapi/python/LICENSE.txt`. Dependency licenses are included in the Python packages.

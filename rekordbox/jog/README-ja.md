# Vestax Spin 2 / rekordbox ジョグ実験版 0.2.1

Windows 11 と、PERFORMANCE モードで MIDI 操作を利用できる rekordbox を想定。
外周で一時的に速度を調整し、天面に触れて回すとスクラッチ用の MIDI を送ります。
Windows 上の Spin 2 実機と rekordbox での再生は未検証です。特に内蔵ジョグ設定が仮想ポート名で選択されるかは、環境とバージョンに依存します。

## 1. 本体の信号だけ確認する

既存の MIDI 設定を EXPORT してから rekordbox などの MIDI アプリを終了します。
Spin 2 を USB 接続し、この README と同じフォルダーで PowerShell を開いてください。
Python 3.11 または 3.12 を想定しています。初回のみ仮想環境を作り、依存ライブラリを導入します。

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install python-rtmidi
.\.venv\Scripts\python.exe bridge.py --list
.\.venv\Scripts\python.exe bridge.py --monitor
```

入力は Vestax MIDI In、XMOS Spin 2、Vestax Spin 2 から自動選択します。
表示が違う場合や複数ある場合は `--input "表示された入力名"` を追加します。
`--monitor` は出力ポートを開きません。物理入力の in と送信予定の jog / controls が表示されます。
例は左デッキです。右は回転の番号が 0x11、入出力のノートは 0x91、出力 CC は 0xB1 になります。

| 操作 | in（16進） | jog（既定、16進） |
|---|---|---|
| 外周を正方向へ1刻み | B2 10 41 | B0 21 41 |
| 天面に触れる | 90 3B 7F | 90 36 7F |
| 触れたまま逆方向へ1刻み | B2 10 3F | B0 22 3F |
| 離す | 90 3B 00 または 80 3B xx | 90 36 00 |

左右とも押下・回転・解放を確認し、Ctrl+C で終了します。
回転の中立値 0x40 は送信しません。触れている間の無回転は保持として扱います。
実際の信号が例と異なる場合は、入力名、回転方向、タッチ前後の数行を記録してください。

## 2. 仮想 MIDI ポートを準備する

既に同名の機器がある場合は接続を外し、他の MIDI ルーティングを停止します。
[loopMIDI](https://www.tobias-erichsen.de/software/loopmidi.html) などで、次の名前の仮想ポートを1個ずつ作っておきます。
Windows 11 の MIDI 環境によっては loopMIDI を使えない場合があります。

| ポート名 | 用途 | rekordbox の設定 |
|---|---|---|
| `Spin2 Controls` | PLAY、CUE、EQ などの既存41入力 | 同梱の Spin2-Controls.midi.csv を IMPORT |
| `PIONEER DDJ-ERGO` | ジョグ・タッチ専用 | 内蔵設定のまま。CSV を入れない |

A/B ペア型のループバックを使える場合は2組用意します。B 側に上表の名前、A 側にそれぞれ
`Controls A` と `Jog A` を設定し、起動時に `--controls-out "Controls A" --jog-out "Jog A"` を追加します。
ブリッジが A に送信し、rekordbox が B で受信します。出力先に物理コントローラーを指定しないでください。

## 3. 起動と実機テスト

```powershell
.\.venv\Scripts\python.exe bridge.py --trace
```

1. `Spin 2 ready` の後に rekordbox を起動し、PERFORMANCE → MIDI で上表の設定をします。物理入力側の重複割り当ては無効にします。
2. 両デッキの VINYL を画面でオンにします。本体 SCRATCH は各デッキのタッチ変換だけを切り替えます。初期値は有効で、画面の VINYL とは同期しません。
3. 音量を下げて両デッキに曲を読み込み、PLAY と EQ の左右を確認。SYNC をオフにして、片方だけ再生します。
4. 外周を前後に回して一時的に速度が変わるか、天面に触れて停止し、前後に動かして音が追従し、離して通常再生に戻るか確認します。左右を入れ替えて同じ操作を試します。
5. 通常利用時は表示負荷を抑えるため `--trace` を外します。終了は USB を抜く前に Ctrl+C。解除信号を送り、ポートを閉じます。入力ポートの消失を検知した場合も解除を試みます。アプリの強制終了や出力切断時は保証できません。

## 症状別の切り分け

| 症状 | 操作 |
|---|---|
| 入力がない | --list で物理入力名を確認し、他のアプリが占有していないか確認 |
| 操作方向が逆 | 起動に `--reverse` を追加 |
| 微速でも極端に速い・両方向が同じ | 停止して `--jog-format signed` を追加し、低音量で再確認 |
| 天面を離しても止まったまま | 本体 SCRATCH でタッチ変換をオフにするか Ctrl+C。--monitor で解放信号を確認 |
| PLAY は動くがジョグに反応しない | jog の送信、ポートの綴りと起動順、VINYL を確認。反応しなければ下記の代替モードへ |

### 代替モード

ブリッジと rekordbox を終了し、Spin2 Controls だけを残して次を実行し、rekordbox を再起動します。

```powershell
.\.venv\Scripts\python.exe bridge.py --bend-only
```

回転を PITCH BEND ± の押下に変換し、回転停止から約65msで解放します。物理ボタンを優先します。
このモードはスクラッチに対応しません。元に戻す場合はブリッジと仮想ポートを終了し、従来の物理入力設定に戻してください。
ブリッジは入力専用です。LED 返信、オーディオ出力設定、rekordbox 本体やライセンスの変更は行いません。

## 仕様と検証

- 既存の Mixxx 定義と同じく回転差分を入力値 − 0x40 として解釈します。本体の SCRATCH は 0x90/0x91 0x2D。
- 既定の centered は [別機種の rekordbox 実装例](https://github.com/adamsardo/ddj-s1-rekordbox) に合わせて差分 + 0x40 を送信します。
  signed は [DDJ-ERGO MIDI 表](https://www.pioneerdj.com/-/media/pioneerdj/software-info/controller/ddj-ergo-v/drh1149a_en.pdf) の方向表現に合わせて7ビットの符号付き差分を送ります。+1 / −1 はそれぞれ 0x01 / 0x7F です。どちらも実機調整用の候補です。
- [Pioneer DJ の回答](https://forums.pioneerdj.com/hc/en-us/community/posts/115006897546-MIDI-Learn-Jog-wheel) による標準 MIDI LEARN の制約を踏まえた非公式な実装です。Spin 2 の対応をメーカーが保証するものではありません。
- `py test_bridge.py` は標準ライブラリだけで模擬入力とポート処理を検査します。実機検証では OS、rekordbox 版、ポート名、回転方向、天面の押下・解放、再生復帰の結果を記録してください。

# Vestax Spin 2 用 MIDI マッピング

Mixxx 2.5 以降向けの 2 デッキ用プリセットです。添付の Spin 2 用 djay Pro マッピングから入力番号を取り、Kassidy の Traktor 用 TSI で基本操作、ジョグタッチ、SAMPLER レイヤー、LED 出力を照合しています。

## インストール

1. Spin 2 を USB 接続し、Mixxx の **設定 → コントローラー → Open User Mapping Folder** を開きます。
2. ZIP 内の `Vestax-Spin-2.midi.xml` と `Vestax-Spin-2-scripts.js` を、表示されたフォルダー直下にコピーします。
3. コントローラー設定を開き直し、機器一覧の **XMOS Spin 2**（表示名は OS により異なります）を選択します。**Vestax Spin 2 (XMOS)** プリセットを選択して有効化します。
4. 本体の内蔵オーディオを使う場合は、**設定 → サウンドハードウェア**で Main と Headphones の出力先・チャンネルを設定します。MIDI の MONITORING ボタンは、ここで設定したヘッドホン出力への試聴を切り替えます。

## 操作

| 本体の操作 | 通常 | SHIFT を押しながら |
| --- | --- | --- |
| PLAY | 再生／一時停止 | 停止して曲頭へ |
| SET CUE | Mixxx の CUE ボタン（キューモード設定に従う） | ビートジャンプで戻る |
| CUE PLAY | メインキューから再生 | ビートジャンプで進む |
| SYNC | 同期を切り替え | スリップモードを切り替え（Traktor の Flux 相当） |
| MONITORING | ヘッドホン試聴を切り替え | キーロックを切り替え |
| PITCH BEND −／＋ | 押している間だけテンポを下げる／上げる | テンポを細かく下げる／上げる |
| ジョグ | 外周でピッチベンド。SCRATCH 有効時は天面タッチでスクラッチ | 曲内移動 |
| SCRATCH | スクラッチ動作を切り替え。初期状態は有効 | 同じ |
| TOUCH STRIP | 曲中の位置に直接移動 | 同じ |
| AUTO LOOP −／中央／＋ | ループ長を半分にする／ループ開始・解除／2 倍にする | 同じ |
| BOUNCE LOOP 1/8・1/4・1/2 | ホールド中だけループロール | 指定の長さのループを切り替え |
| CUE 1–3 | ホットキューを設定・呼び出し | 対応するホットキューを消去 |
| FX ON | 対応する FX ユニットをそのデッキに適用・解除 | 次の FX チェーンプリセット |
| FX PARAMETER | Dry/Wet | 同じ |
| CURSOR ↑／↓ | ライブラリー内を上下へ移動 | 同じ |
| LOAD 左／右 | 選択曲をデッキ 1／2 へ読み込む | 同じ |
| REC | 録音開始／停止 | 同じ |

各デッキの TEMPO、GAIN、3 バンド EQ、FILTER、チャンネルフェーダーと中央のクロスフェーダーも割り当て済みです。フェーダーやつまみにはソフトテイクオーバーがあり、画面上の値を通過するまで反応しない場合があります。FILTER は Mixxx のクイックエフェクトを操作します。スキンで対象デッキのクイックエフェクトを Filter に設定してください。

### SAMPLER ボタンを押している間

- **FX 操作**。BOUNCE LOOP の 1/8・1/4・1/2 で、FX PARAMETER の操作先を FX スロット 1・2・3 のメタノブへ切り替えます。同じボタンをもう一度押すか、SAMPLER を離すと Dry/Wet に戻ります。CUE 1–3 は、対応する FX スロットのオン／オフです。左は FX ユニット 1、右は FX ユニット 2 を使います。使うエフェクトを Mixxx の画面で各スロットに読み込んでください。
- **SHIFT + SAMPLER**。左の 6 ボタンがサンプラー 1–6、右の 6 ボタンが 7–12 です。各デッキで BOUNCE LOOP の 1/8・1/4・1/2、CUE 1・2・3 の順です。サンプラーが足りない場合は Mixxx の設定で表示数を増やし、使うスロットに音源を読み込みます。ボタンを押すとその音源を先頭から再生します。

## 確認と調整

添付から取り出した MIDI 入力との照合、XML と JavaScript の構文検証、模擬 MIDI 入力による操作検証を実施しました。Spin 2 実機でのジョグ感度・方向、LED の色やレベルメーター表示、内蔵音声出力は未確認です。

ジョグの向きが逆の場合は、同梱 JavaScript の冒頭にある `jogDirection` を `-1` に変更します。スクラッチの感度は `jogTicksPerRevolution`（初期値 300）、外周のピッチベンドは `jogBendScale`、SHIFT を押したときの移動量は `seekSecondsPerTick` で調整できます。変更後はプリセットを読み込み直してください。

MIDI の入出力を確認するには、Mixxx を `--controller-debug` 付きで起動します。Ubuntu で MIDI 機器として認識されているかは `aconnect -l` でも確認できます。確認用の信号は次のとおりです。

| 操作 | 左 | 右 |
| --- | --- | --- |
| PLAY（押す） | `90 2E` | `91 2E` |
| ジョグ回転（中央値 `40`） | `B2 10` | `B2 11` |
| ジョグ天面タッチ（押す） | `90 3B` | `91 3B` |
| TOUCH STRIP | `B0 1D` | `B1 17` |
| TEMPO | `B0 1B` | `B1 11` |
| チャンネルフェーダー | `B0 1C` | `B1 16` |

## 参考資料

- [DJ TechTools — Vestax Spin 2 v1.20 Kassidy](https://maps.djtechtools.com/mappings/1508)
- [Algoriddim — Mapping a MIDI device](https://help.algoriddim.com/user-manual/djay-pro-mac/hardware/midi-mapping/mapping)
- [Vestax Spin 2 Owner’s Manual — Part Names](https://www.manualslib.com/manual/3997406/Vestax-Spin-2.html?page=5)
- [Mixxx 2.5 — Controlling Mixxx](https://manual.mixxx.org/2.5/en/chapters/controlling_mixxx.html)

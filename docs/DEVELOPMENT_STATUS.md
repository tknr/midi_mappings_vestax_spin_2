# 開発状況

## 2026-12-24 初期記録

- 対象は tknr/mixxxx_midi_mappings の Vestax Spin 2。
- 初回コミット 94dcfbc にマッピングと開発文書を収録。マッピング独自の版番号は未確認。
- XML の対象は Mixxx 2.5.0 以降。実機で使用した Mixxx の版は未確認。

## 実装済みの範囲

2 デッキの再生・CUE・SYNC、ミキサー、ジョグ、ループ、ホットキュー、FX、12 サンプラー、LED 制御。
操作の詳細は ../Vestax-Spin-2/README-ja.md を参照。

## 確認済み

- 94dcfbc の XML は Python ElementTree で読み込み成功。JS は node --check を通過。
- ユーザーの実機報告では、Windows 11 の djay Pro が Spin 2 を認識し、本体から操作できた。
Windows で Vestax MIDI In と Vestax MIDI Out の表示も確認済み。
Mixxx での動作確認済み機能は現時点でなし。

## 未解決事項

- Ubuntu で MIDI 入出力ポートを認識し、Mixxx がイベントを受信できるか。
- 左右の識別方法、ボタン解放時の値、フェーダーの範囲、ジョグの相対値とタッチ検出。
- LED の出力先、点灯・消灯値、起動時と再接続時の状態同期。

## 次の課題（推奨順）

1. README-ja.md に従って既存プリセットを有効化し、Mixxx の版、ポート名、読み込み結果を記録する。
2. 左右の PLAY と SET CUE を押して離し、デッキが独立して動作するか確認する。
3. フェーダーの方向と端点、ジョグの感度、SHIFT と SAMPLER の切り替え、LED の同期を確認する。
4. 不一致がある操作に絞って MIDI ログと既存実装を比較し、修正後に再確認する。

## 検証記録の書式

日付 / コミットまたは版 / OS / Mixxx の版 / 入出力ポート / 操作 / MIDI 値 / 期待結果 / 実測結果 / 判定

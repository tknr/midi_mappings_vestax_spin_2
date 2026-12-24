# 開発環境と要件

## 目的

Vestax Spin 2 を Mixxx で操作できるようにする。最初の対象は左右のデッキとミキサー。
本体の操作と Mixxx の反応を対応付け、実機で再現できる形で記録する。

## 動作環境

| 項目 | 内容 |
| --- | --- |
| 開発環境 | Ubuntu Desktop 24.04.5 LTS |
| 比較環境 | Windows 11、djay Pro |
| コントローラー | Vestax Spin 2、USB-B 接続 |
| Windows での表示名 | Vestax MIDI In / Vestax MIDI Out |
| 対象ソフト | Mixxx 2.5 以降。実機で使った版は検証時に記録する |

Ubuntu でのポート名と認識状況は実機で確認する。iOS 版 djay Pro の接続問題は別件として扱う。

## 技術構成

Vestax-Spin-2/ 内の 3 ファイルを基準にする。

- Vestax-Spin-2.midi.xml はプリセット Vestax Spin 2 (XMOS) の入力割り当てとスクリプト参照を定義する。
- Vestax-Spin-2-scripts.js は VestaxSpin2 名前空間でジョグ、SHIFT、サンプラー、LED などを処理する。
- README-ja.md に導入手順、操作表、MIDI 値、参考資料がある。導入時は XML と JS を同じユーザーマッピングフォルダー直下に配置する。

## 参考資料

README-ja.md によると、入力番号は djay Pro 用マッピングを基にし、Kassidy の Traktor 用 TSI と照合している。
v1.20 は Traktor 用資料の版。実機ログと資料が異なる場合は両方を記録する。

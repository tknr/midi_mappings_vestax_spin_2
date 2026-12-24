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
| 対象ソフト | Mixxx。使用バージョンは初回検証時に記録する |

Ubuntu でのポート名と認識状況は実機で確認する。iOS 版 djay Pro の接続問題は別件として扱う。

## 技術構成案

- Mixxx の MIDI マッピング XML（*.midi.xml）に入力と出力の対応を定義する。
- 左右のデッキは [Channel1] と [Channel2] に分ける。共通操作は対象のコントロールを個別に確認する。
- ジョグや SHIFT 併用など、XML だけでは表現しにくい処理に限り JavaScript を検討する。
- 本体からの入力と LED への出力は別々に記録する。送信値を受信値から推定しない。

## 参考資料

ユーザー指定の DJ TechTools 掲載 Traktor 用 Kassidy v1.20 と Algoriddim の MIDI マッピングガイドを操作対応の参考にする。
v1.20 は参考資料の版を示す。Mixxx 用の割り当ては実機ログと対象バージョンの仕様で確認する。

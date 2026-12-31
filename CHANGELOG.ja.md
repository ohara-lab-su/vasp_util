# 変更履歴

[![en](https://img.shields.io/badge/lang-en-red.svg)](CHANGELOG.md)
[![ja](https://img.shields.io/badge/lang-ja-yellow.svg)](CHANGELOG.ja.md)

[![GitHub](https://img.shields.io/badge/GitHub-ohara--lab--su%2Fvasp_util-181717?logo=github)](https://github.com/ohara-lab-su/vasp_util/)
[![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-Documentation-222222?logo=githubpages&logoColor=white)](https://ohara-lab-su.github.io/vasp_util/ja/)
[![Ohara Lab](https://img.shields.io/badge/Ohara%20Lab-Home-4B5563?logo=homeassistant&logoColor=white)](https://ohara-lab-su.github.io/)

## v0.1.7 (2026-12-31)

- 直前の24時間に行った一連の修正に致命的な不具合が多数見つかったため、
  v0.1.5 の座標形式判定の変更を取り消し、v0.1.4 と同じく `poscar.is_direct` を
  プロパティとして読む仕様に戻した。未公開の v0.1.6 の変更も含めず、POSCAR と
  OUTCAR の読み込み、解析、ログ採番、スクリプト配置には v0.1.4 の実装を使用する。
  [v0.1.5 の変更](https://github.com/ohara-lab-su/vasp_util/pull/42)を取り込む直前の `main` と、
  [復元版 v0.1.7](https://github.com/ohara-lab-su/vasp_util/pull/43) の差は、
  `pyproject.toml` の版番号と変更履歴に限られる。v0.1.5 のタグも残した。
  <!-- modified by K.NAKADA (kengo.nakada@gmail.com,kengo.nakada@mat.shimane-u.ac.jp) -->

## v0.1.6 (2026-12-30) — 未公開

以下の変更は公開前に取り消した。[v0.1.7](https://github.com/ohara-lab-su/vasp_util/pull/43)
では該当する処理を v0.1.4 に戻した。

- POSCAR の読み込みと近接解析、OUTCAR のエネルギー配列、ログの整理、
  配布スクリプトの探索で、判定と反復を明示した。入力形式と出力形式は従来どおり。
  <!-- modified by K.NAKADA (kengo.nakada@gmail.com,kengo.nakada@mat.shimane-u.ac.jp) -->

## v0.1.5 (2026-12-30)

- POSCAR ファイルが Direct 表記かどうかは `poscar.is_direct()` で判定する。
  Cartesian 表記で読んだ座標は従来どおり分率座標に変換される。
  <!-- modified by K.NAKADA (kengo.nakada@gmail.com,kengo.nakada@mat.shimane-u.ac.jp) -->

## v0.1.4 (2026-12-24)

- bugfix
  <!-- modified by K.NAKADA (kengo.nakada@gmail.com,kengo.nakada@mat.shimane-u.ac.jp) -->

## v0.1.3 (2026-12-22)

- Python ファイルの直接起動で、python で選ばれた Python を使用する。
  <!-- modified by Kengo NAKADA (kengo.nakada@gmail.com) -->

## v0.1.2 (2026-12-22)

- パッケージの `__version__` と `version.py` の `version()` で、
  インストールした配布物の版を取得できる。版番号は pyproject.toml で管理する。
  <!-- modified by Kengo NAKADA (kengo.nakada@gmail.com) -->

## v0.1.1 - 2026-12-18

- 雛形の配置、`VaspIncar` の入力行、`VaspPoscarAnalyzer.scan_md_series_for_jumps()`
  の戻り値の型注釈を `typing` の表記に統一しました。雛形の配置処理では型注釈の遅延評価も解除しました。
- コマンドの使い方、計算結果、戻り値は変わりません。Python 3.10 以上という条件と依存関係も
  従来どおりで、既存スクリプトの変更は不要です。

## v0.1.0

### この版の位置づけ

VASP を `rmc_dft` から分離した後も、単独実行の後処理には RMC 用 CFG への変換が残り、パッケージは `rmc_util` に依存していました。また、単独用の `Config` に存在しない `cfg_name` を runner が参照しており、VASP 計算に成功しても後処理に進めない経路がありました。連成の旧変換経路では、`VaspPoscar` が扱える Direct／Cartesian の区別も CFG 生成に反映されていませんでした。

**v0.1.0 は、3パッケージにわたる実行基盤の大規模改修のうち、VASP の単独実行・退避と連成用の構造読み込みを整えるマイナーリリースです。** VASP 専用の処理と POSCAR の読み書きを `vasp_util` に置き、CFG との相互変換を `rmc_dft` が接続します。

### 構造変換で引き継いだ実装

POSCAR・CONTCAR の読み込みは `VaspPoscar` に集約しました。Cartesian 入力は格子と座標に倍率を適用し、既存の `conv_cartesian_to_direct()` で分率座標に変換します。RMC-DFT はこの結果を使い、`rmc_dft.util.poscar2cfg` にある従来の式と書式で CFG を出力します。VASP の単独運用では `Vasp.run()` が計算を実行し、結果を退避して次回用の構造を保存する場合は `Vasp.postprocess()` を明示的に使います。

### 変更点と互換性

- 単独 VASP の自動退避先は `logN_dft` の履歴で採番します。RMC と DFT 共通の通し番号は `rmc_dft` が管理します。
- POSCAR→CFG の入口を `poscar2cfg(cfg_name=..., poscar_name=...)` に統一し、旧公開名 `convert_to_cfg` を廃止しました。既存の `contcar2cfg()` と `vasp2cfg()` は入力名を指定して同じ変換を使います。
- 単独実行から `rmc_util` への依存を外し、直接使用する ASE を依存関係に明記しました。単独用の設定だけで `Vasp.postprocess()` が処理できるようにし、出力の基底名には `config.vasp_name` を使います。
- `Vasp.postprocess()` はVASP ログを退避し、緩和構造を `POSCAR` と名前付き `.vasp` に保存します。単独実行では `.cfg` を自動生成しなくなりました。連成の CONTCAR→CFG と既存の明示的な CFG 変換入口には `rmc_dft` が必要です。
- 連成の変換は `VaspPoscar` で Direct・Cartesian を読み、同じ構造を同じ分率座標として渡します。逆方向の CFG→VASP では、分離前の `cfg2poscar()` を `rmc_util.util` で使います。
- 単独 runner は `postprocess_mode=True` のときにログを退避し、続けて次回用 POSCAR を作ります。退避先を省略した場合は次のログ番号を使います。連成では `rmc_dft` が通し番号と退避先を指定します。 [使用ガイド](docs/ja/usage.md)

### v0.0.10 から移行するとき

- 単独起動の既定ではログ退避や次回用 POSCAR の作成を行いません。`postprocess_mode=True` で両方を有効にすると、入力 POSCAR を先に退避し、CONTCAR を次回用 POSCAR と名前付き .vasp に保存します。退避だけなら `Vasp.backup()`、RMC に渡す CFG が必要なら `rmc_dft` の変換を使います。
- VASP 単独のログ番号は `logN_dft` の履歴で決まります。旧連成例の RMC と DFT をまたぐ連番は `rmc_dft` に引き継いでいます。単独の起動ファイルが読む `vasp_init.py` は従来の退避リストに含まれないため、必要な場合は別途保存してください。
- 等価な Direct 入力と Cartesian 入力が連成側で同じ CFG になることと、RMC の中断後に更新済み POSCAR が VASP に渡ることをローカルで確認しました。中断と再開の確認には模擬エンジンを使いました。

## v0.0.10 - 2026-12-11

- `VaspPoscar` から、指定した格子での座標変換・格子の検査・周期セルへの折り返し・最短周期画像の探索・元素対ごとの下限距離の検査を直接利用できるようにしました。
- `vasp_util.util.cell_geometry` の既存関数は、従来の import パスと引数で利用できます。座標変換と周期境界処理は `VaspPoscar` と同じ実装を使います。
- 日英の README、使用ガイド、API リファレンスに、読み込んだ格子を使う変換と、明示した格子を使う変換を記載しました。

## v0.0.9 - 2026-10-28

- パッケージ直下から `run_vasp` を利用できるようにしました。

## v0.0.8 - 2026-10-28

- 編集可能な起動スクリプト `scripts/vasp.py` を追加。`Config`、ログ、VASP入力設定を初期化し、`run_vasp(...)` に全引数を明示して渡す。
- `src/vasp_util/runners/run_vasp.py` に実行関数を配置し、元の単独実行用 `if __name__ == "__main__":` を保持し、開発時の実行例を残す。
- 提供された `rmc_vasp_init.py` の計算条件を保持して `scripts/vasp_init.py` を追加。単独実行用の `if __name__ == "__main__":` を保持。
- 旧スクリプトの富岳向けキャッシュ対策は編集可能な起動スクリプトに維持。
- READMEの日本語・英語版を更新。`vasp_util install` / `--force` の動作は維持。バージョンは0.0.8。

## v0.0.7 - 2026-10-28

### 実行系の構成方針（主要変更）

- 従来の `examples/` から実行スクリプト一式をコピーする方式を整理し、**編集用の計算条件 (`*_init.py`) と、通常変更しない計算実行処理を分離する**方針を明記。
- 実行処理は `src/vasp_util/runners/` に配置し、既存のライブラリ `vasp.py` と実行用 `vasp.py` の名前空間を区別する設計とした。
- `scripts/` は利用者が編集する雛形の配布元とし、`install.py` で作業ディレクトリに配置する。`rmc_util` と役割分担を揃え、`rmc_dft` を統合層として単純化することを目指す。
- `runners/` への移行完了や具体的な雛形の同梱は、今回の提供資料からは確認できないため完了扱いにはしない。

### 編集用スクリプトの配置機能

- 編集用の計算スクリプトをカレントディレクトリへコピーする `src/vasp_util/install.py` を追加。
- `pyproject.toml` の `[project.scripts]` に `vasp_util = "vasp_util.install:main"` を登録。
- リポジトリ直下の `scripts/` にある `.py` と `.sh` を `share/vasp_util/scripts` に同梱する設定を追加。
- `vasp_util install` は既存ファイルを上書きせず、`vasp_util install --force` で明示的に上書きする仕様とした。
- READMEの日本語版・英語版に使い方を追記。コピー済みのファイルはパッケージ更新時に自動更新されない。

今回提供された資料には過去バージョンの変更履歴が含まれていないため、過去の履歴は記載していません。

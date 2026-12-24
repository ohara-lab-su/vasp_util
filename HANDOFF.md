# VASP_Util 開発引継書

2026-12-12 時点のローカル基準は `develop` の `700e2c3`。配布名は `vasp-util`、import と CLI は `vasp_util`、TOML は `0.1.0`、Python は 3.10 以上。比較対象は本リポジトリの `v0.0.10` と VASP 分離直前の `rmc_dft` の `b4123ac`。

## ディレクトリ・クラス・入口

| 場所 | 役割 |
| --- | --- |
| [src/vasp_util/](src/vasp_util/) | `Config` が実行環境を管理。`Vasp` が実行、入力検査、退避と緩和構造の保存を担当し、`VaspLog` が結果収集とファイルのコピーを担う。`VaspIncar`・`VaspKpoints`・`VaspPotcarBuilder` は各入力形式、`VaspOutcar` は結果の読み取り。 |
| [vasp_poscar.py](src/vasp_util/vasp_poscar.py)・[vasp_poscar_analyzer.py](src/vasp_util/vasp_poscar_analyzer.py) | `VaspPoscar` が格子・座標・周期セルの処理、`VaspPoscarAnalyzer` が近接や変位などの構造解析。 |
| [util/](src/vasp_util/util/) | 構造コピー、VASP5、XDATCAR、POTCAR、単独の採番。`cell_geometry.py` の公開関数は互換用で、幾何処理は `VaspPoscar` に委譲する。`poscar2cfg.py` は旧入口で、呼んだ場合のみ統合側の変換へ委譲する。 |
| [runners/](src/vasp_util/runners/)・[scripts/](scripts/) | `run_vasp.py` が単独 runner。編集・配置する例は `vasp.py` と `vasp_init.py`。`vasp_util install` は `scripts/` の対象をコピーする。作業側の `config.yml` は起動に必要だが、この CLI のコピー対象外。追跡される設定例は [src 内の config.yml](src/vasp_util/config.yml)。 |
| [docs/ja/](docs/ja/)・[docs/en/](docs/en/) | 単独起動、座標変換、入力・出力クラス。更新時は [README](README.ja.md)、[使用ガイド](docs/ja/usage.md)、[Vasp API](docs/ja/vasp.md)、[CHANGELOG](CHANGELOG.ja.md) を同じ仕様に揃える。 |

## 今回の方針と呼び出し順

- 単独は `scripts/vasp.py` → `vasp_init.run_vasp_init()` → `vasp_util.runners.run_vasp()` → `Vasp.run()`。既定の `postprocess_mode=False` では自動退避と次回用 POSCAR へのコピーを行わない。`True` で後処理を明示し、退避先省略時は `logN_dft` だけから採番する。退避のみの公開入口は `Vasp.backup()`。
- `Vasp.postprocess()` は収集 → 退避 → 有効な CONTCAR を作業用 POSCAR と名前付き `.vasp` に保存する順序。計算に使った入力 POSCAR が退避先に残る。単独設定では出力の基底名を `vasp_name` から得る。CONTCAR→CFG、RMC と共通の番号、番号付き init の選択は `rmc_dft` の責務。
- POSCAR と CONTCAR は `VaspPoscar` が読み、Cartesian 入力は倍率を格子と座標へ適用して既存の `conv_cartesian_to_direct()` で分率座標に揃える。CFG の換算式と書式は `rmc_dft.util.poscar2cfg` の責務。互換用 util は既存の署名を保つ。新しい例や通常のクラス利用では公開クラスを直接呼び、同じ計算を別経路で実装しない。
- `vasp_util` の単独 import と実行に `rmc_util`、`rmc_dft` は不要。ASE は直接依存。旧変換入口の実行時だけ `rmc_dft` を必要とする。統合側の旧 `rmc_dft.vasp.*` は同じ定義元を再公開する。

## 検証と残件

- 一時環境の配布物で単独 import を確認した。等価な Direct／Cartesian の CFG 出力はバイト一致した。VASP 分離直前の通常・手動例と照合し、実際の SIGINT を受けて CFG を書く模擬 RMC 子プロセスから更新済み構造を受け取り、次段の VASP が使う POSCAR を退避するまで確認した。日英 Pages はローカルで生成済み。実 VASP・PBS・公開反映は未確認。
- `VaspLog.backup_result()` の既定リストにあるのは統合用 `rmc_vasp_init.py`。単独の `vasp_init.py` と番号付き init は退避されないことを実際に確認した。実行時に読むファイルと退避するファイルを同一視しない。ログ対象の変更は別件で判断する。

## インストール済みの配布版を確認する

<!-- modified by K.NAKADA (kengo.nakada@gmail.com,kengo.nakada@mat.shimane-u.ac.jp) -->

`vasp_util.__version__` と `vasp_util.version` の `version()` は、
導入済みの `vasp-util` の配布メタデータから版を返す。版番号は
`pyproject.toml` の `[project].version` で管理する。配布メタデータが
見つからないソースツリーでは `None` を返す。

## 配布スクリプトの直接起動

<!-- modified by K.NAKADA (kengo.nakada@gmail.com,kengo.nakada@mat.shimane-u.ac.jp) -->

v0.1.3 の対象スクリプトは、直接起動時に PATH 上の `python` を使用する。

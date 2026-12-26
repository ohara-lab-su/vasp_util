# POSCAR 形式から RMC_POT の CFG への変換

`vasp_util.util.poscar2cfg` は過去の VASP 向け import を維持します。変換には `rmc_dft` が必要です。新しいコードからは `rmc_dft.util.poscar2cfg` の関数を使えます。

POSCAR・CONTCAR の読み込みは `VaspPoscar` に集約しました。Cartesian 入力は格子と座標に倍率を適用し、既存の `conv_cartesian_to_direct()` で分率座標に変換します。RMC-DFT はこの結果を使い、`rmc_dft.util.poscar2cfg` にある従来の式と書式で CFG を出力します。VASP の単独運用では `Vasp.run()` が計算を実行し、結果を退避して次回用の構造を保存する場合は `Vasp.postprocess()` を明示的に使います。

| 関数 | 入力 | 出力 |
| --- | --- | --- |
| `poscar2cfg(cfg_name, poscar_name=None, logger=None)` | 指定したファイル。省略時は `POSCAR` | `<cfg_name>.cfg` |
| `contcar2cfg(cfg_name, logger=None)` | 作業ディレクトリの `CONTCAR` | `<cfg_name>.cfg` |
| `vasp2cfg(vasp_name, cfg_name=None, logger=None)` | `<vasp_name>.vasp` | `<cfg_name>.cfg`。省略時は `<vasp_name>.cfg` |

入力は元素記号行を含む VASP5 形式で、Direct と Cartesian のどちらも使えます。 CFG の型番号と原子順は POSCAR の元素ブロック順に対応します。各関数は成功時に `True`、入力を開けない場合に `False` を返します。入力形式の異常や出力エラーは例外になります。

```{eval-rst}
.. automodule:: vasp_util.util.poscar2cfg
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:
```

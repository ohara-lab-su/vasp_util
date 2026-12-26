# VASP の入出力と構造解析

[![en](https://img.shields.io/badge/lang-en-red.svg)](https://ohara-lab-su.github.io/vasp_util/)
[![ja](https://img.shields.io/badge/lang-ja-yellow.svg)](https://ohara-lab-su.github.io/vasp_util/ja/)

[![GitHub](https://img.shields.io/badge/GitHub-ohara--lab--su%2Fvasp_util-181717?logo=github)](https://github.com/ohara-lab-su/vasp_util/)
[![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-Documentation-222222?logo=githubpages&logoColor=white)](https://ohara-lab-su.github.io/vasp_util/ja/)
[![Ohara Lab](https://img.shields.io/badge/Ohara%20Lab-Home-4B5563?logo=homeassistant&logoColor=white)](https://ohara-lab-su.github.io/)
`vasp_util` は VASP の入力ファイルを作成し、計算結果から原子配置や
構造の時間変化を調べるための Python ライブラリである。

初期構造は POSCAR から読み込み、格子と原子座標を確認する。
計算条件には INCAR と KPOINTS を使う。RMC と組み合わせる場合は、
RMC で得た配置を VASP の計算に渡し、構造を比較できる。

```{toctree}
:maxdepth: 2

usage
manual_reference
api/index
```

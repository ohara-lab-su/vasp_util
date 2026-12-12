#!/usr/bin/env python
# K.NAKADA, kengo.nakada@gmail.com
#
# convert from VASP POSCAR file to RMC_POT cfg file
# python3 ./Rvasp2cfg_nonLIB2025.py input_file_name_without_extention
################################################################################
# 2025.06.19
# vasp -> cfg
#
# 2018.08.17
#  Python2/3 両対応
#
# 2014.10.08
#    Rvasp2cfg.py に仕様を合わせる
#    --> オプション関係を追加
#
# 2014.10.01
#    1st version
#
################################################################################
from __future__ import print_function

################################################################################
from typing import Any, Dict, List, Optional, Union, Tuple, Callable, Sequence

import sys
import os
import optparse
import logging

try:
    from x_logger import XLogger
except Exception as e:
    log_level = "INFO"
    logging.basicConfig(level=log_level.upper())
    logger = logging.getLogger(__name__)


def contcar2cfg(
    cfg_name: str,
    logger: Optional[Any] = None,
):
    """作業ディレクトリの CONTCAR から RMC_POT の CFG を作る。

    2025.10.29 に CONTCAR に対応し、POSCAR 形式の読み込みと CFG 出力を共通化した。

    従来の呼び出しを受け付け、rmc_dft.util.poscar2cfg.contcar2cfg() に委譲する。
    この関数を使うには rmc_dft のインストールが必要。

    Args:
        cfg_name: 出力ファイル <cfg_name>.cfg の基底名。
        logger: 入出力ファイル名を記録するロガー。省略時は標準ロガーを使う。

    Returns:
        CFG の書き出しに成功すると True、入力が見つからないか読み込めない場合は False。

    Raises:
        ValueError: 入力の格子、倍率、座標または原子数の記述が不正な場合。
        OSError: 出力 CFG を開くか書くことができない場合。
    """
    from rmc_dft.util.poscar2cfg import contcar2cfg

    return contcar2cfg(cfg_name=cfg_name, logger=logger)



def poscar2cfg(
    cfg_name: str,
    poscar_name: Optional[str] = None,
    logger: Optional[Any] = None,
) -> bool:
    """POSCAR 形式のファイルから RMC_POT の CFG を作る。

    Direct と Cartesian を読み込み、原子の型順を保って CFG に出力する。

    従来の呼び出しを受け付け、rmc_dft.util.poscar2cfg.poscar2cfg() に委譲する。
    この関数を使うには rmc_dft のインストールが必要。

    Args:
        cfg_name: 出力ファイル <cfg_name>.cfg の基底名。
        poscar_name: 入力ファイル名。省略すると作業ディレクトリの POSCAR。
        logger: 入出力ファイル名を記録するロガー。省略時は標準ロガーを使う。

    Returns:
        CFG の書き出しに成功すると True、入力が見つからないか読み込めない場合は False。

    Raises:
        ValueError: 入力の格子、倍率、座標または原子数の記述が不正な場合。
        OSError: 出力 CFG を開くか書くことができない場合。
    """
    from rmc_dft.util.poscar2cfg import poscar2cfg

    return poscar2cfg(cfg_name=cfg_name, poscar_name=poscar_name, logger=logger)


def vasp2cfg(
    vasp_name: str,
    cfg_name: str = None,
    logger: Optional[Any] = None,
):
    """名前付きの .vasp ファイルから RMC_POT の CFG を作る。

    poscar2cfg と異なり、入力は .vasp を付ける前の基底名で指定する。

    従来の呼び出しを受け付け、rmc_dft.util.poscar2cfg.vasp2cfg() に委譲する。
    この関数を使うには rmc_dft のインストールが必要。

    Args:
        vasp_name: 入力 <vasp_name>.vasp の基底名。
        cfg_name: 出力 CFG の基底名。省略すると vasp_name。
        logger: 入出力ファイル名を記録するロガー。省略時は標準ロガーを使う。

    Returns:
        CFG の書き出しに成功すると True、入力が見つからないか読み込めない場合は False。

    Raises:
        ValueError: 入力の格子、倍率、座標または原子数の記述が不正な場合。
        OSError: 出力 CFG を開くか書くことができない場合。
    """
    from rmc_dft.util.poscar2cfg import vasp2cfg

    return vasp2cfg(vasp_name=vasp_name, cfg_name=cfg_name, logger=logger)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )
    logger_ = logging.getLogger("cfg2poscar")
    # logger_ = XLogger(log_level="info", logger_name="vasp2cfg")

    if len(sys.argv) < 2:
        logger_.error("Usage: python Rvasp2cfg_nonLIB2025.py vasp_name [cfg_name]")
        sys.exit(1)

    vasp_name_: str = sys.argv[1]

    if len(sys.argv) >= 3:
        cfg_name_: str = sys.argv[2]
    else:
        cfg_name_: str = vasp_name_

    logger_.info(f"vasp_name = {vasp_name_}")
    logger_.info(f"cfg_name  = {cfg_name_}")

    ret = vasp2cfg(
        vasp_name=vasp_name_,
        cfg_name=cfg_name_,
        logger=logger_,
    )

    if not ret:
        logger_.error("vasp2cfg failed")
        sys.exit(1)

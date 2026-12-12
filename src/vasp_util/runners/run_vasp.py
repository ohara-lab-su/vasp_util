#!/usr/bin/env python
"""
K.NAKADA, kengo.nakada@gmail.com

既存の入力ファイル(INCARなど)を使って計算する
"""

from typing import Any, Dict, List, Optional, Union, Tuple, Callable, Sequence
import os
import sys
import shutil
import subprocess

from vasp_util import (
    Config,
    Vasp,
    VaspIncar,
    VaspKpoints,
    VaspOutcar,
    VaspPotcarBuilder,
    VaspLog,
)

from vasp_util.util import next_log_dir_name as next_log_dir_name

from x_logger import XLogger


def run_vasp(
    config: Config,
    *,
    vasp_log: Optional[VaspLog] = None,
    vasp_incar: Optional[VaspIncar] = None,
    log_dir_vasp: Optional[str] = None,  # backup_dir
    run_mode: Optional[str] = None,
    postprocess_mode: bool = False,
    msg: Optional[str] = None,
    logger: Optional[Any] = None,
):
    """VASP を一回起動し、指定時は成功後に退避と緩和構造の保存を行う。

    後処理を有効にすると、退避先に結果と入力をコピーしてから POSCAR を更新する。
    退避先を省略すると logN_dft の履歴から次の番号を選ぶ。退避対象には
    統合用の rmc_vasp_init.py が含まれ、単独用の vasp_init.py は別途保存する。

    Args:
        config: VASP の設定。実行モードを省略した場合にも参照する。
        vasp_log: VASP ログ管理。省略時は作成する。
        vasp_incar: 設定済みの INCAR。省略時は作成する。
        log_dir_vasp: 退避先。後処理を有効にして省略すると既存ログから採番する。
        run_mode: Vasp.run() に渡す実行モード。省略時は設定を使う。
        postprocess_mode: 成功後に Vasp.postprocess() を呼ぶ場合に True。既定値は False。
        msg: VASP の開始ログに表示する番号などの文字列。
        logger: ログの出力先。省略時は XLogger を作成する。

    Raises:
        SystemExit: VASP の実行または後処理が失敗した場合。
    """
    if logger is None:
        logger = XLogger()

    if vasp_log is None:
        vasp_log = VaspLog(logger=logger)

    if vasp_incar is None:
        vasp_incar = VaspIncar(config=config, logger=logger)

    vasp = Vasp(
        config=config,  # instance
        vasp_log=vasp_log,  # instance
        vasp_incar=vasp_incar,  # instance
        logger=logger,  # instance
    )

    if postprocess_mode and log_dir_vasp is None:
        log_dir_vasp = next_log_dir_name("dft")

    # -----------------------
    # このスクリプト自体をジョブで投げる。mpi だとジョブが システムの mpi run する
    # -----------------------
    if msg:
        logger.info(
            f"=============== DFT(vasp) vasp_dir={log_dir_vasp}, {msg} ============"
        )
    else:
        logger.info(
            f"=============== DFT(vasp) vasp_dir={log_dir_vasp}, {msg} ============"
        )

    ###################
    # ret = vasp.run(mode="job", job_cmd="qsub job_hpcs2024_node2.sh")
    # ret = vasp.run(mode="test")
    # ret = vasp.run(mode="mpi")
    # ret = vasp.run(mode="local")
    # ret = vasp.run(mode=config.run_mode)
    if run_mode is None:
        run_mode = config.run_mode
    ret = vasp.run(mode=run_mode)
    ###################
    if not ret:
        logger.error("**Error**: vasp execution failed")
        sys.exit(-1)

    # log_dir にバックアップする
    if postprocess_mode:
        ret = vasp.postprocess(
            log_dir=log_dir_vasp,
        )  # VASP の退避と緩和構造の保存を行う。
        if not ret:
            logger.error("**Error**: vasp postprocess failed")
            sys.exit(-1)
        # vasp.backup(log_dir=log_dir)

    logger.info("END of DFT")
    logger.info("")


if __name__ == "__main__":
    from rmc_vasp_init import run_vasp_init

    """"""
    # RUN-mode (MPI, mpi-command, local などは config.yml で定義)
    config_ = Config("config.yml")

    logger_ = XLogger(log_level="debug", logger_name="rmc_vasp_run")
    vasp_log_ = VaspLog(logger=logger_)
    vasp_incar_ = VaspIncar(config=config_, logger=logger_)
    vasp_dir = config_.dft_log_dir
    msg_ = None

    #
    # POSCAR (構造) は事前に用意しておく
    #

    # VASP のパラメーターを作る
    run_vasp_init(
        config=config_,
        vasp_incar=vasp_incar_,
        logger=logger_,
    )
    # 富岳対応 (cache対策)
    subprocess.run(["sleep", "5"], check=True)
    subprocess.run(["ls", "-la", "./"], check=True)

    # 退避と緩和構造の保存を行う場合は postprocess_mode=True を指定する。
    # 固定の退避先を使う場合は log_dir_vasp=vasp_dir も指定する。
    # 動作モード(mpiなど)各種は config から設定を読み取る
    run_vasp(
        config=config_,
        vasp_log=vasp_log_,
        # log_dir_vasp=vasp_dir,
        # run_mode=None,
        vasp_incar=vasp_incar_,
        msg=None,
        logger=logger_,
    )

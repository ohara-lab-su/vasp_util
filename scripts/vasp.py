#!/usr/bin/env python
# modified by K.NAKADA (kengo.nakada@gmail.com,kengo.nakada@mat.shimane-u.ac.jp)
"""VASP計算の起動スクリプト。計算条件は vasp_init.py で編集する。"""

import subprocess

from x_logger import XLogger
from vasp_util import Config, VaspIncar, VaspLog
from vasp_util.runners.run_vasp import run_vasp
from vasp_init import run_vasp_init


if __name__ == "__main__":
    config = Config("config.yml")
    logger = XLogger(log_level="debug", logger_name="rmc_vasp_run")
    vasp_log = VaspLog(logger=logger)
    vasp_incar = VaspIncar(config=config, logger=logger)
    msg = None

    # POSCARは事前に用意しておく。
    # 作業ディレクトリの編集可能な条件設定を適用する。
    run_vasp_init(
        config=config,
        vasp_incar=vasp_incar,
        vasp_kpoints=None,
        logger=logger,
    )

    # 旧単独実行スクリプトの富岳向けキャッシュ対策を維持する。
    subprocess.run(["sleep", "5"], check=True)
    subprocess.run(["ls", "-la", "./"], check=True)

    # 退避して次回用 POSCAR を作る場合は postprocess_mode=True に切り替える。
    # 固定の退避先を使う場合は log_dir_vasp に未使用の場所を指定する。
    # run_mode が None の場合は config.yml の設定（local、mpi など）を使う。
    run_vasp(
        config=config,
        vasp_log=vasp_log,
        vasp_incar=vasp_incar,
        log_dir_vasp=None,
        # log_dir_vasp=config.dft_log_dir,  # 上の行に代えて未使用の退避先を指定する。
        run_mode=None,
        postprocess_mode=False,
        msg=msg,
        logger=logger,
    )

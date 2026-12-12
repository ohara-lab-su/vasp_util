#!/usr/bin/env python
"""
K.NAKADA, kengo.nakada@gmail.com
K.KOBAYASHI
"""

import os
import sys
from typing import Any, Dict, List, Optional, Union, Tuple, Callable, Sequence
import shutil
import subprocess
import json

from ase.io import read, write

from vasp_util.config import Config
from vasp_util.vasp_incar import VaspIncar
from vasp_util.vasp_kpoints import VaspKpoints
from vasp_util.vasp_log import VaspLog
from vasp_util.util.poscar2cfg import (
    vasp2cfg,
    contcar2cfg,
    poscar2cfg,
)

# util
from vasp_util.util.copy_contcar_to_vasp import copy_contcar_to_vasp
from vasp_util.util.copy_vasp_to_poscar import copy_vasp_to_poscar
from vasp_util.util.xdatcar2poscar import xdatcar2poscar
from vasp_util.util.ensure_vasp5_format import ensure_vasp5_format
from vasp_util.util.make_potcar import VaspPotcarBuilder

from x_logger import XLogger

# vasp.py 冒頭（class 外）


class Vasp:
    """
    RMD-DFT  のため VASP構造作成 / VASPパラメータ入力 / 実行 /解析用のクラス
    """

    def __init__(
        self,
        *,
        incar_name: str = "INCAR",
        kpoints_name: str = "KPOINTS",
        vasp_log: Optional[VaspLog] = None,  # instance (データー解析用)
        vasp_incar: Optional[VaspIncar] = None,
        vasp_kpoints: Optional[VaspKpoints] = None,
        config: Optional[Config] = None,  # Config(),  # instance
        logger: Optional[XLogger] = None,  # XLogger(),  # instance
        auto_write: bool = True,
        vasp_name: Optional[str] = None,
        dft_bin: Optional[str] = None,
        mpi_cmd: Optional[str] = None,
        mpi_flag: Optional[str] = None,
        num_procs: Optional[int] = None,
        job_cmd: Optional[str] = None,
        make_default_input: bool = False,
    ) -> None:
        """VASP の入力管理と実行に使う設定を読み込む。

        Config を渡す場合、個別に指定した実行条件を優先し、残りには Config の値を使う。

        Args:
            incar_name: INCAR のファイル名。
            kpoints_name: KPOINTS のファイル名。
            vasp_log: 結果を扱う VaspLog。省略時は作成する。
            vasp_incar: 使用する VaspIncar。省略時は作成する。
            vasp_kpoints: 使用する VaspKpoints。省略時は作成する。
            config: VASP と入力管理で用いる設定。
            logger: ログの出力先。省略時は XLogger を作成する。
            auto_write: 入力オブジェクトに渡す自動保存の設定。
            vasp_name: 構造の基底名。省略時は Config または POSCAR。
            dft_bin: VASP の実行ファイル。
            mpi_cmd: MPI の起動コマンド。
            mpi_flag: MPI プロセス数を指定するフラグ。
            num_procs: MPI のプロセス数。
            job_cmd: ジョブ実行コマンド。
            make_default_input: 存在しない既定の入力ファイルを作成する場合に True。
        """
        self._logger = logger or XLogger()
        self._config: Config = config or Config()
        self._logger.info("[vasp] == create Vasp()")

        # INCAR/KPOINTS/
        self.incar_name: str = incar_name
        self.kpoints_name: str = kpoints_name

        # write?
        self.auto_write: bool = auto_write

        # aaa.vasp
        if config:
            if vasp_name is None:
                vasp_name: Optional[str] = config.vasp_name

        if vasp_name is None:
            vasp_name: str = "POSCAR"
        self._vasp_name: str = vasp_name

        # VASP 実行系設定
        if config:
            # self.dft_bin: Optional[str] = dft_bin or config.dft_bin
            # self.mpi_cmd: Optional[str] = mpi_cmd or config.mpi_cmd
            # self.mpi_flag: Optional[str] = mpi_flag or config.mpi_flag
            # self.num_procs: Optional[int] = num_procs or config.num_procs
            # self.job_cmd: Optional[str] = job_cmd or config.job_cmd
            if config:
                if dft_bin is not None:
                    self.dft_bin = dft_bin
                else:
                    self.dft_bin = config.dft_bin

                if mpi_cmd is not None:
                    self.mpi_cmd = mpi_cmd
                else:
                    self.mpi_cmd = config.mpi_cmd

                if mpi_flag is not None:
                    self.mpi_flag = mpi_flag
                else:
                    self.mpi_flag = config.mpi_flag

                if num_procs is not None:
                    self.num_procs = num_procs
                else:
                    self.num_procs = config.num_procs

                if job_cmd is not None:
                    self.job_cmd = job_cmd
                else:
                    self.job_cmd = config.job_cmd
        else:
            self.dft_bin: str = dft_bin
            self.mpi_cmd: Optional[str] = mpi_cmd
            self.mpi_flag: Optional[str] = mpi_flag
            self.num_procs: Optional[int] = num_procs
            self.job_cmd: Optional[str] = job_cmd
        # self.job_cmd = job_cmd

        self._logger.info(f"")
        self._logger.info(f"[vasp] dft_bin={self.dft_bin}")
        self._logger.info(f"[vasp] mpi_cmd={self.mpi_cmd}")
        self._logger.info(f"[vasp] mpi_flag={self.mpi_flag}")
        self._logger.info(f"[vasp] num_procs={self.num_procs}")
        self._logger.info(f"[vasp] job_cmd={self.job_cmd}")
        self._logger.info(f"")

        # --- VaspLog() instance ---
        if vasp_log is None:
            vasp_log = VaspLog(logger=self._logger)
        self._vasp_log: VaspLog = vasp_log

        # --- INCAR ---
        self._incar_defaults: Dict[str, object] = {
            # INCAR デフォルト値定義
            "EDIFF": 1e-04,
            "EDIFFG": 1e-05,
            "ISTART": 0,
            "ISMEAR": 0,
            "SIGMA": 0.1,
            "NSW": 2,
            "NELM": 30,
            "IBRION": 2,
            "ISIF": 2,
            "LREAL": "auto",
        }
        if vasp_incar is None:
            vasp_incar = VaspIncar(
                incar_name=self.incar_name,
                logger=self._logger,
                config=self._config,
                auto_write=self.auto_write,
            )
        self._incar: VaspIncar = vasp_incar

        # --- KPOINTS ---
        if vasp_kpoints is None:
            vasp_kpoints = VaspKpoints(
                kpoints_name=self.kpoints_name,
                logger=self._logger,
                config=self._config,
                auto_write=self.auto_write,
            )
        self._kpoints: VaspKpoints = vasp_kpoints

        if make_default_input:
            # INCAR が存在すれば読み込み、なければデフォルトで新規作成
            if not os.path.exists(self.incar_name):
                for key, val in self._incar_defaults.items():
                    self._logger.debug(f"set {key} = {val}")
                    self._incar.set(key, val)

            # KPOINTS: 既存があれば読み取り優先。
            # 無ければデフォルトで生成（Monkhorst-Pack 1 1 1, shift 0 0 0）
            if not os.path.exists(self.kpoints_name):
                self._kpoints.set_mode("Monkhorst-Pack")
                self._kpoints.set_grid(1, 1, 1)
                self._kpoints.set_shift(0, 0, 0)
                self._kpoints.write()

    # --- 委譲メソッド群 (INCAR) ---
    def get_tag(self, key: str):
        """INCAR の値を取得"""
        return self._incar.get(key)

    def set_tag(
        self,
        key: str,
        value: Any,
    ) -> None:
        """INCAR の項目を設定する。たとえば set_tag("NSW", 1)。

        Args:
            key: 設定する INCAR のタグ。
            value: タグの値。数値は文字列に変換する。
        """
        if isinstance(value, int):
            value = str(value)
        if isinstance(value, float):
            value = str(value)

        self._incar.set(key, value)

    def remove_tag(self, key: str):
        """INCAR の項目を削除"""
        self._incar.remove(key)

    def reload_incar(self):
        """INCAR を再読込"""
        self._incar.reload()

    def export_incar_dict(self):
        """INCAR を辞書で取得"""
        return self._incar.export_dict()

    def export_kpoints_dict(self):
        """KPOINTS を辞書で取得"""
        return self._kpoints.export_dict()

    #
    # RMC-DFT の VASP 側の init/preprocess/postprocess
    #

    def init(
        self,
        cfg_name: Optional[str] = None,
    ) -> None:
        """従来の初期化呼び出しを受け付け、初期化の開始をログに記録する。

        POSCAR から CFG を作る処理は、明示的な変換メソッドから呼ぶ。

        Args:
            cfg_name: 従来の出力基底名の引数。現在の処理では使わない。
        """
        self._logger.info(f"[vasp] == init()")

        # if cfg_name is None:
        #     cfg_name = self._vasp_name
        # self._logger.info(f"cfg_name={cfg_name})")

        # # POSCAR から CFG を作成
        # self._logger.info(f"== poscar2cfg(cfg_name={cfg_name})")
        # self.poscar2cfg(cfg_name=cfg_name)

    @staticmethod
    def cat(filename: str) -> None:
        """ファイルの内容を標準出力に表示する。見つからない場合は警告を表示する。

        Args:
            filename: 表示するファイル名。
        """
        if os.path.exists(filename):
            with open(filename) as f:
                print(f.read(), end="")
        else:
            print(f"[Warning] {filename} not found.")

    def preprocess(
        self,
        vasp_name: Optional[str] = None,
        element_info: Optional[Union[str, Sequence[str]]] = None,
    ) -> bool:
        """作業ディレクトリに VASP の入力ファイルがそろっているか確認する。

        検査対象は INCAR、KPOINTS、POTCAR、POSCAR。異なる形式からの構造変換は呼び出し側で先に行う。

        Args:
            vasp_name: 従来の構造の基底名。現在のファイル検査は固定のファイル名を使う。
            element_info: 従来の元素情報の引数。現在のファイル検査では使わない。

        Returns:
            必要な入力がすべて存在すると True。

        Raises:
            SystemExit: 入力が一つでも見つからない場合。終了コードは -1。
        """
        self._logger.info("[vasp] == preprocess()")
        if vasp_name is None:
            vasp_name = self._vasp_name

        # 実行カレントを基準にする
        work_dir = os.getcwd()
        self._logger.info(f"[vasp] work_dir = {work_dir}")

        for filename in ["INCAR", "KPOINTS", "POTCAR", "POSCAR"]:
            target_path = os.path.join(work_dir, filename)
            self._logger.info(f"[vasp] target_path = {target_path}")

            # 入力ファイル存在チェック
            if not os.path.exists(target_path):
                self._logger.error(
                    f"[vasp] **Error**: {target_path} が見つかりません。"
                )
                sys.exit(-1)

        return True

    def postprocess(
        self,
        log_dir: Optional[str] = None,
        cfg_name: Optional[str] = None,
    ) -> bool:
        """VASP の結果を収集・退避したあと、緩和構造を VASP 形式で保存する。

        1) DATA-collect
        2) BACKUP
        3) CONTCAR --> POSCAR、名前付き .vasp

        入力 POSCAR は更新前に退避する。連成時は rmc_dft がこの処理の後に
        CONTCAR から次の RMC 用 CFG を作る。

        Args:
            log_dir: 退避先。省略時は設定の dft_log_dir。
            cfg_name: 緩和構造を保存する .vasp ファイルの基底名。

        Returns:
            bool: CONTCAR から POSCAR と .vasp を作成できた場合は True。
        """
        self._logger.info("[vasp] == postprocess()")

        if log_dir is None:
            log_dir = self._config.dft_log_dir
        self._logger.info(f"[vasp] log_dir(VASP)={log_dir})")

        if cfg_name is None:
            cfg_name = getattr(self._config, "cfg_name", None)
        if cfg_name is None:
            cfg_name = self._config.vasp_name
        self._logger.info(f"[vasp] cfg_name={cfg_name})")

        # DATA-collect
        self._vasp_log.collect_result()

        # BACKUP-DATA
        self.backup(log_dir=log_dir)

        if (not os.path.exists("CONTCAR")) or os.path.getsize("CONTCAR") == 0:
            self._logger.error(
                "[vasp] **Error**: CONTCAR が存在しないか空です。VASP 計算が未完了です。"
            )
            return False

        # CONTCAR -> POSCAR
        shutil.copyfile("CONTCAR", "POSCAR")

        # POSCAR -> cfg_name.vasp
        shutil.copyfile("POSCAR", f"{cfg_name}.vasp")

        return True

    def backup(
        self,
        log_dir: Optional[str] = None,
    ) -> bool:
        """現在の VASP 結果と入力を指定したディレクトリへコピーする。

        退避対象の選択とコピーは VaspLog.backup_result() が担当する。

        Args:
            log_dir: 退避先のディレクトリ。省略すると設定の dft_log_dir。

        Returns:
            コピー処理を終えると True。
        """
        if log_dir is None:
            log_dir = self._config.dft_log_dir

        # BACKUP-DATA
        self._vasp_log.backup_result(log_dir=log_dir)
        return True

    #
    # VASP run
    #

    def run(
        self,
        mode: Optional[str] = None,
        job_cmd: Optional[str] = None,
        blocking: bool = True,
    ) -> bool:
        """
        VASP を実行する

        local 実行
        FI_PROVIDER="TCP"
        I_MPI_FABRICS="shm:tcp"
        I_MPI_DEBUG="5"

        Args:
            mode (str): "local" dft_bin
                        "mpi" mpi_cmd + mpi_flag + num_procs + dft_bin
                        "job" job_cmd + dft_bin
            job_cmd (str): mode が job のときに使うジョブコマンド。
                優先順は、インスタンス作成時の指定、set_job_cmd() での指定、
                run() の引数での指定の順に高くなる。
            blocking (bool):  subprocessをブロッキングで起動(default: True)

        Returns:
            bool: 正しく終わったデー
        """
        self._logger.info(f"[vasp] === run(mode={mode}) ===")

        # すべてのモードで共通の環境変数を定義
        env = os.environ.copy()

        if self._config.dft_omp_num_threads is not None:
            env["OMP_NUM_THREADS"] = str(self._config.dft_omp_num_threads)

        if mode is None:
            mode = self._config.run_mode

        if mode == "local":
            self._logger.info(f"[vasp] == local mpi mode")
            # MPI build された vasp を local で動かすためのもの (infinibandを使わない)
            env["FI_PROVIDER"] = "tcp"
            env["I_MPI_FABRICS"] = "shm:tcp"
            env["I_MPI_DEBUG"] = "5"

            # cmd = [self.dft_bin]
            # cmd = ["mpirun", "-np", "1", f"{self.dft_bin}"]
            if self.dft_bin is None:
                self._logger.error("[vasp] **Error**: dft_bin が未設定です。")
                return False

            dft_bin: str = self.dft_bin
            cmd: List[str] = ["mpirun", "-np", "1", dft_bin]

        elif mode == "mpi":
            self._logger.info(f"[vasp] == mpi mode")
            self._logger.info(f"[vasp] mpi_cmd = {self.mpi_cmd}")
            self._logger.info(f"[vasp] mpi_flag = {self.mpi_flag}")
            self._logger.info(f"[vasp] dft_bin = {self.dft_bin}")
            self._logger.info(f"[vasp] num_procs = {self.num_procs}")

            cmd = [self.mpi_cmd]

            if self.mpi_flag is not None:
                cmd.append(self.mpi_flag)

            if self.num_procs is not None:
                cmd.append(str(self.num_procs))

            cmd.append(f"{self.dft_bin}")

        elif mode == "job":
            self._logger.info(f"[vasp] == job mode")
            if not job_cmd:
                job_cmd = self.job_cmd
            cmd = [job_cmd]

        else:
            # raise ValueError(f"**Error**: 未知の mode: {mode}")
            self._logger.error(f"[vasp] **Error**: 未知の mode: {mode}")
            return False

        # dft_bin がパス上に存在するか確認
        if mode != "job":
            if self.dft_bin is None:
                self._logger.error("[vasp] **Error**: dft_bin が未設定です。")
                sys.exit(1)

            dft_bin: str = self.dft_bin
            dft_bin_found = False

            for path_dir in os.environ.get("PATH", "").split(os.pathsep):
                dft_bin_path = os.path.join(path_dir, dft_bin)

                if os.path.isfile(dft_bin_path):
                    if os.access(dft_bin_path, os.X_OK):
                        dft_bin_found = True
                        break

            if not dft_bin_found:
                self._logger.error(
                    f"[vasp] **Error**: {dft_bin} が見つかりません。PATHを確認してください。"
                )
                sys.exit(1)

        self._logger.info(f"[vasp] move = {mode}")
        # self._logger.info(f"env = {json.dumps(env, indent=2)}")
        self._logger.info(f"[vasp] cmd = {cmd}")

        cmd_args: List[str] = []
        for cmd_item in cmd:
            if cmd_item is None:
                self._logger.error(
                    "[vasp] **Error**: 実行コマンドに None が含まれています。"
                )
                return False

            cmd_args.append(cmd_item)

        try:
            subprocess.run(cmd_args, check=True, env=env)
        except subprocess.CalledProcessError as e:
            self._logger.error(f"[vasp] **Error**: {e}")
            self._logger.error(f"[vasp]   VASP実行中にエラーが発生")
            self._logger.error(f"[vasp]   --> 距離が近すぎることで電子密度がおかい>")
            self._logger.error(f"[vasp]   --> 行列問題の解法で転けたとか")
            self._logger.error(
                f"[vasp] 強制STOP ではなくて、そのままRMC側に戻して、ハンドリングする"
            )
            # sys.exit(1)
            return False

        return True

        self._logger.info("=== run()")
        # subprocess.run(f"{Config.dft_bin}", check=True, shell=True)
        subprocess.run(
            ["mpirun", "-np", f"{Config.num_procs}", f"{Config.dft_bin}"], check=True
        )
        return True

    #
    # VASP 側の設定
    #

    def set_mpi(
        self,
        mpi_cmd: Optional[str] = None,
        mpi_flag: Optional[str] = None,
        num_procs: Optional[int] = None,
    ):
        """MPI設定書き換え"""
        if mpi_cmd is not None:
            self.mpi_cmd = mpi_cmd
            self._config.mpi_cmd = mpi_cmd
        if num_procs is not None:
            self.num_procs = num_procs
            self._config.num_procs = num_procs
        if mpi_flag is not None:
            self.mpi_flag = mpi_flag
            self._config.mpi_flag = mpi_flag

    def set_job_cmd(
        self,
        job_cmd: Optional[str] = None,
    ):
        """VASP のジョブ実行コマンドをインスタンスと設定に反映する。

        Args:
            job_cmd: ジョブ実行コマンド。None の場合は既存値を保つ。
        """
        if job_cmd is not None:
            self.job_cmd = job_cmd
            self._config.job_cmd = job_cmd

    #
    # for VASP
    #

    def ensure_vasp5_format(
        self,
        poscar_name: str,
        element_info: Optional[Union[str, Sequence[str]]] = None,
        logger: Optional[XLogger] = XLogger(),
    ) -> bool:
        """POSCAR に元素記号を付けて VASP5 形式に整える。

        Args:
            poscar_name: 処理する POSCAR のファイル名。
            element_info: 元素ブロック順の記号情報。省略すると設定の element_info。
            logger: 変換ログの出力先。

        Returns:
            変換処理の成否。
        """
        if element_info is None:
            element_info = self._config.element_info
        return ensure_vasp5_format(
            poscar_name,
            element_info,
            logger=logger,
        )

    @staticmethod
    def make_potential(
        elements: List[str],
        output: str = "POTCAR",
    ) -> bool:
        """VaspPotcarBuilder を使って POTCAR を生成する。

        Args:
            elements: POTCAR に含める元素順の記号。
            output: ビルダーに渡すファイル名。ディレクトリを含む指定も渡せる。

        Returns:
            ビルダーの実行が完了すると True。
        """
        # builder = VaspPotcarBuilder("~/potpaw_PBE.64")
        # path = Path(output).expanduser()
        # if path.is_dir():
        #     path = path / "POTCAR"
        builder = VaspPotcarBuilder("~/potpaw_PBE.64")
        builder.build(elements, poscar_name=output)
        # builder.build(elements, output=str(path))
        return True

    #
    # Utilities for vasp
    #

    def contcar2cfg(
        self,
        cfg_name: Optional[str] = None,
    ) -> bool:
        """CONTCAR から RMC_POT の CFG を作る従来のメソッド。

        変換は rmc_dft が担当する。

        Args:
            cfg_name: 出力 CFG の基底名。省略すると設定の cfg_name。

        Returns:
            例外なく変換関数から復帰すると True。このメソッドは変換関数が返す False を伝えない。
        """

        if cfg_name is None:
            cfg_name: str = str(self._config.cfg_name)

        from rmc_dft.util.poscar2cfg import contcar2cfg

        self._logger.info(f"[vasp] == contcar2cfg({cfg_name})")
        contcar2cfg(cfg_name)
        return True

    def poscar2cfg(
        self,
        cfg_name: str = "aaa",
    ) -> bool:
        """作業ディレクトリの POSCAR から RMC_POT の CFG を作る。

        明示的に呼び出すときは rmc_dft が必要。既存の関数 poscar2cfg を使う。

        Args:
            cfg_name: 出力ファイル <cfg_name>.cfg の基底名。

        Returns:
            CFG の書き出しに成功すると True、入力が見つからないか読み込めない場合は False。

        Raises:
            ValueError: 入力の格子、倍率、座標または原子数の記述が不正な場合。
            OSError: 出力 CFG を開くか書くことができない場合。
        """
        from rmc_dft.util.poscar2cfg import poscar2cfg

        self._logger.info(f"[vasp] == poscar2cfg({cfg_name})")
        # xdatcar2poscar(cfg_name)
        return poscar2cfg(cfg_name)

    def xdatcar2poscar(
        self,
        vasp_name: Optional[str] = None,
    ) -> bool:
        """
        Copy XDATCAR to a new file with the specified name (... .vasp).
        最終結果だけならば CONTCAR で十分

        Args:
            vasp_name (str): {vasp_name}.vasp
        Returns:
            bool: 正しく終わったデー
        """
        if vasp_name is None:
            vasp_name = self._config.vasp_name

        self._logger.info(f"[vasp] == xdatcar2poscar(vasp_name={vasp_name})")
        return xdatcar2poscar(str(vasp_name))

    @staticmethod
    def pdb2poscar(
        pdb_name: str = "aaa",
    ):
        atoms = read((str + ".pdb"), format="pdb")
        write((str + ".vasp"), atoms, format="vasp", direct=True)


if __name__ == "__main__":
    _logger = XLogger()
    _vasp_log = VaspLog(logger=_logger)
    vasp = Vasp(
        vasp_log=_vasp_log,
        vasp_name="INCAR",
        mpi_cmd="mpirun",
        mpi_flag="-np",
        num_procs=1,
        dft_bin="vasp_std",
        job_cmd=None,
        logger=_logger,
    )
    print(vasp.NSW)
    print(vasp.EDIFF)
    print(vasp.EDIFFG)
    print(vasp.get_EDIFFG())
    # print(vasp.to_incar())

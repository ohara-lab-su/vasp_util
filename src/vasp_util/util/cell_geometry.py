"""周期結晶セルの汎用幾何操作。格子ベクトルは3x3行列の行に格納する。

既存のモジュール関数は従来と同じ引数で利用できる。座標変換、周期境界処理、
距離の検査の実装は :class:`vasp_util.vasp_poscar.VaspPoscar` と共通。
本モジュールはファイル入出力やRMC/ænet固有の構造生成を行わない。
最短画像は整数格子シフトを列挙して直交座標ノルムで判定する。
"""

from typing import List, Dict, Optional, Tuple
import numpy as np

from vasp_util.vasp_poscar import VaspPoscar


def _lattice(
    cell: np.ndarray,
) -> np.ndarray:
    """格子行列を検査し、float64の3x3行列として返す。"""
    return VaspPoscar.validate_periodic_cell(cell)


def cell_volume(
    cell: np.ndarray,
) -> float:
    """周期セルの体積を返す（格子がÅならÅ³）。"""
    return abs(float(np.linalg.det(_lattice(cell))))


def direct_to_cartesian(
    coords: np.ndarray,
    cell: np.ndarray,
) -> np.ndarray:
    """分率座標 (...,3) を直交座標へ変換する。"""
    return VaspPoscar.direct_to_cartesian(
        np.asarray(coords, dtype=float),
        _lattice(cell),
    )


def cartesian_to_direct(
    coords: np.ndarray,
    cell: np.ndarray,
) -> np.ndarray:
    """直交座標 (...,3) を分率座標へ変換する。"""
    return VaspPoscar.cartesian_to_direct(
        np.asarray(coords, dtype=float),
        _lattice(cell),
    )


def wrap_direct(
    coords: np.ndarray,
) -> np.ndarray:
    """分率座標を [0,1) に折り返す。入力は変更しない。"""
    return VaspPoscar.wrap_direct(coords)


def wrap_cartesian(
    coords: np.ndarray,
    cell: np.ndarray,
) -> np.ndarray:
    """直交座標を周期セル内に折り返す。"""
    return VaspPoscar.wrap_cartesian(coords, cell)


def minimum_image_vector(
    a: np.ndarray,
    b: np.ndarray,
    cell: np.ndarray,
    search_radius: int = 1,
) -> np.ndarray:
    """aからbへの最短周期変位（直交座標、Å）を返す。

    分率差を最近整数で中心化した後、[-search_radius,+search_radius]^3
    の画像を探索する。強く歪んだセルでは探索範囲の拡大が必要。
    """
    return VaspPoscar.minimum_image_vector(a, b, cell, search_radius)


def periodic_distance(
    a: np.ndarray,
    b: np.ndarray,
    cell: np.ndarray,
    search_radius: int = 1,
) -> float:
    """2点の周期最短距離（Å）。"""
    return VaspPoscar.periodic_distance(a, b, cell, search_radius)


def check_pair_distances(
    symbols: List[str],
    positions: np.ndarray,
    cell: np.ndarray,
    minimums: Dict[str, float],
    fallback: Optional[float] = None,
) -> Tuple[bool, float]:
    """周期距離に基づき、全原子対の下限距離を検証する。"""
    return VaspPoscar.check_pair_distances(symbols, positions, cell, minimums, fallback)

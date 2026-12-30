#!/usr/bin/env python
"""
K.NAKADA
kengo.nakada@mat.shimane-u.ac.jp
kengo.nakada@gmail.com
"""

from itertools import product
import os
import numpy as np
from typing import Dict, List, Tuple, Optional, Any


class VaspPoscar:
    """
    POSCAR を読み込み、格子と原子座標を扱う。

    読み込んだ格子での座標変換には ``conv_direct_to_cartesian()`` と
    ``conv_cartesian_to_direct()`` を使う。指定した格子での座標変換、
    周期境界での折り返し、周期画像の探索、原子対の下限距離の検査も行える。

    疑似プライベート化された内部変数値は 0-base
    getter でアクセスさせる外部 I/F は 1-base
    """

    def __init__(
        self,
        poscar_path: str,
        verbose: bool = False,
    ) -> None:
        """POSCAR ファイルを読み、格子と原子座標を設定する。

        Args:
            poscar_path: 読み込む POSCAR 形式のファイルへのパス。
            verbose: 従来の引数。現在の読み込みでは使わない。
        """
        self._filename: str = poscar_path

        # 基本並進ベクトル
        # 内部 array そのまま
        self._lattice: Optional[np.ndarray] = None

        # 各原子の種類のリスト [Li, Li, Li, P, P, S,,,]など
        # Liが3つでPが2つならば、Li,Li,Li,P,P と入る
        self._atom_indices: List[str] = []

        # 内部座標(必ずDirectが入る, 変換していれる)
        self._coords_direct: Optional[np.ndarray] = None

        # 原子種のインデック番号(1から）を返す
        self._element_site_indices: dict = {}

        # poscar 読み込み
        self._read_poscar()

    def _read_poscar(self) -> None:
        """POSCAR を読み、元素ブロック順の原子座標を分率座標で保持する。

        倍率を格子に反映する。Cartesian 入力では座標にも倍率を反映し、拡大済み格子の逆行列を使って
        分率座標に変換する。変換は conv_cartesian_to_direct() を共用し、
        Direct 入力の座標値はそのまま保持する。元素記号行を含む VASP5 形式を読む。
        """
        with open(self._filename, "r") as f:
            lines = f.readlines()

        # label
        self._label: str = lines[0]

        # 【追加・修正】POSCARのスケール指定を1値または3値として解析する。
        # 旧実装のfloat(lines[1])では3成分指定を読めず、負値を
        # そのまま格子に掛けると「目標体積」の意味を取り違えるため。
        # 1値の正数は一様倍率、負数は目標セル体積（Å^3）、
        # 3値はCartesianのx, y, z成分ごとの倍率を意味する。
        scale_values: List[float] = []
        for value in lines[1].split():
            scale_values.append(float(value))
        if len(scale_values) != 1 and len(scale_values) != 3:
            raise ValueError("POSCAR scale line must contain one or three numbers")
        if not np.all(np.isfinite(scale_values)):
            raise ValueError("POSCAR scale factors must be finite")

        # 【追加】スケール適用前の格子を保持し、体積指定の倍率算出と
        # ゼロ体積・特異格子の検出に使用する。
        lattice_rows: List[List[float]] = []
        for row_index in range(2, 5):
            lattice_row: List[float] = []
            for component in lines[row_index].split():
                lattice_row.append(float(component))
            lattice_rows.append(lattice_row)
        lattice_unscaled: np.ndarray = np.array(lattice_rows, dtype=float)
        if lattice_unscaled.shape != (3, 3):
            raise ValueError("POSCAR must contain three lattice vectors")
        determinant: float = float(np.linalg.det(lattice_unscaled))
        if not np.isfinite(determinant) or abs(determinant) < 1.0e-14:
            raise ValueError("POSCAR lattice vectors must be linearly independent")

        # 【追加】実際に適用する3成分の倍率と、POSCARに書かれた
        # 元の指定値を別々に保持する。負の体積指定では両者は異なる。
        self._scale_factors: np.ndarray
        self._scale_specification: List[float] = scale_values.copy()
        if len(scale_values) == 3:
            for value in scale_values:
                if value <= 0.0:
                    raise ValueError("Three POSCAR scale factors must be positive")
            self._scale_factors = np.array(scale_values, dtype=float)
            # 【変更】3成分指定には一意の一様倍率がない。
            # 既存のget_lattice_constant()との互換性のため、
            # _scaleは1.0とし、実倍率は_scale_factorsに保持する。
            self._scale = 1.0
        else:
            scale_value: float = scale_values[0]
            if scale_value == 0.0:
                raise ValueError("POSCAR scale factor must be nonzero")
            if scale_value < 0.0:
                # 【追加】負の指定値は倍率ではなく目標体積である。
                # |det(A0)| * s^3 = 目標体積から正の一様倍率sを求める。
                scale_value = (abs(scale_value) / abs(determinant)) ** (1.0 / 3.0)
            self._scale = scale_value
            self._scale_factors = np.full(3, scale_value, dtype=float)

        # 【修正】格子ベクトルは行、Cartesian成分は列に配置される。
        # 3成分指定は「各格子ベクトルごと」ではなく「各Cartesian成分ごと」
        # に掛ける必要があるため、列方向に_scale_factorsを適用する。
        self._lattice = lattice_unscaled * self._scale_factors

        # element (VASP5以上ならば必ず存在する)
        # 元素記号のリスト
        elements: List[str] = []
        for element in lines[5].split():
            elements.append(element.split("/", 1)[0])
        self._elements: List[str] = elements

        # atomic number
        self._elements_index = list(map(int, lines[6].split()))
        total_atoms = sum(self._elements_index)

        # Cartesian or Direct
        coord_mode_line: str = lines[7].strip().lower()
        if coord_mode_line.startswith("s"):
            coord_mode = lines[8].strip().lower()
            coord_start_line = 9
        else:
            coord_mode = coord_mode_line
            coord_start_line = 8

        coord_lines = lines[coord_start_line : coord_start_line + total_atoms]

        # 内部座標を保持
        coord_rows: List[List[float]] = []
        for line in coord_lines:
            coord_row: List[float] = []
            for component in line.split()[:3]:
                coord_row.append(float(component))
            coord_rows.append(coord_row)
        coords = np.array(coord_rows)

        # 記録されている内部座標がどのモードなのか？ Direct ならば True
        self._is_direct = coord_mode.startswith("d")

        # 【バグ修正】Cartesian指定の入力座標にもPOSCARの倍率を掛ける。
        # 旧実装は格子だけを拡大して未スケールのCartesian座標を
        # Directに変換していたため、s != 1.0では原子位置が誤った。
        # まずCartesian成分をスケールし、次に拡大済み格子の逆行列で
        # Directへ変換する。Direct指定は無次元なので倍率を掛けない。
        # なお単一倍率s = 1.0では旧実装のこのバグは顕在化しない。
        if not self._is_direct:
            coords = self.conv_cartesian_to_direct(coords * self._scale_factors)

        # (注意) 内部座標は Direct で記録される
        self._coords_direct = coords

        self._atom_indices = []
        self._element_site_indices = {}

        idx = 0
        for element, count in zip(self._elements, self._elements_index):
            self._element_site_indices[element] = []
            for i in range(count):
                self._atom_indices.append(element)
                self._element_site_indices[element].append(idx)
                idx += 1

    # @staticmethod
    # def apply_pbc_cartesian(vec, cell):
    #     """
    #     周期境界条件を適用して、格子ベクトル(位置ベクトル差) cartesian に
    #     基づく最近接の変位ベクトルを返す。

    #     vec = A-vector - B-vector (それぞれ周期境界条件を満たす)

    #     Args:
    #         vec (np.ndarray): cartesian 3次元の変位ベクトル
    #                           シミュレーションセル内の2つの原子（または点）の
    #                           位置ベクトルの差(r_j − r_i) を
    #                           デカルト座標（通常のx, y, z座標）で表したもの
    #         cell (np.ndarray): 3x3の格子ベクトル（列が a, b, c）

    #     Returns:
    #         np.ndarray: cartesian 周期境界条件を考慮した変位ベクトル
    #     """
    #     # 線形連立方程式 Ax=b を x について解く
    #     frac = np.linalg.solve(
    #         cell.T, vec
    #     )  # Cartesian 座標系の変位ベクトルを direct 座標系に変換

    #     frac -= np.round(frac)  # 周期境界条件

    #     return cell @ frac  # direct 座標系を cartesian 座標系に変換

    def apply_pbc_cartesian(self, vec):
        """
        cartesian に PBC 適応 --> cartesian With PBC

        周期境界条件を適用して、格子ベクトル(位置ベクトル差) cartesian に
        基づく最近接の変位ベクトルを返す。

        vec = A-vector - B-vector (それぞれ周期境界条件を満たす)

        Args:
            vec (np.ndarray): cartesian 3次元の変位ベクトル
                              シミュレーションセル内の2つの原子（または点）の
                              位置ベクトルの差(r_j − r_i) を
                              デカルト座標（通常のx, y, z座標）で表したもの

        Returns:
            np.ndarray: direct 周期境界条件を考慮した変位ベクトル
        """
        # 線形連立方程式 Ax=b を x について解く
        # Cartesian 座標系の変位ベクトルを direct 座標系に変換
        frac = np.linalg.solve(self._lattice.T, vec)
        frac -= np.round(frac)  # 周期境界条件
        return frac

    def apply_pbc_direct(self, vec):
        """
        direct --> direct with PBC

        direct 座標系(vec) を入力として、周期境界条件を適当
        """
        vec -= np.round(vec)  # 周期境界条件
        return vec  # direct with PBC

    def apply_pbc_shortest_direct_vector(self, vec_direct):
        """
        PBC補正を適用して最短距離ベクトルを取得する。

        Args:
            vec_direct (np.ndarray): フラクショナル座標系の差分ベクトル。

        Returns:
            np.ndarray: PBC適用後の最短距離ベクトル（direct 系）。
        """
        # 差分ベクトルに対してのみ round() を適用
        vec_direct -= np.round(vec_direct)

        min_dist = np.inf
        shortest_vec = vec_direct

        # print("\n=== PBC Vector Candidates ===")
        for i in range(-1, 2):
            for j in range(-1, 2):
                for k in range(-1, 2):
                    shift = np.array([i, j, k])
                    shifted_vec = vec_direct + shift
                    dist = np.linalg.norm(shifted_vec)

                    # print(f"Shift: {shift}, Vec: {shifted_vec}, Norm: {dist:.3f}")
                    # 出力して確認
                    # print(
                    #    f"Shift:"
                    #    f"[{shift[0]:>3}"
                    #    f" {shift[1]:>3}"
                    #    f" {shift[2]:>3}]"
                    #    f", Vec: "
                    #    f"[{shifted_vec[0]:+11.8f},"
                    #    f" {shifted_vec[1]:+11.8f},"
                    #    f" {shifted_vec[2]:+11.8f}]"
                    #    f" Norm: {dist:.3f}"
                    # )

                    if dist < min_dist:
                        min_dist = dist
                        shortest_vec = shifted_vec

        # print(f"Selected Vector: {shortest_vec}, Norm: {min_dist:.3f}")
        return shortest_vec

    def get_shortest_pbc_direct_vector(
        self, A_direct: np.ndarray, B_direct: np.ndarray
    ):
        """
        direct
        PBCを考慮した最短距離ベクトルを計算する。

        Args:
            A_direct (np.ndarray): A点のフラクショナル座標。
            B_direct (np.ndarray): B点のフラクショナル座標。

        Returns:
            np.ndarray: direct系 PBC補正済みの最短距離ベクトル。
        """
        # フラクショナル座標での差分
        delta_direct = A_direct - B_direct

        # PBC補正（最短距離ベクトルを取得）
        delta_direct_pbc = self.apply_pbc_shortest_direct_vector(delta_direct)
        # print(f"PBC補正あり Delta direct = {delta_direct_pbc}")

        # デカルト座標に変換
        # delta_cartesian_pbc = self._lattice @ delta_direct_pbc
        # return delta_cartesian_pbc
        return delta_direct_pbc

    def is_direct(self) -> bool:
        """
        POSCARファイルの座標形式が Direct 形式かどうかを返す。

        Returns:
            bool: Direct形式ならば True、そうでなければ False
        """
        return self._is_direct

    def get_filename(self) -> str:
        """poscar name"""
        return self._filename

    def get_label(self) -> str:
        """コメント"""
        return self._label

    def get_comment(self) -> str:
        """コメント"""
        return self._label

    def get_lattice_constant(self) -> float:
        """有効な一様倍率を返す。3成分指定時は互換値1.0を返す。"""
        # 【変更】負の体積指定では算出した一様倍率を返す。
        # 3成分指定の実倍率は単一値にできないため、この値では表さない。
        return self._scale

    def get_scale(self) -> Any:
        """POSCARの元のスケール指定を返す（単一値または3成分リスト）。"""
        # 【追加・変更】計算に使った有効倍率ではなく入力行の指定を返す。
        # 負の体積指定を元の値のまま取得でき、3成分指定も保持できる。
        if len(self._scale_specification) == 3:
            return self._scale_specification.copy()
        return self._scale_specification[0]

    def get_inv_lattice(self):
        """scale も含めた"""
        return np.linalg.inv(self._lattice)

    def get_inv_lattice_vectors(self):
        """倍率適用済み格子の逆行列を返す。"""
        return self.get_inv_lattice()

    def get_lattice_vectors(self) -> np.ndarray:
        """
        格子ベクトルを返す。
        (scale factor が含んでいる前提)

        Returns:
            np.ndarray: 3×3の格子行列
        """
        return self._lattice

    def conv_direct_to_cartesian(self, direct_vec):
        """読み込んだ POSCAR の格子で分率座標を直交座標に変換する。

        Args:
            direct_vec (np.ndarray): 末尾の次元が3の無次元の分率座標。

        Returns:
            np.ndarray: 直交座標（Å）。入力は変更しない。
        """
        return VaspPoscar.direct_to_cartesian(direct_vec, self._lattice)

    def conv_cartesian_to_direct(self, cartesian_vec):
        """読み込んだ POSCAR の格子で直交座標を分率座標に変換する。

        Args:
            cartesian_vec (np.ndarray): 末尾の次元が3の直交座標（Å）。

        Returns:
            np.ndarray: 無次元の分率座標。入力は変更しない。
        """
        return VaspPoscar.cartesian_to_direct(cartesian_vec, self._lattice)

    @staticmethod
    def direct_to_cartesian(coords: np.ndarray, lattice: np.ndarray) -> np.ndarray:
        """指定された格子で分率座標を直交座標に変換する。

        Args:
            coords (np.ndarray): 末尾の次元が3の無次元の分率座標。
            lattice (np.ndarray): 格子ベクトルを行に並べた3×3行列（Å）。

        Returns:
            np.ndarray: 直交座標（Å）。入力は変更しない。
        """
        return coords @ lattice

    @staticmethod
    def cartesian_to_direct(coords: np.ndarray, lattice: np.ndarray) -> np.ndarray:
        """指定された格子で直交座標を分率座標に変換する。

        Args:
            coords (np.ndarray): 末尾の次元が3の直交座標（Å）。
            lattice (np.ndarray): 格子ベクトルを行に並べた3×3行列（Å）。

        Returns:
            np.ndarray: 無次元の分率座標。入力は変更しない。

        Raises:
            numpy.linalg.LinAlgError: 格子行列が特異な場合。
        """
        return coords @ np.linalg.inv(lattice)

    @staticmethod
    def wrap_direct(
        coords: np.ndarray,
    ) -> np.ndarray:
        """分率座標で表した位置を周期セル内に折り返す。

        Args:
            coords (np.ndarray): 無次元の分率座標。

        Returns:
            np.ndarray: 各成分を [0, 1) に収めた座標。入力は変更しない。
        """
        return np.mod(np.asarray(coords, dtype=float), 1.0)

    @staticmethod
    def wrap_cartesian(
        coords: np.ndarray,
        cell: np.ndarray,
    ) -> np.ndarray:
        """直交座標で表した位置を、指定された周期セル内に折り返す。

        Args:
            coords (np.ndarray): 末尾の次元が3の直交座標（Å）。
            cell (np.ndarray): 格子ベクトルを行に並べた3×3行列（Å）。

        Returns:
            np.ndarray: 対応する分率座標が [0, 1) に収まる直交座標（Å）。
            入力は変更しない。

        Raises:
            ValueError: 格子行列の形状が不正、または格子が特異な場合。
        """
        coords = np.asarray(coords, dtype=float)
        lattice = VaspPoscar.validate_periodic_cell(cell)
        direct = VaspPoscar.cartesian_to_direct(coords, lattice)
        wrapped = VaspPoscar.wrap_direct(direct)
        return VaspPoscar.direct_to_cartesian(wrapped, lattice)

    @staticmethod
    def check_pair_distances(
        symbols: List[str],
        positions: np.ndarray,
        cell: np.ndarray,
        minimums: Dict[str, float],
        fallback: Optional[float] = None,
    ) -> Tuple[bool, float]:
        """全原子対の周期距離を、元素対ごとの下限と照合する。

        Args:
            symbols (List[str]): 座標の並びに対応する元素記号。
            positions (np.ndarray): 原子の直交座標（Å）。
            cell (np.ndarray): 格子ベクトルを行に並べた3×3行列（Å）。
            minimums (Dict[str, float]): 元素名を辞書順につないだ対ごとの下限（Å）。
                例として Si と O の対には `"O-Si"` を指定する。
            fallback (Optional[float]): 個別に下限を指定していない対に使う下限（Å）。

        Returns:
            Tuple[bool, float]: 全対が下限を満たしたかと、検査した対の最短距離（Å）。
                条件を外れた対が見つかるとそこで検査を終了する。
                原子対がなければ距離は正の無限大。入力は変更しない。

        Raises:
            ValueError: 対の下限を決められない場合、または格子が不正な場合。
            RuntimeError: 周期画像の探索で変位を選べなかった場合。
        """
        shortest = float("inf")
        for i in range(len(symbols)):
            for j in range(i + 1, len(symbols)):
                key = "-".join(sorted((symbols[i], symbols[j])))
                if key in minimums:
                    threshold = minimums[key]
                elif fallback is not None:
                    threshold = fallback
                else:
                    raise ValueError(f"距離閾値が未設定です: {key}")
                distance = VaspPoscar.periodic_distance(
                    positions[i],
                    positions[j],
                    cell,
                )
                shortest = min(shortest, distance)
                if not np.isfinite(distance):
                    return False, shortest
                if distance < threshold:
                    return False, shortest
        return True, shortest

    @staticmethod
    def validate_periodic_cell(
        cell: np.ndarray,
    ) -> np.ndarray:
        """周期境界の計算に使う格子行列の形状と行列式を検査する。

        Args:
            cell (np.ndarray): 格子ベクトルを行に並べた3×3行列（Å）。

        Returns:
            np.ndarray: float64 の格子行列。入力は変更しない。

        Raises:
            ValueError: 形状が3×3でない場合、または行列式の絶対値が
                1.0e-12 未満の場合。
        """
        lattice = np.asarray(cell, dtype=float)
        if lattice.shape != (3, 3):
            raise ValueError("cell must be a 3x3 matrix")
        if abs(float(np.linalg.det(lattice))) < 1.0e-12:
            raise ValueError("cell is singular")
        return lattice

    @staticmethod
    def minimum_image_vector(
        a: np.ndarray,
        b: np.ndarray,
        cell: np.ndarray,
        search_radius: int = 1,
    ) -> np.ndarray:
        """直交距離で周期画像を比較し、a から b への変位を返す。

        分率差を最近整数で中心化してから、各軸で指定範囲の格子シフトを調べる。
        強く歪んだセルでは、必要に応じて探索範囲を広げる。

        Args:
            a (np.ndarray): 始点の直交座標（Å）。
            b (np.ndarray): 終点の直交座標（Å）。
            cell (np.ndarray): 格子ベクトルを行に並べた3×3行列（Å）。
            search_radius (int): 各軸で調べる整数シフトの絶対値の上限。

        Returns:
            np.ndarray: 探索した画像のうち直交距離が最短の変位（Å）。
                入力は変更しない。

        Raises:
            ValueError: 探索範囲が負、座標差が3成分でない、または格子が不正な場合。
            RuntimeError: 周期画像の探索で変位を選べなかった場合。
        """
        if search_radius < 0:
            raise ValueError("search_radius must be nonnegative")
        lattice = VaspPoscar.validate_periodic_cell(cell)
        delta = VaspPoscar.cartesian_to_direct(
            np.asarray(b, dtype=float) - np.asarray(a, dtype=float), lattice
        )
        if delta.shape != (3,):
            raise ValueError("a and b must be 3-vectors")
        # 分率差を中心化してから、直交距離の二乗で画像の候補を比較する。
        delta = delta - np.round(delta)
        best = None
        best_squared = float("inf")
        for shift in product(range(-search_radius, search_radius + 1), repeat=3):
            shifted = delta + np.asarray(shift, dtype=float)
            vec = VaspPoscar.direct_to_cartesian(shifted, lattice)
            squared = float(vec @ vec)
            if squared < best_squared:
                best = vec
                best_squared = squared
        if best is None:
            raise RuntimeError("周期画像の探索に失敗しました")
        return best

    @staticmethod
    def periodic_distance(
        a: np.ndarray,
        b: np.ndarray,
        cell: np.ndarray,
        search_radius: int = 1,
    ) -> float:
        """直交距離で選ばれた周期画像までの距離を返す。

        Args:
            a (np.ndarray): 始点の直交座標（Å）。
            b (np.ndarray): 終点の直交座標（Å）。
            cell (np.ndarray): 格子ベクトルを行に並べた3×3行列（Å）。
            search_radius (int): 各軸で調べる整数シフトの絶対値の上限。

        Returns:
            float: minimum_image_vector() が返す変位の長さ（Å）。

        Raises:
            ValueError: 探索範囲、座標差、または格子が不正な場合。
            RuntimeError: 周期画像の探索で変位を選べなかった場合。
        """
        vector = VaspPoscar.minimum_image_vector(a, b, cell, search_radius)
        return float(np.linalg.norm(vector))

    def get_elements(self):
        """POSCAR の元素記号の一行(POSCARの行そのまま)"""
        return self._elements

    def get_elements_index(self):
        """POSCAR の元素記号に対応するサイトない原子数の一覧(POSCARの行そのまま)"""
        return self._elements_index

    def get_atom_indices(self) -> List[str]:
        """原子種(Liが3つでPが2つならば、Li,Li,Li,P,P と入る)"""
        return self._atom_indices

    def get_num_atoms(self) -> int:
        """
        このPOSCAR内の全原子数を返す。

        注意:
            - この関数は原子の「個数（サイズ）」を返すものであり、インデックスではない。
            - Pythonの range() を使ってグローバルインデックスでループ処理を行う場合には、
              `range(1, poscar.get_num_atoms() + 1)` のように書いて末尾を含める必要がある。
            - これは range() の仕様によるものであり、1-based / 0-based の議論とは直接関係しない。

        Returns:
            int: 総原子数
        """
        return len(self._coords_direct)

    #
    # 内部座標系
    #

    def get_coords_direct(
        self, global_index: Optional[int] = None
    ) -> Optional[np.ndarray]:
        """
        内部座標リスト（Direct座標）を返す。

        Args:
            global_index (int, optional): 1始まりのグローバルインデックス。None の場合は全体を返す。

        Returns:
            np.ndarray or Optional[np.ndarray]: 指定された原子の分数座標、または全体の配列
        """
        if global_index is None:
            return self._coords_direct
        else:
            return self._coords_direct[global_index - 1]

    def get_direct_position(self, global_idx) -> np.ndarray:
        """1base で得る"""
        return self.get_fractional_position(global_idx)

    def get_fractional_position(self, global_idx) -> np.ndarray:
        """
        指定したglobal indexに対応する分数座標を返す。

        Args:
            global_idx (int): グローバルインデックス(1から)
        Returns:
            np.ndarray: 分数座標 (3次元ベクトル)
        """
        # _coords_direct にはかならず変換されて direct 座標が入っている
        return self._coords_direct[global_idx - 1]

        # if self.is_direct():
        #     return self.coords_direct[global_idx]
        # else:
        #     # Cartesian座標 -> 分数座標へ変換
        #     inv_lattice = np.linalg.inv(self.lattice)
        #     return self.coords_direct[global_idx] @ inv_lattice

    def get_cartesian_position(self, global_index: int) -> np.ndarray:
        """
        指定したインデックスの原子の直交座標を返す。

        Args:
            global_index (int): 原子のグローバルインデックス（1始まり, 1-based）。

        Returns:
            np.ndarray: 直交座標 (Å)
        """
        # index is 1-based; adjust to 0-based for internal access
        return self.conv_direct_to_cartesian(self.get_direct_position(global_index))

    #
    # 内部座標 (site-index <--> global-index)
    #

    def get_local_index_by_global_index(self, global_idx: int) -> int:
        """
        グローバルインデックスから元素種ごとのローカルサイト番号（1始まり, 1-based）を返す。

        Args:
            global_idx (int): グローバルインデックス（1始まり）

        Returns:
            int: 元素種内のローカルインデックス（1始まり）
        """
        return self.get_element_site_indices_by_global_index(global_idx)

    def get_global_index(self, element: str, site_index: int) -> int:
        """
        指定した原子種とそのサイト番号から、グローバルインデックス（1始まり）を返す。

        Args:
            element (str): 原子種（例: "Li"）。
            site_index (int): 原子種内のサイト番号（1始まり, 1-based）。

        Returns:
            int: 全体の原子リストにおけるグローバルインデックス（1始まり, 1-based）。
        """
        # site_index is 1-based; adjust to 0-based for internal access
        return self._element_site_indices[element][site_index - 1] + 1

    #
    # element 情報(Li,P などの記号)
    #

    def get_element_by_global_index(self, global_idx: int) -> str:
        """
        グローバルインデックス（1始まり）から元素を返す。

        Args:
            global_idx (int): グローバルインデックス（1始まり）

        Returns:
            str: 元素記号（例: "Li", "P", "S"）
        """
        if global_idx < 1 or global_idx > len(self._atom_indices):
            raise IndexError(f"global_idx {global_idx} is out of bounds (1-based)")
        return self._atom_indices[global_idx - 1]

    def get_element_site_indices(self, element: str) -> List[int]:
        """
        指定された元素に対応するサイトインデックス（1始まり, 1-based）を返す。

        Args:
            element (str): 原子種（例: "Li"）

        Returns:
            list[int]: 指定原子種に対応する原子サイトのインデックス（1始まり, 1-based）
        """
        # print(
        #     f"[DEBUG] _elements[:20] = {self._elements[:20]} ... total = {len(self._elements)}"
        # )
        site_indices: List[int] = []
        for i, atom_element in enumerate(self._atom_indices):
            if atom_element.strip().capitalize() == element.strip().capitalize():
                site_indices.append(i + 1)
        return site_indices

    def get_element_site_indices_by_global_index(self, global_idx: int) -> int:
        """
        グローバルインデックスから元素種ごとのサイト番号（1始まり, 1-based）を返す。

        Args:
            global_idx (int): グローバルインデックス（1始まり）

        Returns:
            int: 元素種内でのサイト番号（1始まり）
        """
        symbol = self.get_element_by_global_index(global_idx)
        local_list = self._element_site_indices[symbol]
        target = global_idx - 1  # convert to 0-based
        return local_list.index(target) + 1


if __name__ == "__main__":
    #
    cal_folder = "work_100Li3PS4_eq.lammpstrj"
    # step = 100000
    step = 0
    path = f"{cal_folder}/step_{step}"

    poscar = VaspPoscar(f"{path}/POSCAR")
    print(poscar.get_cartesian_position(119))
    print(poscar.get_num_atoms())

    print("get_lattice_constant()", poscar.get_lattice_constant())
    print("get_lattice_vectors()", poscar.get_lattice_vectors())
    print("get_elements()", poscar.get_elements())
    print("get_elements_index()", poscar.get_elements_index())
    print("get_atom_indices()", poscar.get_atom_indices())
    print("is_direct", poscar.is_direct())
    print("get_num_atoms()", poscar.get_num_atoms())

    # 内部座標
    print("get_coords_direct()", poscar.get_coords_direct())
    print("get_fractional_position(1)", poscar.get_fractional_position(1))
    print("get_cartesian_position(1)", poscar.get_cartesian_position(1))
    print("")
    #
    # 元素記号・種類取り出しに関しての method
    print("get_global_index(Li,1)", poscar.get_global_index("Li", 1))
    print("get_global_index(P,1)", poscar.get_global_index("P", 1))
    print("get_element_by_global_index(1)", poscar.get_element_by_global_index(1))
    print("get_element_by_global_index(227)", poscar.get_element_by_global_index(227))
    print("get_element_site_indices(P)", poscar.get_element_site_indices("P"))
    print(
        "get_element_site_indices_by_global_index(1)",
        poscar.get_element_site_indices_by_global_index(1),
    )
    print(
        "get_element_site_indices_by_global_index(2)",
        poscar.get_element_site_indices_by_global_index(2),
    )
    print(
        "get_element_site_indices_by_global_index(226)",
        poscar.get_element_site_indices_by_global_index(226),
    )

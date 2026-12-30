#!/usr/bin/env python
"""
K.NAKADA, kengo.nakada@gmail.com
"""

from typing import Any, Dict, List, Optional, Union, Tuple, Callable, Sequence
import os
import re


def next_log_dir_name(
    stage: str,
    log_index_width: Optional[int] = None,
) -> str:
    """
    指定した種別のログディレクトリから「次に使う」ログ名を決める。

    単独 VASP の runner は stage="dft" を指定する。
    RMC と VASP 共通の通し番号は rmc_dft 側で決める。

    目的：
      - 既存の "log<整数>_<stage>" を走査し、最大の <整数> を見つける
      - 次番号として (最大値 + 1) を採用する
      - suffix として stage（"rmc" または "dft"）を付与する

    番号の扱い：
      - "log003_rmc" と "log3_rmc" は同じ整数 3 として扱う（ゼロ埋めは表示上の問題）
      - 最大が 999 の場合、次は 1000 とする（桁あふれは自然に桁拡張）

    ゼロ埋め幅（表示形式）の規則：
      - log_index_width が None の場合：
          既存ログに現れる数字部の最大桁数に追従する。
          ただし次番号がそれを超える場合（例：999→1000）は自然に桁拡張する。
      - log_index_width が int の場合：
          その値を「基本幅」としてゼロ埋めする。
          ただし次番号がその幅を超える場合は自然に桁拡張する。

    Args:
        stage (str):
            走査対象と出力の両方で使用する種別の接尾辞。
        log_index_width (Optional[int]):
            ゼロ埋め幅の基本値。
            None の場合は既存ログ幅に追従する。

    Returns:
        str:
            次に作成するログディレクトリ名。
            例： "log004_dft"

    Notes:
        - 走査対象はカレントディレクトリ直下のディレクトリ名のみ。
        - 既存ログが存在しない場合、次番号は 0 とする。
        - stage 自体の妥当性チェック（"rmc"/"dft" 以外の拒否）はここでは行わない。
    """
    pattern = re.compile(rf"log(\d+)_{re.escape(stage)}")

    max_index = -1
    max_width = 0

    for name in os.listdir("."):
        if not os.path.isdir(name):
            continue

        m = pattern.fullmatch(name)
        if m is None:
            continue

        index_str = m.group(1)
        index_val = int(index_str)

        if index_val > max_index:
            max_index = index_val

        if len(index_str) > max_width:
            max_width = len(index_str)

    next_index = max_index + 1
    next_index_str = str(next_index)

    if log_index_width is None:
        width = max_width
        if len(next_index_str) > width:
            width = len(next_index_str)
    else:
        width = log_index_width
        if len(next_index_str) > width:
            width = len(next_index_str)

    index_formatted = next_index_str.zfill(width)

    return f"log{index_formatted}_{stage}"


def find_next_log_index(
    prefix: str,
    max_loop: int,
) -> Tuple[int, int]:
    """既存の名前 prefixNN から次のログ番号と表示桁数を求める。

    たとえば log0 から log9 があれば次は log10、log00 と log01 があれば次は log02。

    Args:
        prefix: 数値部分の前にある共通の文字列。
        max_loop: 予定の最大ループ回数。表示に必要な最小桁数の計算に使う。

    Returns:
        次の整数番号と、既存ログおよび予定回数から決まる桁数の組。
    """
    max_idx = -1
    max_existing_digits = 1

    try:
        entries = os.listdir(".")
    except FileNotFoundError:
        entries = []

    for name in entries:
        if not name.startswith(prefix):
            continue
        suf = name[len(prefix) :]
        if not suf.isdigit():
            continue
        idx = int(suf)
        digits = len(suf)
        if idx > max_idx:
            max_idx = idx
        if digits > max_existing_digits:
            max_existing_digits = digits

    # 次に使う index
    if max_idx >= 0:
        next_index = max_idx + 1
    else:
        next_index = 0

    # max_loop から必要桁数
    need_digits = len(str(max_loop - 1))
    digits = max(max_existing_digits, need_digits)

    return next_index, digits

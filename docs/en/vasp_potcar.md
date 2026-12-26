# Selecting and concatenating POTCAR files

`VaspPotcarBuilder` in `src/vasp_util/vasp_potcar.py` provides separate
methods for looking up a potential and assembling a POTCAR file.

## class `VaspPotcarBuilder`

`choose_potential(element)` returns the first file found in priority order.
`build()` performs no such lookup. Pass the directory names under `base_dir`
as `elements` in the order of the species in POSCAR.

**Include the output filename in the path.** The argument `poscar_name`
names the output POTCAR. `build()` opens it before reading the inputs,
truncating an existing file. If an input is missing and the method returns
`False`, the output may be empty or incomplete.

### `__init__`

```python
def __init__(self, base_dir: str='~/potpaw_PBE.64', logger: Optional[XLogger]=None)
```

**Original docstring (source language)**

```text
Args:
    base_dir (str):
    logger (XLogger): 全てのインスタンスが同じ XLogger()
```

**Calls (static AST extraction):** `XLogger`, `os.path.expanduser`

**Instance attributes assigned directly:** `self._logger`, `self.base_dir`, `self.priority`

**Source location:** L24–L144（添付版）。

### `choose_potential`

```python
def choose_potential(self, element: str) -> str
```

**Original docstring (source language)**

```text
最適な POTCAR のファイルパスを返す
```

**Calls (static AST extraction):** `FileNotFoundError`, `KeyError`, `os.path.exists`, `os.path.join`

**Explicitly raised exceptions:** `FileNotFoundError(f'{element} に対応する POTCAR が見つかりません。')`; `KeyError(f'{element} は未登録の元素')`

**Return expressions (static extraction):** `path`

**Principal conditions (static extraction):** `element not in self.priority`; `os.path.exists(path)`

**Source location:** L146–L158（添付版）。

### `build`

```python
def build(self, elements: Sequence[str], poscar_name: str='POTCAR') -> bool
```

**Original docstring (source language)**

```text
指定元素リストから POTCAR を構築して出力する。

判定規則:
  - poscar_name が区切り記号で終わる、または実在するディレクトリ -> ディレクトリ扱い（中に POTCAR）
  - 上記以外 -> ファイル扱い（親ディレクトリを作成）

Args:
    elements (list[str])::
    poscar_name (str):

Returns:
    bool:
```

**Calls (static AST extraction):** `FileNotFoundError`, `fin.read`, `fout.write`, `open`, `os.makedirs`, `os.path.dirname`, `os.path.exists`, `os.path.isfile`, `os.path.join`, `self._logger.error`, `self._logger.info`

**Explicitly raised exceptions:** `FileNotFoundError(f'ポテンシャルが見つかりません: {pot_src_path}')`

**Return expressions (static extraction):** `True`; `False`

**Principal conditions (static extraction):** `output_dir and (not os.path.exists(output_dir))`; `not os.path.isfile(pot_src_path)`

**Source location:** L160–L203（添付版）。


## API reference

```{eval-rst}
.. automodule:: vasp_util.vasp_potcar
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:
```

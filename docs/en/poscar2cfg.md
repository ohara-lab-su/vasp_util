# Convert POSCAR-format structures to RMC_POT CFG

`vasp_util.util.poscar2cfg` preserves the older VASP import paths. Conversion requires `rmc_dft`. New callers can import the entry points directly from `rmc_dft.util.poscar2cfg`.

`VaspPoscar` reads POSCAR and CONTCAR. For Cartesian input, it applies the scale to the lattice and positions and calls the existing `conv_cartesian_to_direct()` method. RMC-DFT uses the resulting fractional coordinates with the established CFG equations and format in `rmc_dft.util.poscar2cfg`. In standalone VASP use, `Vasp.run()` executes the calculation. Call `Vasp.postprocess()` explicitly to archive the results and save the structure for the next run.

| Function | Input | Output |
| --- | --- | --- |
| `poscar2cfg(cfg_name, poscar_name=None, logger=None)` | Specified file, defaulting to `POSCAR` | `<cfg_name>.cfg` |
| `contcar2cfg(cfg_name, logger=None)` | `CONTCAR` in the working directory | `<cfg_name>.cfg` |
| `vasp2cfg(vasp_name, cfg_name=None, logger=None)` | `<vasp_name>.vasp` | `<cfg_name>.cfg`, defaulting to `<vasp_name>.cfg` |

Use VASP5-format input with an element-symbol line. The input can use Direct or Cartesian coordinates. The CFG type numbering and atom order follow the POSCAR element blocks. These functions return `True` on success or `False` when the input cannot be opened. Invalid input and output errors raise exceptions.

```{eval-rst}
.. automodule:: vasp_util.util.poscar2cfg
   :members:
   :undoc-members:
   :show-inheritance:
   :no-index:
```

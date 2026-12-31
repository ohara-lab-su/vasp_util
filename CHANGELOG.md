# Changelog

[![en](https://img.shields.io/badge/lang-en-red.svg)](CHANGELOG.md)
[![ja](https://img.shields.io/badge/lang-ja-yellow.svg)](CHANGELOG.ja.md)

[![GitHub](https://img.shields.io/badge/GitHub-ohara--lab--su%2Fvasp_util-181717?logo=github)](https://github.com/ohara-lab-su/vasp_util/)
[![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-Documentation-222222?logo=githubpages&logoColor=white)](https://ohara-lab-su.github.io/vasp_util/en/)
[![Ohara Lab](https://img.shields.io/badge/Ohara%20Lab-Home-4B5563?logo=homeassistant&logoColor=white)](https://ohara-lab-su.github.io/index.en.html)

## v0.1.7 (2026-12-31)

- Because numerous critical bugs were found in the changes made over the preceding
  24 hours, this release reverts
  the v0.1.5 change to POSCAR coordinate checks. Read
  `poscar.is_direct` as a property, as in v0.1.4. This release omits the
  unreleased v0.1.6 changes and uses the v0.1.4 implementations for POSCAR
  and OUTCAR parsing, analysis, log numbering and script installation.
  The only differences between `main` just before the [v0.1.5](https://github.com/ohara-lab-su/vasp_util/pull/42)
  update and the [v0.1.7 rollback](https://github.com/ohara-lab-su/vasp_util/pull/43) are the version
  in `pyproject.toml` and the changelogs. The v0.1.5 tag remains in place.
  <!-- modified by K.NAKADA (kengo.nakada@gmail.com,kengo.nakada@mat.shimane-u.ac.jp) -->

## v0.1.6 (2026-12-30) — unreleased

We withdrew the changes below before release.
[v0.1.7](https://github.com/ohara-lab-su/vasp_util/pull/43) restored the corresponding
implementations from v0.1.4.

- Use explicit branches and loops in POSCAR reading and neighbor analysis,
  OUTCAR energy access, log processing, and script discovery. The input and
  output formats are unchanged.
  <!-- modified by K.NAKADA (kengo.nakada@gmail.com,kengo.nakada@mat.shimane-u.ac.jp) -->

## v0.1.5 (2026-12-30)

- Call `poscar.is_direct()` to check the coordinate mode in the input POSCAR.
  Cartesian input is still converted to fractional coordinates internally.
  <!-- modified by K.NAKADA (kengo.nakada@gmail.com,kengo.nakada@mat.shimane-u.ac.jp) -->

## v0.1.4 (2026-12-24)

- bugfix
  <!-- modified by K.NAKADA (kengo.nakada@gmail.com,kengo.nakada@mat.shimane-u.ac.jp) -->

## v0.1.3 (2026-12-22)

- Use the Python selected by python when launching Python files directly.
  <!-- modified by Kengo NAKADA (kengo.nakada@gmail.com) -->

## v0.1.2 (2026-12-22)

- Exposed the installed distribution version through the package
  `__version__` and `version.py`'s `version()`. Manage the version in
  pyproject.toml.
  <!-- modified by Kengo NAKADA (kengo.nakada@gmail.com) -->

## v0.1.1 - 2026-12-18

- Standardized type annotations on `typing` types for template installation,
  input lines in `VaspIncar`, and the return value of
  `VaspPoscarAnalyzer.scan_md_series_for_jumps()`. The installer also dropped
  the future import for postponed annotations.
- Commands, calculation results, return values, the Python 3.10 minimum, and
  dependencies are unchanged. Existing scripts need no changes.

## v0.1.0

### Why this release

After VASP was split out of `rmc_dft`, standalone postprocessing still converted the relaxed structure to RMC CFG, and the package depended on `rmc_util`. The runner also accessed `cfg_name`, which the standalone `Config` does not define, so a successful VASP calculation could fail before postprocessing. The legacy coupled converter did not use `VaspPoscar` to distinguish Direct and Cartesian coordinates when generating CFG files.

**Version 0.1.0 is the VASP-side minor release in a large three-package rework covering standalone execution, archiving, and structure transfer.** `vasp_util` owns VASP processing and POSCAR I/O. `rmc_dft` coordinates conversion between POSCAR and CFG.

### Structure conversion carried forward

`VaspPoscar` reads POSCAR and CONTCAR. For Cartesian input, it applies the scale to the lattice and positions and calls the existing `conv_cartesian_to_direct()` method. RMC-DFT uses the resulting fractional coordinates with the established CFG equations and format in `rmc_dft.util.poscar2cfg`. In standalone VASP use, `Vasp.run()` executes the calculation. Call `Vasp.postprocess()` explicitly to archive the results and save the structure for the next run.

### Changes and compatibility

- Automatic standalone VASP archiving uses the `logN_dft` history. The shared RMC and DFT sequence is managed by `rmc_dft`.
- POSCAR-to-CFG conversion uses `poscar2cfg(cfg_name=..., poscar_name=...)`. The old public name `convert_to_cfg` was removed. The existing `contcar2cfg()` and `vasp2cfg()` entry points select the input file and use the same converter.
- Standalone execution no longer depends on `rmc_util`. ASE is declared as a direct dependency. `Vasp.postprocess()` works with the standalone configuration and uses `config.vasp_name` as the output basename.
- `Vasp.postprocess()` archives VASP logs before updating POSCAR and saves the relaxed structure as `POSCAR` and a named `.vasp` file. Standalone runs no longer generate `.cfg` automatically. Coupled CONTCAR-to-CFG transfer and the legacy explicit CFG conversion entry points require `rmc_dft`.
- The coupled converter reads Direct and Cartesian input through `VaspPoscar` and passes equivalent structures as the same fractional coordinates. Conversion in the reverse direction uses the original `cfg2poscar()` routine in `rmc_util.util`.
- The standalone runner archives the run and updates POSCAR together when `postprocess_mode=True`. If no archive destination is supplied, it selects the next log number. For coupled runs, `rmc_dft` assigns the archive number and destination. [Usage guide](docs/en/usage.md)

### Migrating from v0.0.10

- The standalone launcher leaves archived output and next-run POSCAR generation disabled by default. With `postprocess_mode=True`, it archives the input POSCAR first, then saves CONTCAR to the next POSCAR and a named .vasp file. Use `Vasp.backup()` for archiving alone and the `rmc_dft` converter when a CFG is needed for RMC.
- Standalone VASP numbering uses the `logN_dft` history. The sequence shared by RMC and DFT belongs to `rmc_dft`. Keep a separate copy of `vasp_init.py` if needed, since the inherited backup list does not include that standalone init file.
- Local checks confirmed that equivalent Direct and Cartesian inputs produce the same CFG in the coupled workflow and that VASP receives the updated POSCAR after RMC is interrupted. The interruption and restart checks used mock engines.

## v0.0.10 - 2026-12-11

- Exposed coordinate conversion for a supplied lattice, lattice validation, periodic wrapping, minimum-image searches, and element-pair distance checks directly on `VaspPoscar`.
- Kept the import paths and arguments of existing `vasp_util.util.cell_geometry` functions. Coordinate conversion and periodic geometry share the `VaspPoscar` implementation.
- Updated the Japanese and English READMEs, usage guides, and API references to explain conversion with a loaded POSCAR lattice or a supplied lattice.

## v0.0.9 - 2026-10-28

- Exported `run_vasp` from the package root.

## v0.0.8 - 2026-10-28

- Added `scripts/vasp.py`, an editable launcher that explicitly initializes `Config`, logging, and VASP inputs, and passes all arguments to `run_vasp(...)`.
- Moved execution into `src/vasp_util/runners/run_vasp.py` and preserved its original standalone `__main__` block for development and testing.
- Added `scripts/vasp_init.py` from the supplied `rmc_vasp_init.py`, retaining calculation settings and preserving its standalone entry point.
- Preserved the former standalone launcher’s Fugaku cache-workaround commands in the editable launcher.
- Updated the English/Japanese documentation and kept `vasp_util install` and `--force` behavior. The package version is 0.0.8.

## v0.0.7 - 2026-10-28

### Execution architecture (major change)

- Documented the separation of **user-editable calculation parameters (`*_init.py`) from normally unchanged execution logic**, replacing the former practice of copying complete scripts from `examples/`.
- Established `src/vasp_util/runners/` as the intended namespace for execution logic, distinct from the existing library module `vasp.py`.
- Reserved repository-root `scripts/` for editable templates distributed through `install.py`. The same separation is intended for `rmc_util`, allowing `rmc_dft` to remain a simpler integration layer.
- Migration of runners and inclusion of specific templates have not been verified from the supplied files and are not claimed as complete.

### Installation of editable scripts

- Added `src/vasp_util/install.py` to copy editable calculation scripts into the current working directory.
- Registered `vasp_util = "vasp_util.install:main"` under `[project.scripts]` in `pyproject.toml`.
- Packaged `.py` and `.sh` files from the repository-root `scripts/` directory under `share/vasp_util/scripts`.
- Added `vasp_util install` to copy scripts without overwriting existing files and `vasp_util install --force` for explicit overwriting.
- Documented this workflow in the English and Japanese READMEs. Copied scripts are not automatically updated when the package is upgraded.

Earlier release history was not provided with the source files for this update.

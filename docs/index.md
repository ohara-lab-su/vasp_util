# VASP files and structure analysis

[![en](https://img.shields.io/badge/lang-en-red.svg)](index.md)
[![ja](https://img.shields.io/badge/lang-ja-yellow.svg)](jp/index.md)

[![GitHub](https://img.shields.io/badge/GitHub-ohara--lab--su%2Fvasp_util-181717?logo=github)](https://github.com/ohara-lab-su/vasp_util/)
[![GitHub Pages](https://img.shields.io/badge/GitHub%20Pages-Documentation-222222?logo=githubpages&logoColor=white)](https://ohara-lab-su.github.io/vasp_util/en/)
[![Ohara Lab](https://img.shields.io/badge/Ohara%20Lab-Home-4B5563?logo=homeassistant&logoColor=white)](https://ohara-lab-su.github.io/index.en.html)
`vasp_util` prepares VASP inputs and reads calculation results for
structural and trajectory analysis in Python.

Read POSCAR to inspect the lattice and atomic coordinates. Use INCAR and
KPOINTS to set calculation conditions. In an RMC workflow, structures
obtained from RMC can serve as VASP inputs for comparison.

The usage guide and implementation notes complement the API reference
generated from the Python source.

```{toctree}
:maxdepth: 2

en/usage
en/manual_reference
en/api/index
```

```{toctree}
:hidden:

en/index
jp/index
```

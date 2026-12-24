---
title: "Environment Modules and ALCF Spack Stacks"
category: software
systems: [aurora, polaris, crux]
tags: [software, modules, lmod, spack, environment]
description: >
  Use Environment Modules/LMOD to probe and select ALCF software environments,
  including Spack PE metamodules, hidden dependencies, hierarchical reloads,
  /soft conflicts, and RPATH behavior.
last_verified: "2026-12"
alcf_docs_url: "https://docs.alcf.anl.gov/aurora/aurora-pe/"
---

## Purpose

Use this skill to inspect and select software environments on Aurora, Polaris,
and Crux with Environment Modules/LMOD. It explains the ALCF-specific Spack PE
behavior that makes modules look different from a generic package manager:
metamodules that extend `MODULEPATH`, hidden dependencies, hierarchical reloads,
`/soft` conflicts, `PACKAGE_ROOT`, and RPATH-based runtime linking.[1][2][3]

## Prerequisites

- Access to the target system's login node or an interactive PBS session.
- A concrete package or toolchain goal. Module names, versions, and available
  stacks are live site state; probe before pinning or documenting them.
- For batch work, load modules inside the PBS submit script. ALCF job
  documentation uses a login shell (`#!/bin/bash -l`): Aurora's recommended PBS
  options and Polaris example job scripts both use it.[7][8]

## Key Facts

- `module avail` lists modules visible in the current `MODULEPATH`;
  `module list` shows what is loaded. Use `module whatis`, `module show`, and
  `module is-avail` to inspect candidates without loading them.[6]
- `module unload <package>` removes a loaded module; `module help <package>`
  displays module-specific help.[6]
- `module --show-hidden avail` includes hidden modules. ALCF uses this to expose
  dependencies installed for unhidden Spack PE packages.[2][3][4]
- `module spider` searches the full module hierarchy, not only what the current
  `MODULEPATH` can load; use it when `module avail` is unexpectedly empty.[6]
- On Polaris and Crux, `/soft/modulefiles` is not in the default `MODULEPATH`.
  Run `module use /soft/modulefiles`, then load `spack-pe-base` before packages
  such as `cmake`.[3][4][5]
- `spack-pe-base` is a metamodule.[4] Loading it adds further package directories
  to `MODULEPATH` rather than installing one package into the environment.[3]
- Aurora loads the Spack PE as part of the Aurora PE by default. Its modules live
  under `/opt/aurora/<version>/spack`; `/soft` is additional and must be added
  explicitly with `module use /soft/modulefiles`.[1][2]
- On Aurora, `/soft` is not in the default environment partly because loading
  libraries from shared filesystems like `/soft` can cause performance issues at
  scale. Prefer the default Aurora PE when the needed package is available there.[1]
- On Aurora, do not submit jobs from `/soft/modulefiles`; ALCF warns that an
  interactive job started there can end abruptly.[8]
- Aurora uses Lmod's hierarchical module system. Loading a different `oneapi`
  version reloads dependent Aurora PE modules, including MPICH and Spack PE
  packages, to guarantee compatibility.[1]
- Modules in `/soft` may conflict with the Aurora PE. Lmod cannot automatically
  resolve every conflict, so users may need to manually resolve them and
  sanitize module paths added from non-standard locations such as `/home`.[1]
- Loading a Spack PE package updates environment variables and sets
  `PACKAGE_ROOT`, for example `CMAKE_ROOT`; the package prefix also contains a
  `.spack` directory with build information.[2][3]
- Aurora Spack PE binaries use RPATH linking, so `LD_LIBRARY_PATH` is ignored for
  them. Software outside that tree, including `/soft`, commonly uses RUNPATH or
  no runtime search path and respects `LD_LIBRARY_PATH`; Aurora Spack PE preview
  deployments in `/soft` use RUNPATH.[2]
- Polaris recommends Spack PE libraries over system libraries when possible
  because system libraries can differ between login and compute nodes.[3]

## Examples

### Read-only module discovery

```bash
module list
module avail cmake
module --show-hidden avail
module whatis cmake
module show cmake
module is-avail cmake
module spider cmake
```

These commands inspect the current environment and module hierarchy without
changing it.[6] Use targeted names or filters; broad `module avail` output can be
large on shared systems.

### Polaris or Crux Spack package

```bash
module use /soft/modulefiles
module load spack-pe-base
module load cmake
module list
echo "$CMAKE_ROOT"
ls -a "$CMAKE_ROOT"
```

`spack-pe-base` extends `MODULEPATH`; the package is then loaded from the newly
available modules.[3][4][5] Inspect `$CMAKE_ROOT` and `.spack` before assuming
headers, libraries, or build options.[2][3]

### Aurora Spack PE package

```bash
module avail
module --show-hidden avail
module load cmake
module list
echo "$CMAKE_ROOT"
```

The Spack PE is already part of the default Aurora PE environment, so this
example does not require `/soft`.[1][2] After changing a PE or SDK component,
re-run `module list` and a small build or runtime smoke test because dependent
modules may have been reloaded.[1]

### PBS submit script (Polaris/Crux)

```bash
#!/bin/bash -l
set -eo pipefail

module use /soft/modulefiles
module load spack-pe-base
module load cmake
module list
cmake --version
```

Aurora's recommended PBS options also use `#!/bin/bash -l`.[8] On Aurora, prefer
packages in the default Aurora PE; `/soft` is additional and can cause
performance issues at scale, and jobs should not be submitted from
`/soft/modulefiles`.[1][2][8]

## Common Pitfalls

- If a job reports `module: command not found`, it commonly indicates the shell
  has not initialized the module commands. Aurora's recommended PBS options and
  Polaris example scripts use `#!/bin/bash -l`; Lmod commands are normally added
  through shell startup files.[6][7][8]
- If a package is missing, check `MODULEPATH`, `module use /soft/modulefiles`,
  the `spack-pe-base` prerequisite, and hidden dependencies before concluding it
  is unavailable.[3][4]
- If an Aurora PE or oneAPI switch changes available packages, remember that
  dependent modules were reloaded for compatibility. Re-record `module list`
  instead of assuming the previous stack remains active.[1]
- If `/soft` and Aurora PE modules conflict, manually resolve the environment or
  sanitize non-standard module paths; do not expect Lmod to fix every conflict.[1]
- If `LD_LIBRARY_PATH` appears ignored on Aurora, check whether the binary is a
  Spack PE RPATH build. Rebuild or select a coherent stack rather than fighting
  the hardcoded runtime path.[2]
- Use `module purge` only when intentionally resetting the environment; it
  removes all modules and may reload sticky modules.[6]
- Do not edit system module files or shared installations. For user builds, use
  a project-owned Spack environment and the configuration guidance for the
  target system.[2][3]

## See Also

- `../systems/aurora/overview.md` — Aurora PE and `/soft` context.
- `../systems/polaris/overview.md` — Polaris software context.
- `../systems/crux/overview.md` — Crux software context.
- `frameworks/pytorch-ddp-polaris.md` — a concrete Polaris module-load sequence.
- `../containers/polaris-container-build.md` — Apptainer prerequisite chain.
- `../jobs/qsub.md` — minimal PBS submission pattern.

## Sources

[1] https://docs.alcf.anl.gov/aurora/aurora-pe — Aurora Programming Environment
[2] https://docs.alcf.anl.gov/aurora/applications-and-libraries/libraries/spack-pe — Aurora Spack PE
[3] https://docs.alcf.anl.gov/polaris/applications-and-libraries/libraries/spack-pe — Polaris Spack PE
[4] https://docs.alcf.anl.gov/polaris/system-updates — Polaris System Updates
[5] https://docs.alcf.anl.gov/crux/getting-started — Crux Getting Started
[6] https://lmod.readthedocs.io/en/latest/010_user.html — Lmod User Guide
[7] https://docs.alcf.anl.gov/running-jobs/example-job-scripts — ALCF Example Job Scripts
[8] https://docs.alcf.anl.gov/aurora/running-jobs-aurora — Running Jobs on Aurora

---
title: "Lustre Best Practices on ALCF Systems"
category: storage
systems: [aurora, polaris, crux]
tags: [storage, lustre, lfs, quota, striping, filesystem, eagle, flare]
description: >
  Use shared-filesystem etiquette to limit metadata-server load while inspecting
  ALCF Lustre quotas, space usage, OST status, and striping. Load before large
  writes, broad directory scans, or layout changes.
last_verified: "2026-12"
alcf_docs_url: "https://docs.alcf.anl.gov/data-management/filesystem-and-storage/"
---

## Purpose

Use this skill to inspect ALCF Lustre quotas, space usage, OST status, and file
striping before large writes, broad directory scans, or layout changes. It covers
basic ALCF commands and shared-filesystem precautions derived from ALCF guidance,
not a workload-specific performance tuning study.[1][8][9]

## Prerequisites

- Access to an ALCF login node and permission to inspect the target path.
- Use Eagle (`/eagle` or `/lus/eagle/projects`) on Polaris/Crux and Flare
  (`/flare` or `/lus/flare/projects`) on Aurora for intensive job output and
  large files. Home is intended for small files and binaries.[1]
- Verification scope, 2026-12-23: read-only probes passed on Aurora. Polaris and
  Crux were not reachable from the agent, so their behavior is not live-verified.
  `lfs setstripe` was not executed; its syntax comes from ALCF training and the
  current Aurora `lfs help setstripe` output.[7][8]

## Key Facts

- Eagle and Flare project data is **not backed up**. Archive critical data
  elsewhere; do not treat project Lustre as archival storage.[1]
- `myquota` and `myprojectquotas` are the current ALCF-documented quota wrappers.
  Project quota applies to all data in the project directory, regardless of file
  ownership.[2]
- `lfs help` lists commands; `lfs df <path>` checks space usage; and
  `lfs osts <path>` lists OST names and status. Output can be long.[8]
- `lfs getstripe <path>` inspects layout. `lfs setstripe` sets a file layout or a
  directory's default layout for new children.[7][8]
- New children inherit a directory's default layout. Treat an existing file's
  layout as fixed unless following advanced, version-specific composite-layout
  guidance.[7][8]
- Large shared files can benefit from additional stripes, while small files and
  file-per-process workloads often suit defaults. Benchmark rather than maximizing
  stripe count blindly.[7]

### Shared-filesystem etiquette

- ALCF training describes MDSes as maintaining filesystem namespace and key file
  metadata, and asks users to maximize system efficiency.[9] As a shared-system
  precaution, use the narrowest path that answers your question and avoid
  unnecessary broad or recursive scans such as `ls -R /`, `find /`, and `du /`.
  Plain `ls /` is not inherently prohibited; risk depends on directory size and
  whether the operation is recursive.
- The `du` example below scans every entry in the current directory.[2] As a
  precaution, run it only when needed, not routinely on large project roots.
- Aurora probes produced extensive output for directory `getstripe`; as a
  precaution, target a specific file or use `lfs getstripe -d` or `-c -S` instead
  of inspecting a large directory.
- On Aurora, avoid having every rank hit Lustre independently during repeated
  read-mostly startup. ALCF documents Copper as a read-only cooperative cache
  that reduces redundant metadata/data traffic.[11] For many tiny files, ALCF's
  Data Mover guide specifically describes reducing **metadata storms**.[12]

## Examples

### Check quotas and directory usage

```bash
myquota
myprojectquotas

# Scan only when needed; this reads every entry in the current directory.
du -chs * .[^.]* | sort -hr
```

These quota and usage commands are given in ALCF's Disk Quota guide.[2] As a
precaution, avoid running the `du` scan routinely on large shared roots.

### Check space and OST status

```bash
lfs help
lfs df <path>
lfs osts <path>
```

Replace `<path>` with the relevant Lustre mount or project directory. These three
commands and their purposes are listed in ALCF's Parallel I/O training.[8]

### Inspect a file or directory layout

```bash
lfs getstripe <file>
lfs getstripe -d <directory>  # Directory default only; limits output.
lfs getstripe -c -S <file>    # Only stripe count and stripe size.
```

The base `getstripe` command is covered by ALCF training.[7][8] The `-d`, `-c`,
and `-S` forms were verified with `lfs help getstripe` and read-only probes on
Aurora in 2026-12.

### Set a default layout for new children

```bash
# Illustrative values only, not a tuning recommendation.
# $HOME is only a safe sandbox; use project Lustre for real data.
# mkdir fails if this path already exists.
stripe_dir="$HOME/my-new-stripe-directory"
mkdir "$stripe_dir"
lfs setstripe --stripe-size 1M --count 2 "$stripe_dir"
lfs getstripe -d "$stripe_dir"
```

The `$HOME` path is only a safe sandbox; use an appropriate Eagle/Flare project
directory for real data. Use only a new directory you own. Current Aurora help says
`setstripe` can create or **replace** a directory's default layout; do not run it on
shared roots or existing data directories unless replacement is intended.[7][8]

## Common Pitfalls

- If you need retained project data, remember that Eagle and Flare are **not
  backed up**; make an independent archive copy.[1]
- If `getstripe` produces thousands of lines, you inspected a directory with many
  entries or used recursive output. Target a specific file, use
  `lfs getstripe -d <directory>` for the directory default, or use
  `lfs getstripe -c -S <file>` for only count and size.
- As a precaution, if you are about to run `ls -R /`, `find /`, or `du /` on a
  shared root, stop and narrow the path first.
- If you need a different layout for an existing file, do not assume in-place
  re-striping is safe. Traditional ALCF guidance says to recreate the file in a
  directory with the desired default; current composite-layout operations require
  version-specific expertise.[7][8]
- If you are tempted to choose `stripe_offset` or explicit OST placement, stop
  unless you have a workload-specific reason. ALCF training recommends letting
  Lustre choose the OSTs.[8]
- If a command is missing or returns permission errors on Polaris or Crux, stop
  and verify that system's current behavior rather than copying Aurora output.
  Those systems were not reachable during this verification.

## See Also

- `../systems/aurora/overview.md` — Aurora Flare and DAOS distinctions.
- `../systems/polaris/overview.md` — Polaris Eagle and local scratch.
- `../systems/crux/overview.md` — Crux Eagle/Grand storage.
- `../agents/safety.md` — shared-filesystem safety and quota checks.
- `../globus/data-transfer.md` — supported data movement and archival transfer.

## Sources

[1] https://docs.alcf.anl.gov/data-management/filesystem-and-storage — ALCF File Systems and Storage
[2] https://docs.alcf.anl.gov/data-management/filesystem-and-storage/disk-quota — ALCF Disk Quota
[7] https://www.alcf.anl.gov/sites/default/files/2021-05/IO-optimization_mcpheeters.pdf — ALCF IO Optimization Training Slides
[8] https://www.alcf.anl.gov/files/Zamora_Parallel_IO_Storage_Oct4_2018.pdf — ALCF Parallel IO and Storage Training
[9] https://www.alcf.anl.gov/sites/default/files/2024-11/io-alcf-hpc-workshop-10_24.pdf — ALCF HPC Workshop File Systems 2024
[11] https://docs.alcf.anl.gov/aurora/data-management/copper/copper — ALCF Copper Cooperative Cache
[12] https://docs.alcf.anl.gov/aurora/data-management/moving_data_to_aurora/datamover — ALCF Data Mover

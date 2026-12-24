---
title: "Submit a Minimal PBS Job with qsub"
category: jobs
systems: [aurora, polaris]
tags: [jobs, pbs, qsub, job-submission, scheduler]
description: >
  Submit a small, explicit PBS script with qsub after checking the target queue.
  Load for basic job submission and job-ID handling.
last_verified: "2026-10"
alcf_docs_url: "https://docs.alcf.anl.gov/running-jobs/pbs-quick-start"
---

## Purpose

Submit a minimal PBS script with explicit account, queue, and resource requests.
The goal is a safe basic pattern, not every `qsub` option.

**Verification scope:** No new job was submitted for this revision. Read-only
`qsub --version` and `qstat -Bf` checks ran on Polaris and Aurora on 2026-12-23.
The submission pattern comes from ALCF documentation and previously verified job
scripts, so `last_verified` remains 2026-10.

## Prerequisites

- An ALCF project you are authorized to charge.
- A target queue whose current limits and your authorization you checked with
  `qstat -Q` and `qstat -Qf <queue>`.
- Input and output paths on filesystems available to the job.

## Key Facts

- ALCF submissions require an account, walltime, and filesystem request. Choose
  the queue deliberately rather than copying another system's queue name.
- `select=1` requests one PBS chunk, typically one whole node on ALCF systems.
  Confirm the local meaning and any required `system=` or placement options.
- Put `#PBS` directives before the first executable line.
  **PBS directives do not expand shell variables**. Use literal values rather
  than `#PBS -A ${PROJECT}`.
- `qstat -Bf` exposes `resources_available.valid_filesystems`. Use that output and
  target-system documentation to select accepted names; they are not mount paths.
- A returned job ID proves acceptance only, not execution or success. Record the
  exact ID and inspect it with `qstat`.
- **No job ID** means you must not assume submission succeeded. Read the error and
  check for an existing job before retrying to avoid duplicates.

## Examples

### Minimal submit script

```bash
#!/bin/bash -l
#PBS -N example
#PBS -A <project>
#PBS -q <queue>
#PBS -l select=1
#PBS -l walltime=00:30:00
#PBS -l filesystems=<fs1:fs2>
#PBS -j oe
#PBS -o <output-path>

set -euo pipefail
cd "${PBS_O_WORKDIR}"
printf 'hostname: '
hostname
```

Replace every placeholder and ensure the output directory already exists.

### Discover filesystem names and submit once

```bash
qstat -Bf | grep resources_available.valid_filesystems
qsub job.pbs
```

Save the returned job ID, then inspect that exact job:

```bash
qstat -u "$USER"
qstat -x -f <jobid>
```

## Common Pitfalls

- Missing account, walltime, or filesystems can cause immediate rejection. Read
  the error instead of resubmitting unchanged.
- Shell variables in `#PBS` directives are not expanded. Generate the script with
  literal values or submit options instead.
- A routing queue can accept a job and forward it elsewhere. Inspect the resulting
  job and queue rather than assuming it stays in the submission queue.
- Do not retry after an ambiguous timeout without checking whether a job ID was
  created. Duplicate submissions can consume allocation.

## See Also

- [Inspect queues and jobs with qstat](qstat.md)
- [Check reservations with pbs_rstat](pbs-rstat.md)
- [Inspect node state with pbsnodes](pbsnodes.md)
- [ALCF PBS quick start](https://docs.alcf.anl.gov/running-jobs/pbs-quick-start)

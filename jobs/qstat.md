---
title: "Inspect PBS Queues and Jobs with qstat"
category: jobs
systems: [aurora, polaris]
tags: [jobs, pbs, qstat, queue-depth, scheduler]
description: >
  Inspect PBS queue structure, point-in-time depth, and job state with qstat.
  Load before choosing a queue or diagnosing a queued or finished job.
last_verified: "2026-12"
alcf_docs_url: "https://docs.alcf.anl.gov/running-jobs/working-with-pbs"
---

## Purpose

Use these few read-only `qstat` forms to understand the local queue structure,
current depth, and job state before making a submission or diagnosis. This is a
basic workflow, not a complete command reference.

The examples were checked read-only on Polaris and Aurora on 2026-12-23. Queue
names and limits are intentionally not copied here; the target system is
authoritative.

## Prerequisites

- Access to an ALCF login node with PBS commands available.
- Replace `<queue>` and `<jobid>` with values visible to your user.
- No administrator privileges are needed for these queries.

## Key Facts

- `qstat -Q` shows one line per queue. `Tot` is the total job count; `Que`,
  `Run`, `Hld`, `Wat`, `Trn`, and `Ext` provide the point-in-time breakdown.
- `Ena` and `Str` show whether a queue is enabled and started. `Type` distinguishes
  execution and routing queues. Enabled does not mean authorized for your project.
- Queue depth is a **point-in-time** observation, not a start-time estimate. A
  short queue can still have restrictive limits, reservations, or priority rules.
- `qstat -Qf <queue>` exposes queue limits and state. Look for `enabled = True`,
  `started = True`, node/walltime bounds, and per-user or per-project caps.
- `qstat -u "$USER"` shows your current jobs. Adding `-x` includes finished jobs,
  but history can be long; target a job ID when possible.
- Basic job states are `Q` queued, `R` running, `H` held, `E` exiting, and `F`
  finished. **`F` does not mean successful**: check `Exit_status`, `comment`,
  application logs, and expected artifacts.
- Fixed-width output can end in `*` when truncated. Add `-w` for wide output when
  identifying jobs.

## Examples

### Inspect queue structure and depth

```bash
qstat -Q
```

Read `Tot` and the state columns together. Do not treat `Que` alone as total depth.

### Inspect a queue's limits and readiness

```bash
qstat -Qf <queue> | grep -E 'enabled|started|resources_(min|max)\.(nodect|walltime)|max_run|max_queued|queued_jobs_threshold'
```

Confirm readiness and authorization separately. Limits vary by queue and system.

### Inspect your jobs and a targeted finished job

```bash
qstat -u "$USER"
qstat -x -u "$USER"  # Optional history; this can be long.
qstat -x -f <jobid> | grep -E 'Job Id|job_state|Exit_status|comment|resources_used.walltime'
```

For a finished job, `Exit_status = 0` is useful evidence but does not replace
checking the application output.

## Common Pitfalls

- Do not choose a queue from depth alone. Check its limits, your authorization,
  reservations, and resource shape first.
- Empty output from `qstat -u "$USER"` means no visible current jobs for you; it
  does not mean the queue is empty.
- Do not run a tight `qstat` polling loop. Query at decision points and inspect
  job logs between scheduler queries.
- Do not infer success from `job_state = F` or from a queue's `Run` count.

## See Also

- [Submit a minimal job with qsub](qsub.md)
- [Check reservations with pbs_rstat](pbs-rstat.md)
- [Inspect node state with pbsnodes](pbsnodes.md)
- [ALCF PBS guidance](https://docs.alcf.anl.gov/running-jobs/working-with-pbs)

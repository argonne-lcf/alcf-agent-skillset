---
title: "Inspect PBS Reservations with pbs_rstat"
category: jobs
systems: [aurora, polaris]
tags: [jobs, pbs, pbs-rstat, reservations, scheduler]
description: >
  Check visible PBS reservations and their authorization with pbs_rstat.
  Load before relying on reserved capacity or a reservation queue.
last_verified: "2026-12"
alcf_docs_url: "https://docs.alcf.anl.gov/running-jobs/machine-reservations"
---

## Purpose

Use `pbs_rstat` for a basic check of visible PBS reservations before relying on
reserved capacity or submitting to a reservation queue. It does not replace
queue, job, or node queries.

Read-only summary and targeted-detail examples were checked on Polaris and
Aurora on 2026-12-23.

## Prerequisites

- Access to an ALCF login node with PBS commands available.
- A reservation ID from the summary output when requesting details.
- Separate confirmation that your identity and project may use the reservation.

## Key Facts

- `pbs_rstat` reports visible **classic reservations**, not jobs, queue depth, or
  general node availability.
- **Empty output** means no visible classic reservation. It **does not prove** that
  no capacity is allocated; user queues, node tags, and other mechanisms can
  represent capacity.
- Summary columns include reservation ID, queue, user, state, and
  start/duration/end. Summary times can be **relative** or truncated, so do not
  use them alone for precise scheduling decisions.
- `pbs_rstat -f <resv_id>` returns the detailed record. Check `reserve_state`,
  `reserve_start`, `reserve_end`, `reserve_duration`, `queue`, `Authorized_Users`,
  and the requested resources.
- A base reservation ID from the summary can be used for the detailed query.
  Detailed output can still be long when many nodes are listed.
- A visible reservation does not imply that you are authorized to use it or that
  its resources are currently free.

## Examples

### List visible reservations

```bash
pbs_rstat
```

Treat this as a point-in-time summary. Empty output is not proof of no allocated
capacity.

### Inspect one reservation without dumping its node list

```bash
pbs_rstat -f <resv_id> | grep -E '^(Resv ID|reserve_state|reserve_start|reserve_end|reserve_duration|queue|Authorized_Users)'
```

Confirm the detailed state, time window, queue, and authorized users before making
a submission decision.

## Common Pitfalls

- Do not interpret empty `pbs_rstat` output as an idle or unreserved machine.
- Do not parse relative summary times as absolute timestamps. Use the detailed
  record and facility guidance when the exact window matters.
- Do not submit to a reservation queue solely because it appears in the output.
  Check `Authorized_Users`, project rules, and current queue limits first.
- Avoid unfiltered detailed queries when a reservation contains many nodes.

## See Also

- [Inspect queues and jobs with qstat](qstat.md)
- [Inspect node state with pbsnodes](pbsnodes.md)
- [Submit a minimal job with qsub](qsub.md)
- [ALCF machine reservations](https://docs.alcf.anl.gov/running-jobs/machine-reservations)

---
title: "Inspect PBS Node State with pbsnodes"
category: jobs
systems: [aurora, polaris]
tags: [jobs, pbs, pbsnodes, node-state, scheduler]
description: >
  Query targeted PBS node state and summarize cluster state with pbsnodes.
  Load when node availability affects a submission decision.
last_verified: "2026-12"
alcf_docs_url: "https://docs.alcf.anl.gov/running-jobs/working-with-pbs"
---

## Purpose

Use `pbsnodes` for basic, read-only node-state and resource queries. The command
is **`pbsnodes`** (no underscore); `pbs_nodes` is not the standard command.

The targeted and summary examples below were checked on Polaris and Aurora on
2026-12-23, including the nested JSON envelope and metadata filtering.

## Prerequisites

- Access to an ALCF login node with PBS commands available.
- A node name for targeted queries, or permission to read cluster-wide state.
- Python 3 only for the optional JSON summary; no third-party packages are needed.

## Key Facts

- Use **query forms only**. Do not use `pbsnodes` to mark nodes down, free, or
  offline; those are administrative state changes.
- `pbsnodes -F json <node>` requests machine-readable data for one node. Plain
  `pbsnodes <node>` can also be long when the node has many jobs.
- Inspect `state` and selected `resources_available` fields such as `ncpus`,
  `ngpus`, and `queue_tags` when present. Fields vary by system and node.
- JSON can wrap node records in a top-level `nodes` object and include metadata.
  Filter for dictionaries containing `state` instead of assuming every value is
  a node record.
- Node states can be composite strings, and optional fields can be absent. Do not
  assume one state value or that `queue_tags` always exists.
- **free nodes do not override** queue authorization, node tags, project caps,
  reservations, chunk shape, filesystem requirements, or scheduling priority.

## Examples

### Query one node

```bash
pbsnodes -F json <node>
```

Extract only the fields you need; even a single node can have a long job list.

### Summarize node states instead of dumping every node

```bash
pbsnodes -F json -a | python3 -c '
import json, sys, collections
d = json.load(sys.stdin)
root = d.get("nodes", d) if isinstance(d, dict) else d
if isinstance(root, dict):
    nodes = [n for n in root.values() if isinstance(n, dict) and "state" in n]
else:
    nodes = [n for n in root if isinstance(n, dict) and "state" in n]
print(collections.Counter(n.get("state", "unknown") for n in nodes))
'
```

This preserves composite state strings and ignores non-node metadata. Use the
result as a point-in-time distribution, not as proof that your job can start.

## Common Pitfalls

- If `pbs_nodes` is not found, use `pbsnodes`; the standard name has no underscore.
- Do not equate `free` with available to your project. Check queue limits,
  reservations, node tags, and your requested resource shape as well.
- Avoid unfiltered `pbsnodes -a` or `pbsnodes -F json -a` output on large systems.
  Request one node or pipe JSON through a small summary like the example above.
- Do not infer job success or queue depth from node state. Use `qstat` for jobs
  and queues, and `pbs_rstat` for visible classic reservations.

## See Also

- [Inspect queues and jobs with qstat](qstat.md)
- [Check reservations with pbs_rstat](pbs-rstat.md)
- [Submit a minimal job with qsub](qsub.md)
- [ALCF PBS guidance](https://docs.alcf.anl.gov/running-jobs/working-with-pbs)

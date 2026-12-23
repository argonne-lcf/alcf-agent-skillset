---
title: "Run Bash on ALCF Endpoints via Globus Compute"
name: alcf-remote-bash
category: jobs
systems: [polaris, crux]
tags: [globus-compute, remote-bash, polaris, crux, interactive, env-probe]
description: >
  Run a bash command on an ALCF compute endpoint (polaris / crux) via Globus
  Compute, using the wrapper script `remote-bash/remote_bash.py` in the repo.
  Use when the user wants to execute something on an ALCF system without going
  through the IRI API — typically for short interactive-style runs, env probes,
  or driving an existing analysis script. For submit/poll/fetch semantics, use
  the IRI job-submission skill. This submits via Globus Compute, which queues a
  PBS job under the hood and waits synchronously for stdout/stderr.
last_verified: "2026-09"
---

# alcf-remote-bash — Run bash on an ALCF endpoint via Globus Compute

## Purpose

`remote-bash/remote_bash.py` is a small typer CLI that submits a
`subprocess.run(["bash","-c", cmd])` call to a registered Globus Compute
endpoint on Polaris / Crux and prints the returned
`{exit_code, stdout, stderr}` dict back to your terminal.

The script's shebang is `uv run --script`, so it self-installs its deps
(`globus-compute-sdk`, `typer`, `alcf-tokens`) into a uv cache on first run.

## Prerequisites

- `uv`, or a Python environment containing the inline script dependencies.
- An ALCF allocation and Globus Compute authentication available to your user.
- An authorized project account and queue for the target system. `--account` is
  required; never assume access to another user's or an internal shared project.

## Key Facts

- Each invocation can consume a PBS queue slot and blocks until the remote
  command finishes or the local future times out.
- The result contains `exit_code`, `stdout`, and `stderr`; output files remain
  on the remote filesystem.
- The remote command runs under non-login `bash -c`; include module or
  environment setup in the command or endpoint `worker_init`.

## When to use

- The user asks to "run X on Polaris/Crux" and either says
  *"use remote_bash"* or implies a synchronous one-shot (no need for the
  full IRI submit/poll/fetch dance).
- Quick env probes, `ls`/`find`/`module avail`/`which python`, single Python
  scripts that finish in well under the timeout.
- Driving an already-set-up analysis pipeline that just needs to be invoked.

Prefer the IRI job-submission skill instead when:
- The user explicitly says "IRI API" or wants the JobSpec path.
- The work is long-running and you'd rather queue + poll than block.
- You need to retrieve a file that wasn't already produced via stdout
  (`remote_bash` only returns stdout/stderr — files stay on the cluster).

## Auth

The `alcf-tokens` path below was verified end-to-end against Polaris on
2026-09-29 (`--endpoint polaris --queue debug "hostname && date"` returned
`exit_code: 0` with no fallback warning).

There are two ways `remote_bash.py` can authenticate to Globus Compute, and
the script tries them in this order:

1. **`alcf-tokens` (preferred).** If the `alcf-tokens` package is available and
   the user has logged in with it, the script calls
   `alcf_tokens.auth.get_service_authorizer("globus-compute")` and builds the
   Globus Compute `Client` from that authorizer. `alcf-tokens` is the
   centralized ALCF token CLI — see the `alcf-tokens` skill
   (`../software/alcf-tokens.md`) for the full reference.
2. **globus-compute-sdk default cache (fallback).** If `alcf-tokens` isn't
   installed or no valid token is found, `gcc` is left `None` and the SDK
   falls back to its own Globus Auth cache under `~/.globus_compute/`. The
   first remote call then blocks on an interactive browser login if that
   cache is empty or expired.

There is no `$alcf_access_token` involvement — that's only for the IRI API.

### Making sure Claude finds alcf-tokens–managed tokens

If the user manages their tokens with `alcf-tokens`, two things must line up
or the script silently drops back to the `~/.globus_compute/` path:

- **`alcf-tokens` must be importable in the env the script runs in.** The
  script's shebang runs it via `uv run --script`, and the inline dependency
  block at the top of `remote_bash.py` now lists `alcf-tokens`, so `uv run`
  installs it into the script's cache automatically. If you instead invoke it
  inside an existing venv/conda env (`python ./remote-bash/remote_bash.py ...`),
  that env must have `alcf-tokens` installed (`pip install alcf-tokens`).
- **The user must have logged in for the `globus-compute` service:**

  ```bash
  alcf-tokens login globus-compute      # or: alcf-tokens login   (all services)
  ```

  Tokens are stored per-user (not per-venv) in the shared `alcf-tokens` cache, so
  any env with the package installed picks them up, and `get_service_authorizer`
  refreshes the access token as needed. See the `alcf-tokens` skill
  (`../software/alcf-tokens.md`) for the cache path and details.

Verify the token is present before a run with `alcf-tokens get-token
globus-compute` (exit 0 with non-empty output = present). Use `get-token`, not
`test-token` — the latter reports "not yet implemented" for this service.

If `alcf-tokens` has no valid token, `get_service_authorizer` raises
`AuthError` telling the user to run `alcf-tokens login`. The script catches
that, prints a one-line note to stderr, and falls back to the SDK default
auth — so if you expected alcf-tokens to be used but see that note, the fix is
`alcf-tokens login globus-compute`.

If the user hits an auth error and is **not** using alcf-tokens, tell them to
run any `remote_bash.py` call in a real terminal once to refresh the
`~/.globus_compute/` cache, then come back.

## Invocation

```bash
uv run ./remote-bash/remote_bash.py \
  --endpoint <polaris|crux> \
  --account  <project>          # required; use your authorized project
  --queue    <queue>            # default: debug
  --cwd      <remote_dir>       # optional; defaults to endpoint's home
  --timeout  <seconds>          # default: 300; killed remotely after this
  --venv     <conda/venv path>  # default: /opt/globus-compute-agent/venv-py313
  "<bash command>"
```

Endpoint IDs are hardcoded in the script (`EP_MAP`):

| name    | uuid                                       |
|---------|--------------------------------------------|
| polaris | 9a947ba5-f537-4681-acf3-cc66485aadec       |
| crux    | fd8b54bb-9452-411d-8e3a-09408156a886       |

## What it returns

The CLI prints a single Python repr of `{"exit_code": int, "stdout": str,
"stderr": str}` to stdout. Both streams are truncated to stay under a 10 MB
serialization limit, with the larger stream getting proportionally more
budget. Truncation footers look like `[truncated — N bytes total]`.

Parse the result as a Python dict (`ast.literal_eval`) rather than treating
it as JSON — the script uses `print()` of the raw dict, so strings are
single-quoted Python style.

## Quoting and the `cmd` string

Whatever you pass becomes the argument to `bash -c` *on the remote*. That
means:

- The IRI/PBS GraphQL pitfalls from the IRI job-submission skill do **not** apply here —
  Globus Compute pickles the string and sends it intact, so `|`, `"`, `\n`,
  heredocs, escapes all survive. Write normal bash.
- The shell that runs `cmd` is a non-login `bash -c` (no `-l`), so
  `~/.bash_profile` is *not* sourced. If you need modules or conda, the
  command itself must source the right setup (e.g.
  `module use /soft/modulefiles && module load conda && source <env>`),
  OR rely on whatever the Globus Compute endpoint's worker has on PATH
  (the `--venv` flag controls that — points at a conda env that the
  endpoint activates before running user code).

## Examples

### Single-line hostname

```bash
uv run ./remote-bash/remote_bash.py \
  --endpoint polaris --account '<project>' --queue debug \
  "hostname && date"
```

### Environment probe

```bash
uv run ./remote-bash/remote_bash.py \
  --endpoint polaris --account '<project>' --queue debug --timeout 600 \
  "module use /soft/modulefiles && module avail && which python"
```

## Common Pitfalls

- **Timeout**: the `--timeout` is enforced both inside the remote
  `subprocess.run` and as `future.result(timeout=timeout+10)` locally. If
  the remote job sits in PBS queue longer than `timeout`, the local future
  raises `TimeoutError`. Bump `--timeout` for queued workloads, or stick to
  `--queue debug`.
- **Resource allocation**: every invocation triggers a PBS submission via
  the endpoint config (`account`, `queue`). Even a 2-second `hostname`
  job consumes a queue slot. Don't loop this for polling.
- **Working directory**: `--cwd` defaults to the endpoint's PBS working
  dir (usually `$HOME`). Pass an absolute path if you need to write
  somewhere specific.
- **Files stay remote**: stdout/stderr come back; nothing else. To pull
  a file, either include `base64 FILE` in your command and decode locally,
  or scp it after the fact.
- **SDK/worker Python mismatch**: globus-compute-sdk warns if the local
  Python version differs from the endpoint worker's (e.g. SDK 3.12 vs
  worker 3.13). Usually harmless; if you see deserialization errors,
  match the local Python to the endpoint's.
- **Cosmetic shutdown trace**: the SDK may print a `RuntimeError: can't
  create new thread at interpreter shutdown` after the result has already
  been returned. The result is valid; ignore the trace.

## Dispatch

1. Construct the bash command you want to run, including any
   `module load` / `source` setup needed for the remote env.
2. Run `uv run ./remote-bash/remote_bash.py --endpoint <X> --account <Y> --queue <Z>
   "<cmd>"`.
3. Wait — the call blocks until PBS schedules the job, runs it, and
   returns the dict.
4. Parse the printed dict, show `stdout` (and `stderr` if non-empty) to
   the user, and report the exit code.

## What NOT to do

- Don't poll a long job with repeated `remote_bash` calls — each one is a
  fresh PBS submit. If you need to wait on something, do the wait inside
  the bash command (`while ...; do sleep 30; done`) and bump `--timeout`.
- Don't use this for jobs that don't fit in a single node / queue slot —
  for multi-node MPI or long allocations, use the IRI job-submission skill instead.
- Don't paste secrets into the `cmd` string — it's serialized through
  Globus Compute and lands in worker logs.

## See Also

- [Facility multiuser Globus Compute endpoints](../globus/globus-compute-multiuser-endpoints.md)
- [ALCF Tokens](../software/alcf-tokens.md)
- [IRI Job Submission](../iri/job-submission.md)
- [Official ALCF Globus Compute documentation](https://docs.alcf.anl.gov/services/globus-compute/)

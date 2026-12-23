#!/usr/bin/env uv run --script
# /// script
# dependencies = [
#   "globus-compute-sdk",
#   "typer",
#   "alcf-tokens",
# ]
# ///
def remote_bash(cmd, cwd=None, timeout=300):

    import subprocess, json, os

    LIMIT = 9_500_000  # slightly below 10MB limit


    def truncate(s, max_bytes):
        b = s.encode()
        if len(b) <= max_bytes:
            return s
        return b[:max_bytes].decode(errors="ignore") + f"\n[truncated — {len(b)} bytes total]"

    def fit(stdout, stderr):
        out_len = len(stdout.encode())
        err_len = len(stderr.encode())
        total = out_len + err_len
        if total <= LIMIT:
            return stdout, stderr

        ratio = out_len / total if total else 0.5
        stdout_budget = max(int(LIMIT * ratio), min(out_len, LIMIT // 10))
        stderr_budget = max(LIMIT - stdout_budget, min(err_len, LIMIT // 10))
        return truncate(stdout, stdout_budget), truncate(stderr, stderr_budget)

    try:
        r = subprocess.run(["bash", "-c", cmd], capture_output=True, timeout=timeout, cwd=cwd)
        stdout = r.stdout.decode(errors="replace")
        stderr = r.stderr.decode(errors="replace")
        rc = r.returncode
    except subprocess.TimeoutExpired as e:
        stdout = (e.stdout or b"").decode(errors="replace")
        stderr = (e.stderr or b"").decode(errors="replace")
        stderr += f"\n[timed out after {timeout}s]"
        rc = 124

    stdout, stderr = fit(stdout, stderr)
    return {"exit_code": rc, "stdout": stdout, "stderr": stderr}

from globus_compute_sdk import Executor, Client
from globus_compute_sdk.serialize import ComputeSerializer, CombinedCode
from typer import Option, Typer
import sys

EP_MAP = {
    "polaris": "9a947ba5-f537-4681-acf3-cc66485aadec",
    "crux": "fd8b54bb-9452-411d-8e3a-09408156a886",
}

from enum import Enum

class Endpoint(str, Enum):
    polaris = "polaris"
    crux = "crux"


serializer = ComputeSerializer(strategy_code=CombinedCode())

app = Typer()

@app.command()
def main(
    command: str,
    cwd: str  | None = None,
    timeout: int = 300,
    account: str = Option(..., "--account", help="ALCF project account (required)"),
    queue: str = "debug", 
    venv: str = "/opt/globus-compute-agent/venv-py313", 
    endpoint: Endpoint = "polaris",
):
    config = {
        'max_retries_on_system_failure': 0,
        'account': account,
        'queue': queue,
        'worker_init': f"source {venv.rstrip('/')}/bin/activate",
    }
    endpoint_id = EP_MAP[endpoint]

    # Prefer tokens managed by the `alcf-tokens` CLI (`alcf-tokens login`), if
    # present. get_service_authorizer reads the stored globus-compute token from
    # ~/.globus/app/<client-id>/alcf_tokens/tokens.json. If alcf-tokens isn't
    # installed or the user hasn't logged in, fall back to globus-compute-sdk's
    # own auth cache (~/.globus_compute/) — but say so, so a stale/expired
    # alcf-tokens login doesn't fail silently.
    try:
        from alcf_tokens.auth import get_service_authorizer
        authorizer = get_service_authorizer("globus-compute")
        gcc = Client(authorizer=authorizer)
    except ImportError:
        gcc = None
    except Exception as e:
        print(f"alcf-tokens auth unavailable ({e}); falling back to "
              "globus-compute-sdk default auth. Run `alcf-tokens login "
              "globus-compute` to use alcf-tokens.", file=sys.stderr)
        gcc = None

    with Executor(endpoint_id=endpoint_id, client=gcc, user_endpoint_config=config, serializer=serializer) as gce:
        future = gce.submit(remote_bash, cmd=command, cwd=cwd, timeout=timeout)
        print("Submitted task to remote endpoint, waiting for result...", file=sys.stderr)
        print(future.result(timeout=timeout+10))

if __name__ == "__main__":
    app()

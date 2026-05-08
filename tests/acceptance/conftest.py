import subprocess
import sys
import time
import tracemalloc
from pathlib import Path

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "FakeProject"

DECLARED = {"requests", "flask", "numpy", "pandas", "click"}
UNUSED = {"flask", "numpy", "pandas"}
GHOST = {"boto3"}


def run_cli(args, timeout=60):
    cmd = [sys.executable, "-m", "py_pip_man"] + args

    tracemalloc.start()
    t0 = time.perf_counter()

    resultado = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        timeout=timeout,
    )

    elapsed = time.perf_counter() - t0
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    peak_mb = round(peak / 1024 / 1024, 2)
    elapsed_s = round(elapsed, 3)

    # --- METRICS LOGGING ---
    log_file = Path(__file__).parent / "metrics.log"
    with open(log_file, "a", encoding="utf-8") as f:
        cmd_str = " ".join(args)
        f.write(f"{cmd_str}|{elapsed_s}|{peak_mb}\n")
    # -----------------------

    return {
        "stdout": resultado.stdout,
        "stderr": resultado.stderr,
        "returncode": resultado.returncode,
        "elapsed_s": elapsed_s,
        "peak_mem_mb": peak_mb,
    }

"""Run all source fetchers concurrently and build unified dataset."""
from __future__ import annotations

import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent

FETCHERS = [
    ("cannjudge", ["fetch_cannjudge.py"]),
    ("aicomp", ["fetch_aicomp.py"]),
    ("mgtv", ["fetch_mgtv.py"]),
    ("tianchi", ["fetch_tianchi.py"]),
    ("datafountain", ["fetch_datafountain.py"]),
    ("modelscope", ["fetch_modelscope.py"]),
    ("aistudio", ["fetch_aistudio.py"]),
    ("tencent", ["fetch_tencent.py"]),
    ("aibetas", ["fetch_aibetas.py"]),
    ("devpost", ["fetch_devpost.py"]),
    ("mlcontests", ["fetch_mlcontests.py"]),
    ("mlh", ["fetch_mlh.py"]),
    ("devfolio", ["fetch_devfolio.py"]),
    ("hack2skill", ["fetch_hack2skill.py"]),
    ("hackerearth", ["fetch_hackerearth.py"]),
    ("competehub", ["fetch_competehub.py", "50"]),
    ("checkagent", ["fetch_checkagent.py"]),
    ("aicontest", ["fetch_aicontest.py"]),
    ("openmlcomp", ["fetch_openml_competitions.py"]),
]


def run_one(name: str, cmd_args: list[str]) -> tuple[str, bool, float, str]:
    t0 = time.monotonic()
    cmd = [sys.executable, str(SCRIPTS_DIR / cmd_args[0]), *cmd_args[1:]]
    try:
        proc = subprocess.run(cmd, cwd=str(SCRIPTS_DIR), capture_output=True, text=True, timeout=90)
        elapsed = time.monotonic() - t0
        out = (proc.stdout + proc.stderr).strip()
        return name, proc.returncode == 0, elapsed, out
    except subprocess.TimeoutExpired:
        return name, False, time.monotonic() - t0, "timeout (>90s)"


def main():
    t_start = time.monotonic()
    ok_count = 0
    failed = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        futs = {pool.submit(run_one, name, args): name for name, args in FETCHERS}
        for fut in as_completed(futs):
            name, ok, elapsed, out = fut.result()
            status = "OK " if ok else "ERR"
            print(f"[{status}] {name:14s} ({elapsed:4.1f}s) {out.splitlines()[-1] if out else ''}")
            if ok:
                ok_count += 1
            else:
                failed.append(name)

    print(f"\nFetchers complete: {ok_count}/{len(FETCHERS)} succeeded in {time.monotonic() - t_start:.1f}s")
    if failed:
        print(f"Failed sources (kept previous cache): {', '.join(failed)}")

    subprocess.run([sys.executable, str(SCRIPTS_DIR / "build_data.py")], check=True)


if __name__ == "__main__":
    main()

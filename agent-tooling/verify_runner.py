#!/usr/bin/env python3
"""Parallel verification runner for agent-tooling/verify.sh."""
from __future__ import annotations

import concurrent.futures, glob, importlib.util, io, os, subprocess, sys, time, unittest
from pathlib import Path

try:
    import yaml  # noqa: F401
except ImportError:
    print("error: required Python package not found: PyYAML\nInstall it: python3 -m pip install pyyaml", file=sys.stderr)
    sys.exit(1)

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(SCRIPT_DIR))
import tooling  # noqa: E402


def _run_cmd(cmd: list[str], cwd: Path = REPO_ROOT) -> tuple[bool, str]:
    p = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (True, p.stdout.strip()) if p.returncode == 0 else (False, (p.stdout + "\n" + p.stderr).strip())


def _check_bash_syntax() -> tuple[bool, str]:
    r = subprocess.run(["git", "-C", str(REPO_ROOT), "ls-files", "-co", "--exclude-standard", "-z"], capture_output=True, check=True)
    files: list[str] = []
    for raw in r.stdout.split(b"\0"):
        if not raw: continue
        rel = raw.decode("utf-8", errors="replace")
        p = REPO_ROOT / rel
        if not p.is_file(): continue
        if rel.endswith(".sh"): files.append(rel)
        else:
            try:
                first = p.open("rb").readline(128)
                if b"#!" in first and b"bash" in first: files.append(rel)
            except OSError: pass

    def parse(f: str) -> str:  # one bash -n per file: a concatenated batch can hide an unclosed block
        r = subprocess.run(["bash", "-n", str(REPO_ROOT / f)], capture_output=True, text=True)
        return f"{f}: {r.stderr.strip()}" if r.returncode != 0 else ""

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex: errs = [e for e in ex.map(parse, files) if e]
    return (False, "\n".join(errs)) if errs else (True, f"checked {len(files)} bash files")


def _check_node_browser() -> tuple[bool, str]:
    r = _run_cmd(["node", "--test", "scripts/browser-tools-profile.test.ts"])
    return r if not r[0] else _run_cmd(["node", "scripts/browser-tools.ts", "--help"])


def _check_video() -> tuple[bool, str]:
    vdir = REPO_ROOT / "skills/video-transcript-downloader"
    r = _run_cmd(["node", "-e", "import('youtube-transcript-plus').then(m=>{if(typeof m.YoutubeTranscript?.fetchTranscript!=='function')process.exit(1);})"], cwd=vdir)
    return r if not r[0] else _run_cmd(["node", "scripts/vtd.js", "transcript", "--help"], cwd=vdir)


def _load_cases(paths: list[Path]) -> list[tuple[str, unittest.TestCase]]:
    out = []
    for idx, p in enumerate(paths):
        spec = importlib.util.spec_from_file_location(f"vmod_{idx}", str(p))
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        for cs in unittest.defaultTestLoader.loadTestsFromModule(mod):
            for c in cs: out.append((f"{p.relative_to(REPO_ROOT)}::{c._testMethodName}", c))
    return out


def _run_case(case: unittest.TestCase) -> tuple[bool, str]:
    res = unittest.TestResult(); case.run(res)
    return (True, "") if res.wasSuccessful() else (False, "\n".join(tb for _, tb in res.failures + res.errors))


def main() -> int:
    t0 = time.perf_counter()
    os.chdir(REPO_ROOT)
    tasks: list[tuple[str, object]] = []
    # Schedule heaviest subprocess checks first so parallel workers finish together.
    for st in sorted(glob.glob("other-skills/marcus/*/test-*.sh") + glob.glob("skills/*/scripts/test-*.sh") + glob.glob("global/bin/test-*.sh")):
        if st.endswith("test-octopool-audit.sh") and sys.platform != "darwin":
            print(f"SKIP {st}: macOS only"); continue
        tasks.append((st, lambda path=st: _run_cmd(["bash", path])))
    for lbl, case in _load_cases([REPO_ROOT / p for p in ("tests/test_tooling.py", "global/tests/test_global.py", "tests/test_properties.py")]):
        tasks.append((lbl, lambda c=case: _run_case(c)))
    tasks += [
        ("Bash syntax", _check_bash_syntax),
        ("Browser helper", _check_node_browser),
        ("Video downloader", _check_video),
        ("Upstream overlay", lambda: (lambda rc, o, e: (rc == 0, o or e))(*tooling.run_overlay(["--check"]))),
        ("Skill front matter", lambda: (lambda rc, o, e: (rc == 0, o or e))(*tooling.run_validate_skills())),
        ("Skill topology policy", lambda: (lambda rc, o, e: (rc == 0, o or e))(*tooling.run_policy([]))),
        ("Skill author index", lambda: (lambda rc, o, e: (rc == 0, o or e))(*tooling.run_skill_index(["--check"]))),
    ]

    failures: list[tuple[str, str]] = []
    timings: list[tuple[float, str]] = []
    old_out, old_err = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = io.StringIO(), io.StringIO()
    try:
        def _timed(fn):
            s = time.perf_counter(); ok, msg = fn(); return ok, msg, time.perf_counter() - s
        workers = min(8, max(4, os.cpu_count() or 4))
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(_timed, fn): lbl for lbl, fn in tasks}
            for fut in concurrent.futures.as_completed(futs):
                lbl = futs[fut]
                try: ok, msg, el = fut.result()
                except Exception as exc: ok, msg, el = False, repr(exc), 0.0
                timings.append((el, lbl))
                if not ok: failures.append((lbl, msg))
    finally:
        sys.stdout, sys.stderr = old_out, old_err

    dt = time.perf_counter() - t0
    if os.environ.get("VERIFY_PROFILE") == "1":
        for el, lbl in sorted(timings, reverse=True)[:12]: print(f"  {el:5.2f}s  {lbl}")
    if failures:
        for lbl, msg in sorted(failures): print(f"\nFAIL {lbl}\n{msg}", file=sys.stderr)
        print(f"\nVerification failed ({len(failures)}/{len(tasks)} checks) in {dt:.2f}s.", file=sys.stderr)
        return 1
    print(f"Verification passed ({len(tasks)} checks in {dt:.2f}s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())

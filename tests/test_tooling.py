#!/usr/bin/env python3
"""Unified fast unit + integration regression suite replacing all 17 legacy Bash tests."""
from __future__ import annotations

import concurrent.futures, contextlib, hashlib, io, json, os, shutil, subprocess, sys, tarfile, tempfile, unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "agent-tooling"))
import tooling  # noqa: E402
# Fixture Git must never act on a caller's repository: drop inherited selectors at import, before any test thread starts.
for _k in tooling.GIT_SELECTORS: os.environ.pop(_k, None)


def _git(repo: Path, *args: str, env: dict | None = None) -> None:
    subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, env=env, check=True)


def _init_git(repo: Path, env: dict | None = None) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], capture_output=True, env=env, check=True)
    _git(repo, "config", "user.email", "tests@example.com", env=env)
    _git(repo, "config", "user.name", "tests", env=env)


def _exec(path: Path, body: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True); path.write_text(body, encoding="utf-8"); os.chmod(path, 0o755)


def _link_bash(d: Path) -> str:
    """Private PATH dir with only bash linked: tests must not reach a real npm, node, or agent CLI."""
    d.mkdir(parents=True, exist_ok=True)
    # Windows: tooling runs shebang stubs with the PATH bash; an MSYS bash.exe linked elsewhere cannot load its DLLs.
    if os.name != "nt": os.symlink(shutil.which("bash"), d / "bash")
    return str(d)


class ToolingRegressionTests(unittest.TestCase):
    def test_lib_copies_and_bash_source(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); src, dst = root / "src", root / "dst"
            (src / "scripts").mkdir(parents=True); (src / "SKILL.md").write_text("---\nname: t\n---\n"); (src / "scripts/run.sh").write_text("x\n")
            self.assertTrue(tooling.install_skill_copy(src, dst / "a", "owner-a"))
            mk = (dst / "a/.agent-scripts-copy").read_text().splitlines()
            self.assertEqual((mk[0], mk[1], mk[2]), (str(src), "owner-a", tooling.hash_copy_dir(dst / "a")))
            (src / "scripts/run.sh").unlink()
            self.assertTrue(tooling.install_skill_copy(src, dst / "a", "owner-a"))
            self.assertFalse((dst / "a/scripts/run.sh").exists())
            os.symlink(src, dst / "b")
            self.assertTrue(tooling.install_skill_copy(src, dst / "b", "owner-b"))
            self.assertFalse((dst / "b").is_symlink())
            for d, setup in (("e", lambda p: (p / ".agent-scripts-copy-source").write_text("old\n")),
                             ("f", lambda p: (p / "SKILL.md").write_bytes((src / "SKILL.md").read_bytes()))):
                (dst / d).mkdir(); setup(dst / d); (dst / d / "leftover.txt").write_text("stale\n")
                self.assertTrue(tooling.install_skill_copy(src, dst / d, f"owner-{d}"))
                self.assertFalse((dst / d / "leftover.txt").exists())
            (dst / "g").mkdir(); (dst / "g/SKILL.md").write_text("mine\n")
            self.assertFalse(tooling.install_skill_copy(src, dst / "g", "owner-g"))
            (dst / "c").mkdir(); (dst / "c/mine.txt").write_text("user\n")
            self.assertFalse(tooling.install_skill_copy(src, dst / "c", "owner-c"))
            (dst / "d").write_text("plain\n")
            self.assertFalse(tooling.install_skill_copy(src, dst / "d", "owner-d"))
            r = subprocess.run(["bash", "-c", f'. "{REPO_ROOT}/agent-tooling/lib-copies.sh" && test -n "$(compute_copy_hash "{src}")"'], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_sync_skill_surfaces_and_reporting(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); repo, home, rt = root / "r", root / "h", root / "t"
            (repo / "agent-tooling").mkdir(parents=True); (home / ".claude/skills").mkdir(parents=True); (home / ".agents/skills").mkdir(parents=True); rt.mkdir()
            for rel in ("skills/repo-both", "other-skills/alpha/claude-only", "other-skills/beta/codex-only"):
                p = repo / rel; p.mkdir(parents=True); (p / "SKILL.md").write_text(f"---\nname: {p.name}\ndescription: f\n---\n")
            mat = "| Skill | Source | Type | Claude | Codex | ~Tokens |\n|---|---|---|---|---|---|\n| `claude-only` | i | skill | Y | N | ~1 |\n| `codex-only` | i | skill | N | Y | ~1 |\n| `repo-both` | i | skill | Y | Y | ~1 |\n"
            mp = repo / "agent-tooling/skills-matrix.md"
            mp.write_text(mat + "| `repo-both` | dup | skill | Y | Y | ~1 |\n")
            rc, doc, _, _ = tooling.run_distribute(["--json"], repo_root=repo, home=home, tmpdir=rt)
            self.assertEqual((rc, doc["status"]), (2, "invalid"))
            mp.write_text(mat)
            rc, _, out, err = tooling.run_distribute(["--check"], repo_root=repo, home=home, tmpdir=rt)
            self.assertEqual((rc, err), (1, "")); self.assertIn("Skill surface check: drift", out)
            rc, _, out, _ = tooling.run_distribute([], repo_root=repo, home=home, tmpdir=rt)
            self.assertEqual(rc, 0); self.assertIn("Skill surface reconcile: reconciled", out)
            self.assertTrue((home / ".claude/skills/claude-only/SKILL.md").is_file() and not (home / ".agents/skills/claude-only").exists())
            (repo / "other-skills/alpha/repo-both").mkdir(parents=True); (repo / "other-skills/alpha/repo-both/SKILL.md").write_text("f\n")
            self.assertEqual((home / ".claude/skills/repo-both/.agent-scripts-copy").read_text().splitlines()[0], str(repo / "skills/repo-both"))
            mt = (home / ".claude/skills/repo-both/.agent-scripts-copy").stat().st_mtime_ns
            rc, doc, _, _ = tooling.run_distribute(["--json"], repo_root=repo, home=home, tmpdir=rt)
            self.assertEqual((rc, doc["changes"], (home / ".claude/skills/repo-both/.agent-scripts-copy").stat().st_mtime_ns), (0, [], mt))
            for rel in ("other-skills/alpha/ambig", "other-skills/beta/ambig", "other-skills/alpha/good"):
                (repo / rel).mkdir(parents=True); (repo / rel / "SKILL.md").write_text("ok\n")
            mp.write_text(mat + "| `ambig` | i | skill | Y | N | ~1 |\n| `ghost` | i | skill | N | Y | ~1 |\n| `good` | i | skill | Y | Y | ~1 |\n")
            rc, doc, _, _ = tooling.run_distribute(["--json"], repo_root=repo, home=home, tmpdir=rt)
            self.assertEqual(rc, 1); self.assertTrue((home / ".claude/skills/good/SKILL.md").is_file())
            self.assertTrue(any("ambig" in e for e in doc["errors"]) and any("ghost" in e for e in doc["errors"]))
            shutil.rmtree(home / ".agents/skills") if os.name != "nt" else tooling._rmtree(home / ".agents/skills")
            td2 = home / "sym"; td2.mkdir(); os.symlink(td2, home / ".agents/skills")
            rc, doc, _, _ = tooling.run_distribute(["--json"], repo_root=repo, home=home, tmpdir=rt)
            self.assertEqual(rc, 1); self.assertTrue(any("symlinked skill surface root" in e for e in doc["errors"]))
            (home / ".agents/skills").unlink(); (home / ".agents/skills").mkdir()
            (repo / "agent-tooling/manual-only-skills.txt").write_text("# comment\nclaude-only\n"); mp.write_text(mat)
            self.assertEqual(tooling.run_distribute(["--json"], repo_root=repo, home=home, tmpdir=rt)[0], 0)
            self.assertIn("disable-model-invocation: true", (home / ".claude/skills/claude-only/SKILL.md").read_text())
            self.assertIn("allow_implicit_invocation: false", (home / ".claude/skills/claude-only/agents/openai.yaml").read_text())
            self.assertNotIn("disable-model-invocation", (repo / "other-skills/alpha/claude-only/SKILL.md").read_text())
            self.assertEqual(tooling.run_distribute(["--check", "--json"], repo_root=repo, home=home, tmpdir=rt)[0], 0)
            (repo / "agent-tooling/manual-only-skills.txt").write_text("")
            self.assertEqual(tooling.run_distribute(["--json"], repo_root=repo, home=home, tmpdir=rt)[0], 0)
            self.assertFalse((home / ".claude/skills/claude-only/agents/openai.yaml").exists())

    def test_acquire_and_source_cache(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); repo, ups, home, rt = root / "repo", root / "upstreams", root / "home", root / "rt"
            _init_git(repo); (repo / "agent-tooling").mkdir()
            for rel, txt in (("skills/plain-skill/SKILL.md", "---\nname: plain-skill\ndescription: r\n---\n"),
                             ("other-skills/anthropics/pptx/SKILL.md", "stale\n"), ("other-skills/anthropics/ghost/SKILL.md", "old\n")):
                p = repo / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(txt)
            (home / ".claude/skills").mkdir(parents=True); (home / ".agents/skills").mkdir(parents=True); rt.mkdir()
            flat = ups / "anthropics/skills.git"; _init_git(flat)
            for s in ("docx", "pdf", "pptx"): (flat / "skills" / s).mkdir(parents=True); (flat / "skills" / s / "SKILL.md").write_text(f"---\nname: {s}\ndescription: up\n---\n")
            _git(flat, "add", "-A"); _git(flat, "commit", "-qm", "seed")
            nested = ups / "mattpocock/skills.git"; _init_git(nested)
            for rel in ("skills/group/deep-skill", "skills/plain-skill"): (nested / rel).mkdir(parents=True); (nested / rel / "SKILL.md").write_text("---\nname: x\ndescription: n\n---\n")
            _git(nested, "add", "-A"); _git(nested, "commit", "-qm", "seed")

            # Source cache reuse, remote switch, and corrupt recovery
            cache = tooling.source_cache_dir(home, "waza")
            self.assertTrue(tooling.refresh_cached_clone(cache, str(flat)))
            (cache / ".sentinel").write_text("ok")
            self.assertTrue(tooling.refresh_cached_clone(cache, str(flat)) and (cache / ".sentinel").exists())
            self.assertTrue(tooling.refresh_cached_clone(cache, str(nested)) and not (cache / ".sentinel").exists())
            tooling._rmtree(cache / ".git"); self.assertTrue(tooling.refresh_cached_clone(cache, str(flat)))

            # Well-known site (loose + archive)
            site = root / "site"; wk = site / ".well-known/agent-skills"
            (wk / "site-skill/references").mkdir(parents=True); (wk / "site-skill/scripts").mkdir(parents=True)
            (wk / "site-skill/SKILL.md").write_text("---\nname: site-skill\ndescription: w\n---\nSee [g](references/g.md) and `scripts/h.sh`.\n")
            (wk / "site-skill/references/g.md").write_text("guide\n"); (wk / "site-skill/scripts/h.sh").write_text("#!/bin/sh\necho hi\n")
            pack = root / "pack"; (pack / "scripts").mkdir(parents=True)
            (pack / "SKILL.md").write_text("---\nname: site-pack\ndescription: a\n---\n"); _exec(pack / "scripts/run.sh", "#!/bin/sh\necho run\n")
            with tarfile.open(wk / "site-pack.tar.gz", "w:gz") as tf:
                tf.add(pack / "SKILL.md", arcname="SKILL.md"); tf.add(pack / "scripts/run.sh", arcname="scripts/run.sh")
            (wk / "index.json").write_text(json.dumps({"skills": [
                {"name": "site-skill", "type": "skill-md", "url": "/.well-known/agent-skills/site-skill/SKILL.md", "digest": "sha256:" + hashlib.sha256((wk / "site-skill/SKILL.md").read_bytes()).hexdigest()},
                {"name": "site-pack", "type": "archive", "url": "/.well-known/agent-skills/site-pack.tar.gz", "digest": "sha256:" + hashlib.sha256((wk / "site-pack.tar.gz").read_bytes()).hexdigest()},
            ]}))

            # Use Git's native url.insteadOf config (zero bash wrapper forks!)
            gcfg = root / "gitconfig"
            gcfg.write_text(f'[url "{ups.as_posix()}/"]\n\tinsteadOf = https://github.com/\n', encoding="utf-8")
            env_acq = {**os.environ, "GIT_CONFIG_GLOBAL": str(gcfg), "GIT_CONFIG_NOSYSTEM": "1"}
            (repo / "agent-tooling/sources.json").write_text(json.dumps({"version": 2, "sources": [
                {"id": "anthropic-skills", "classification": "source-only", "repo": "anthropics/skills", "subroot": "skills", "staging": "anthropics", "discovery": "flat"},
                {"id": "matt-skills", "classification": "npx-only", "repo": "mattpocock/skills", "subroot": "skills", "staging": "matt", "discovery": "recursive"},
                {"id": "site-skills", "classification": "source-only", "wellKnown": site.resolve().as_uri(), "subroot": "", "staging": "site", "discovery": "flat"},
                {"id": "waza", "classification": "dual-plugin", "repo": "tw93/Waza", "plugin": {"name": "waza", "marketplaces": {"claude": "waza", "codex": "waza"}}},
            ]}))
            _git(repo, "add", "-A", env=env_acq); _git(repo, "commit", "-qm", "fixture", env=env_acq)

            shutil.rmtree(home / ".cache", ignore_errors=True)
            rc, doc, _, _ = tooling.run_acquire(["--check", "--json"], repo_root=repo, home=home, tmpdir=rt, env=env_acq)
            self.assertEqual((rc, doc["status"]), (1, "drift")); self.assertFalse((home / ".cache").exists())
            rc, doc, _, _ = tooling.run_acquire(["--json"], repo_root=repo, home=home, tmpdir=rt, env=env_acq)
            self.assertEqual((rc, doc["status"]), (0, "reconciled"))
            self.assertTrue((repo / "other-skills/anthropics/docx/SKILL.md").is_file() and (repo / "other-skills/matt/deep-skill/SKILL.md").is_file())
            self.assertFalse((repo / "other-skills/matt/plain-skill").exists() or (repo / "other-skills/anthropics/ghost").exists())
            self.assertTrue((repo / "other-skills/site/site-skill/references/g.md").is_file() and (repo / "other-skills/site/site-pack/scripts/run.sh").is_file())
            sj = repo / "other-skills/anthropics/.source.json"; d = json.loads(sj.read_text()); d["syncedAt"] = "2000-01-01T00:00:00Z"; sj.write_text(json.dumps(d))
            rc, doc, _, _ = tooling.run_acquire(["--json"], repo_root=repo, home=home, tmpdir=rt, env=env_acq)
            self.assertEqual((rc, doc["changes"], json.loads(sj.read_text())["syncedAt"]), (0, [], "2000-01-01T00:00:00Z"))
            orig = (wk / "site-skill/SKILL.md").read_bytes(); (wk / "site-skill/SKILL.md").write_bytes(orig + b"tampered\n")
            rc, doc, _, _ = tooling.run_acquire(["--json"], repo_root=repo, home=home, tmpdir=rt, env=env_acq)
            self.assertEqual(rc, 1); self.assertTrue(any("digest mismatch" in e for e in doc["errors"]))
            (wk / "site-skill/SKILL.md").write_bytes(orig)
            sib = root / "sibling"; sib.mkdir(); (sib / "SKILL.md").write_text("local\n"); (sib / "sentinel.txt").write_text("private\n")
            evil = ups / "evil/skills.git"; _init_git(evil); (evil / "skills/good").mkdir(parents=True); (evil / "skills/good/SKILL.md").write_text("g\n")
            os.symlink(sib, evil / "skills/evil", target_is_directory=True); _git(evil, "add", "-A"); _git(evil, "commit", "-qm", "seed")
            (repo / "other-skills/evil/old").mkdir(parents=True); (repo / "other-skills/evil/old/SKILL.md").write_text("old\n")
            srcs = repo / "agent-tooling/sources.json"; full = srcs.read_text()
            srcs.write_text(json.dumps({"version": 2, "sources": [{"id": "evil-src", "classification": "source-only", "repo": "evil/skills", "subroot": "skills", "staging": "evil", "discovery": "flat"}]}))
            rc, doc, _, _ = tooling.run_acquire(["--json"], repo_root=repo, home=home, tmpdir=rt, env=env_acq)
            self.assertEqual((rc, [s["result"] for s in doc["sources"]]), (1, ["failed"])); self.assertTrue(any("leaves the clone" in e for e in doc["errors"]))
            self.assertEqual(sorted(p.name for p in (repo / "other-skills/evil").iterdir()), ["old"])
            nogit = root / "nogit"; (nogit / "agent-tooling").mkdir(parents=True); shutil.copy2(srcs, nogit / "agent-tooling/sources.json")
            rc, doc, _, _ = tooling.run_acquire(["--json"], repo_root=nogit, home=home, tmpdir=rt, env=env_acq)
            self.assertEqual((rc, doc["sources"]), (1, [])); self.assertTrue(any("cannot list tracked mirror" in e for e in doc["errors"]))
            self.assertFalse((nogit / "other-skills").exists())
            emp = root / "emp"; _init_git(emp); (emp / "agent-tooling").mkdir()  # an empty listing is a valid inventory
            (emp / "agent-tooling/sources.json").write_text(json.dumps({"version": 2, "sources": [x for x in json.loads(full)["sources"] if x["id"] == "site-skills"]}))
            rc, doc, _, _ = tooling.run_acquire(["--check", "--json"], repo_root=emp, home=home, tmpdir=rt, env=env_acq)
            self.assertEqual((rc, doc["status"], doc["errors"]), (1, "drift", []))
            srcs.write_text(full)
            bad = ups / "bad/names.git"; _init_git(bad); (bad / "skills/a--b").mkdir(parents=True); (bad / "skills/a--b/SKILL.md").write_text("x\n")
            _git(bad, "add", "-A"); _git(bad, "commit", "-qm", "seed")
            (repo / "other-skills/bad/keep").mkdir(parents=True); (repo / "other-skills/bad/keep/SKILL.md").write_text("keep\n")
            srcs.write_text(json.dumps({"version": 2, "sources": [{"id": "bad-src", "classification": "source-only", "repo": "bad/names", "subroot": "skills", "staging": "bad", "discovery": "flat"}]}))
            rc, doc, _, _ = tooling.run_acquire(["--json"], repo_root=repo, home=home, tmpdir=rt, env=env_acq)
            self.assertEqual((rc, doc["status"], [s["result"] for s in doc["sources"]]), (1, "failed", ["failed"]))
            self.assertTrue((repo / "other-skills/bad/keep/SKILL.md").is_file()); self.assertFalse((repo / "other-skills/bad/.source.json").exists())
            srcs.write_text(full); anth = (repo / "other-skills/anthropics/.source.json").read_text()
            (repo / ".gitignore").write_text("# anthropic-skills start\n# anthropic-skills start\nx\n# anthropic-skills end\n")
            rc, doc, _, _ = tooling.run_acquire(["--json"], repo_root=repo, home=home, tmpdir=rt, env=env_acq)
            self.assertEqual((rc, doc["status"]), (1, "failed")); self.assertTrue(any(".gitignore" in e for e in doc["errors"]))
            self.assertEqual(next(s["result"] for s in doc["sources"] if s["id"] == "anthropic-skills"), "failed")
            self.assertEqual((repo / "other-skills/anthropics/.source.json").read_text(), anth)

    def test_check_privacy_staged_and_merge(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); repo = root / "repo"; own = "me@own" + "dev.io"
            env = {k: v for k, v in os.environ.items() if k not in ("GIT_CONFIG_COUNT", "GIT_CONFIG_PARAMETERS")}
            env.update({"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": own, "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": own})
            _init_git(repo, env=env); _git(repo, "config", "user.email", own, env=env)
            cgl, lgl = root / "cgl", root / "lgl"
            _exec(cgl, "#!/bin/sh\ncat >/dev/null\n"); _exec(lgl, "#!/bin/sh\ncat >/dev/null; echo leak; exit 1\n")
            lp, lm = "/" + "Users" + "/alice/notes", "alice@acme" + "corp.io"
            def add(n, t): p = repo / n; p.parent.mkdir(parents=True, exist_ok=True); open(p, "a").write(t + "\n"); _git(repo, "add", n, env=env)
            add("clean.txt", "plain"); self.assertEqual(tooling.run_check_privacy(["--staged"], cwd=repo, gitleaks=str(cgl))[0], 0); _git(repo, "commit", "-q", "-m", "init", env=env)
            add("legacy.txt", f"old {lp}"); self.assertEqual(tooling.run_check_privacy(["--staged"], cwd=repo, gitleaks=str(cgl))[0], 1); _git(repo, "commit", "-q", "-m", "l", env=env)
            add("legacy.txt", "clean"); self.assertEqual(tooling.run_check_privacy(["--staged"], cwd=repo, gitleaks=str(cgl))[0], 0); _git(repo, "commit", "-q", "-m", "l2", env=env)
            add("vendor/deep/x.md", lp); self.assertEqual(tooling.run_check_privacy(["--staged"], cwd=repo, gitleaks=str(cgl))[0], 1)
            (repo / ".privacy-allow").write_bytes(b"vendor/**\r\n"); _git(repo, "add", ".privacy-allow", env=env)
            self.assertEqual(tooling.run_check_privacy(["--staged"], cwd=repo, gitleaks=str(cgl))[0], 0); _git(repo, "commit", "-q", "-m", "a", env=env)
            _git(repo, "checkout", "-q", "-b", "side", env=env); add("side.txt", f"up {lm}"); _git(repo, "commit", "-q", "-m", "s", env=env)
            _git(repo, "checkout", "-q", "main", env=env); add("main.txt", "m"); _git(repo, "commit", "-q", "-m", "m", env=env)
            _git(repo, "merge", "-q", "--no-commit", "--no-ff", "side", env=env)
            self.assertEqual(tooling.run_check_privacy(["--staged"], cwd=repo, gitleaks=str(cgl))[0], 0)
            add("main.txt", f"res {lp}"); self.assertEqual(tooling.run_check_privacy(["--staged"], cwd=repo, gitleaks=str(cgl))[0], 1); _git(repo, "merge", "--abort", env=env)
            add("s.txt", "tok"); self.assertEqual(tooling.run_check_privacy(["--staged"], cwd=repo, gitleaks=str(lgl))[0], 1)
            _git(repo, "reset", "-q", env=env); (repo / "s.txt").unlink()
            ugl = root / "ugl"; _exec(ugl, f'#!/bin/sh\ncat > "{(root / "gl.in").as_posix()}"\n')
            (repo / "u.txt").write_bytes("alpha\u2028omega-tail\n".encode()); _git(repo, "add", "u.txt", env=env)
            self.assertEqual(tooling.run_check_privacy(["--staged"], cwd=repo, gitleaks=str(ugl))[0], 0)
            self.assertIn("alpha\u2028omega-tail", (root / "gl.in").read_bytes().decode())
            (repo / "u.txt").write_bytes(f"alpha\u2028{lp}\n".encode()); _git(repo, "add", "u.txt", env=env)
            self.assertEqual(tooling.run_check_privacy(["--staged"], cwd=repo, gitleaks=str(ugl))[0], 1)
            _git(repo, "reset", "-q", env=env); (repo / "u.txt").unlink(); add("s.txt", "tok")
            rc, _, err = tooling.run_check_privacy(["--staged"], cwd=repo, gitleaks=str(root / "no-gl"))
            self.assertEqual(rc, 0); self.assertIn("gitleaks not found", err)

    def test_check_privacy_hooks_and_messages(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); repo = root / "repo"; own = "me@own" + "dev.io"
            env = {k: v for k, v in os.environ.items() if k not in ("GIT_CONFIG_COUNT", "GIT_CONFIG_PARAMETERS")}
            env.update({"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": own, "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": own})
            _init_git(repo, env=env); _git(repo, "config", "user.email", own, env=env)
            cgl = root / "cgl"; _exec(cgl, "#!/bin/sh\ncat >/dev/null\n")
            lp = "/" + "Users" + "/alice/notes"
            msg = root / "msg"; msg.write_text(f"fix: x\n\n# {lp}\n# ------------------------ >8 ------------------------\n+{lp}\n")
            self.assertEqual(tooling.run_check_privacy(["--message", str(msg)], cwd=repo, gitleaks=str(cgl))[0], 0)
            msg.write_text(f"fix: x\n\nseen {lp}\n"); self.assertEqual(tooling.run_check_privacy(["--message", str(msg)], cwd=repo, gitleaks=str(cgl))[0], 1)
            sgl = root / "sgl"; _exec(sgl, f'#!/bin/sh\ncat > "{(root / "gl.in").as_posix()}"\n')
            for tail in (f"# {lp}", "# ------------------------ >8 ------------------------"):
                msg.write_bytes(f"subject\u2028{tail}\r\nnext {lp}\n".encode())  # a mid-line separator is not a line start
                self.assertEqual(tooling.run_check_privacy(["--message", str(msg)], cwd=repo, gitleaks=str(sgl))[0], 1, tail)
                self.assertIn(f"subject\u2028{tail}", (root / "gl.in").read_bytes().decode())
                self.assertIn(f"next {lp}", (root / "gl.in").read_bytes().decode())
            _git(repo, "config", "core.hooksPath", str(REPO_ROOT / "hooks"), env=env)
            _exec(repo / ".git/hooks/pre-commit", f'#!/bin/sh\ntouch "{root}/ran"\n')
            (repo / "d.txt").write_text("fine\n"); _git(repo, "add", "d.txt", env=env)
            _git(repo, "commit", "-q", "-m", "feat: d", env={**env, "GITLEAKS": str(cgl)}); self.assertTrue((root / "ran").exists())
            (repo / "e.txt").write_text(lp + "\n"); _git(repo, "add", "e.txt", env=env)
            self.assertNotEqual(subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "feat: e"], env={**env, "GITLEAKS": str(cgl)}, capture_output=True).returncode, 0)

    def test_upstream_overlay_policy_and_skill_index(self):
        self.assertEqual(tooling.run_policy([str(REPO_ROOT)])[0], 0)
        self.assertEqual(tooling.run_skill_index(["--check"], repo_root=REPO_ROOT)[0], 0)
        self.assertEqual(len(json.loads((REPO_ROOT / "agent-tooling/skill-authors.json").read_text())["skills"]), 112)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); up, loc = root / "up", root / "loc"; _init_git(up)
            (up / "scripts").mkdir(); (up / "shared.txt").write_text("up\n"); (up / "scripts/tool").write_text("t\n")
            _git(up, "add", "."); _git(up, "commit", "-qm", "init")
            subprocess.run(["git", "clone", "-q", str(up), str(loc)], check=True)
            _git(loc, "config", "user.email", "tests@example.com"); _git(loc, "config", "user.name", "t")
            (loc / "agent-tooling").mkdir(); (loc / "shared.txt").write_text("local\n"); (loc / "local.txt").write_text("only\n")
            _git(loc, "rm", "-q", "scripts/tool"); _git(loc, "add", "."); _git(loc, "commit", "-qm", "local")
            rc, out, err = tooling.run_overlay([], repo_root=loc, upstream_url=str(up))
            self.assertEqual(rc, 0, err); self.assertIn("Restored 1 missing", out); self.assertEqual((loc / "shared.txt").read_text(), "local\n")
            (loc / "scripts/tool").unlink(); self.assertEqual(tooling.run_overlay(["--check"], repo_root=loc, upstream_url=str(up))[0], 1)
            m = loc / "agent-tooling/upstream-overlay.json"; d = json.loads(m.read_text()); d["excluded"] = ["scripts/tool"]; m.write_text(json.dumps(d))
            self.assertEqual(tooling.run_overlay(["--check"], repo_root=loc, upstream_url=str(up))[0], 0)
            up2, loc2 = root / "up2", root / "loc2"; _init_git(up2)
            (up2 / "keep.txt").write_text("k\n"); (up2 / "ign.txt").write_text("i\n"); (up2 / ".gitattributes").write_text("ign.txt export-ignore\n")
            _git(up2, "add", "."); _git(up2, "commit", "-qm", "init")
            subprocess.run(["git", "clone", "-q", str(up2), str(loc2)], check=True)
            _git(loc2, "config", "user.email", "tests@example.com"); _git(loc2, "config", "user.name", "t"); _git(loc2, "rm", "-q", "ign.txt"); _git(loc2, "commit", "-qm", "drop")
            rc, _, err = tooling.run_overlay([], repo_root=loc2, upstream_url=str(up2))
            self.assertEqual(rc, 1); self.assertIn("not restored", err); self.assertIn("ign.txt", err)
            # Policy revival rejection
            fix = root / "pol"; shutil.copytree(REPO_ROOT / "agent-tooling", fix / "agent-tooling")
            (fix / "scripts").mkdir(); shutil.copy2(REPO_ROOT / "scripts/sync-skills", fix / "scripts/sync-skills")
            for s in json.loads((fix / "agent-tooling/sources.json").read_text())["sources"]:
                if "staging" in s: (fix / "other-skills" / s["staging"]).mkdir(parents=True, exist_ok=True)
            self.assertEqual(tooling.run_policy([str(fix)])[0], 0)
            (fix / "agent-tooling/distribution-topology/adapters").mkdir()
            (fix / "agent-tooling/distribution-topology/topology.sh").write_text("#!/bin/sh\n")
            (fix / "agent-tooling/skill-topology.json").write_text("{}")
            (fix / "agent-tooling/update-repo-skills.sh").write_text("#!/bin/sh\n")
            open(fix / "agent-tooling/update-skill-topology.sh", "a").write("codex plugin marketplace upgrade x\n")
            (fix / "scripts/sync-skills").write_text("CLAUDE_ROOT=x\nln -sfn a b\n")
            rc, _, err = tooling.run_policy([str(fix)])
            self.assertEqual(rc, 1)
            for n in ("retired topology module", "retired private-adapter", "retired topology manifest", "unexpected public updater", "acquire must not run native plugin", "retired stub"):
                self.assertIn(n, err)

    def test_plugins_and_codex_repair(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); sdir, bdir, st, home = root / "s", root / "b", root / "st", root / "h"
            for d in (sdir, bdir, st, home): d.mkdir()
            (sdir / "sources.json").write_text(json.dumps({"version": 2, "sources": [
                {"id": "waza", "classification": "dual-plugin", "repo": "tw93/Waza", "plugin": {"name": "waza", "marketplaces": {"claude": "waza", "codex": "waza"}}},
                {"id": "big", "classification": "dual-plugin", "repo": "ex/big", "plugin": {"name": "big", "marketplaces": {"claude": "ex", "codex": "big-mp"}, "codexUpgrade": "manual"}},
                {"id": "gone", "classification": "dual-plugin", "repo": "ex/gone", "plugin": {"name": "gone", "marketplaces": {"claude": "gone-mp"}}},
            ]}))
            log = st / "calls.log"
            _exec(bdir / "claude", f'#!/usr/bin/env bash\necho "claude $*" >> "{log}"\ncase "$*" in "plugin list --json") echo \'[{{"id":"waza@waza"}},{{"id":"big@ex"}}]\';; "plugin marketplace update ex") echo boom >&2; exit 1;; esac\n')
            _exec(bdir / "codex", f'#!/usr/bin/env bash\necho "codex $*" >> "{log}"\ncase "$*" in "plugin marketplace list --json") echo \'{{"marketplaces":[{{"name":"waza"}}]}}\';; "plugin list --json -c features.remote_plugin=false") echo \'{{"installed":[{{"pluginId":"waza@waza","installed":true}}]}}\';; esac\n')
            env_pl = {**os.environ, "PATH": _link_bash(bdir), "HOME": str(home), "CODEX_HOME": str(home / ".codex")}
            hooks = home / ".claude/hooks"; hooks.mkdir(parents=True); (hooks / "lib.sh").write_text(f': > "{(st / "lib-loaded").as_posix()}"\n', newline="\n")
            (hooks / "eli5-lean.sh").write_text('d=${BASH_SOURCE[0]%/*}; [[ $d == "${BASH_SOURCE[0]}" ]] && d=.\nsource "$d/lib.sh"\n', newline="\n")
            env_hk = {**env_pl, "PATH": env_pl["PATH"] + (os.pathsep + os.path.dirname(shutil.which("bash")) if os.name == "nt" else "")}  # _link_bash links no bash on Windows
            self.assertEqual(tooling.run_update_plugins(script_dir=sdir, home=home, env=env_hk), 0)
            self.assertTrue((st / "lib-loaded").exists())  # a backslash path would look for ./lib.sh on Windows
            calls = log.read_text().splitlines()
            self.assertIn("claude plugin update waza@waza", calls); self.assertNotIn("claude plugin update big@ex", calls)
            self.assertIn("claude plugin marketplace update waza", calls)
            self.assertNotIn("claude plugin marketplace update gone-mp", calls); self.assertNotIn("claude plugin update gone@gone-mp", calls)
            self.assertIn("codex plugin marketplace upgrade waza", calls); self.assertNotIn("codex plugin marketplace upgrade big-mp", calls)
            # Entries without an "id" mean an unknown format: warn, do not report every plugin as uninstalled.
            _exec(bdir / "claude", f'#!/usr/bin/env bash\necho "claude $*" >> "{log}"\necho \'[{{"name":"waza@waza"}}]\'\n'); log.write_text("")
            err = io.StringIO()
            with contextlib.redirect_stderr(err): self.assertEqual(tooling.run_update_plugins(script_dir=sdir, home=home, env=env_hk), 0)
            self.assertIn("Claude plugin inventory has an unexpected format", err.getvalue()); self.assertNotIn("claude plugin marketplace update", log.read_text())
            hk = home / ".codex/plugins/cache/nowledge-community/nowledge-mem/9.9.9/hooks/nmem-context.py"; hk.parent.mkdir(parents=True)
            hk.write_text('import os\nPROMPT_ROUTING_GUIDANCE="p"\ndef _write_hook_response(e,t): pass\ndef main(p):\n    event_name=p["e"]\n    resume_context = ""\n    if event_name == "UserPromptSubmit":\n        guidance = PROMPT_ROUTING_GUIDANCE\n    elif event_name == "SubagentStart":\n        guidance = "s"\n')
            self.assertEqual(tooling.run_nowledge_lean(["--codex-only"], home=home, env={**env_pl, "NOWLEDGE_LEAN_CODEX": "1"}), 0)
            once = hk.read_text(); self.assertIn(tooling.NMEM_MARKER, once)
            self.assertEqual(tooling.run_nowledge_lean(["--codex-only"], home=home, env={**env_pl, "NOWLEDGE_LEAN_CODEX": "1"}), 0)
            self.assertEqual(hk.read_text(), once)
            for pr in (home / ".gemini/config/plugins/ponytail", home / ".pi/agent/git/github.com/DietrichGebert/ponytail"):
                for sk in tooling.PONYTAIL_SKILLS: (pr / "skills" / sk).mkdir(parents=True); (pr / "skills" / sk / "SKILL.md").write_text(f"---\nname: {sk}\ndescription: f\n---\nb\n")
            self.assertEqual((tooling.run_ponytail_lean(home=home), tooling.run_ponytail_lean(home=home)), (0, 0))
            log.write_text(""); self.assertEqual(tooling.run_repair_codex([], script_dir=sdir, env=env_pl), 1); self.assertNotIn("marketplace add", log.read_text())

    def test_update_agents_windows_and_relink(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); ab, ah, np = root / "ab", root / "ah", root / "npm"
            (ah / ".local/bin").mkdir(parents=True); (np / "lib/node_modules/@openai/codex/bin").mkdir(parents=True)
            _exec(np / "lib/node_modules/@openai/codex/bin/codex.js", "#!/usr/bin/env bash\necho 'codex-cli 1.0.0'\n")
            clog, cllog = root / "curl.log", root / "claude.log"
            _exec(ab / "uname", "#!/usr/bin/env bash\necho MINGW64_NT-10.0\n")
            _exec(ab / "curl", f'#!/usr/bin/env bash\necho "$*" >> "{clog}"; exit 98\n')
            for fn in ("claude", "claude.exe"): _exec(ah / ".local/bin" / fn, f'#!/usr/bin/env bash\necho "claude $*" >> "{cllog}"\n')
            _exec(ab / "npm", f'#!/usr/bin/env bash\ncase "$*" in "prefix -g") echo "{np}";; "view @openai/codex version") echo 1.0.0;; *) exit 99;; esac\n')
            self.assertEqual(tooling.run_update_agents(env={**os.environ, "PATH": os.pathsep.join([_link_bash(ab), str(np / "bin")]), "HOME": str(ah), "CODEX_HOME": str(ah / ".codex")}), 0)
            self.assertIn("claude update", cllog.read_text()); self.assertFalse(clog.exists()); self.assertTrue((np / "bin/codex").is_symlink())

    def test_run_starts_cmd_exe_by_a_backslash_path(self):
        # A child process fakes MSYS2 python3 (os.name "nt", paths with "/"): the patches would break parallel tests.
        # sys.executable stands in for cmd.exe: _run wants a real absolute file.
        code = """
import os, sys, types
from unittest import mock
sys.path.insert(0, sys.argv[1]); import tooling
fake = types.SimpleNamespace(name="nt", path=os.path, environ=os.environ, pathsep=os.pathsep)
with mock.patch.object(tooling, "os", fake), mock.patch.object(tooling, "_which", lambda *a, **k: sys.executable), mock.patch.object(tooling.subprocess, "run") as run:
    tooling._run([sys.argv[2], "--version"])
print(run.call_args.args[0][0])
"""
        with tempfile.TemporaryDirectory() as td:
            script = Path(td) / "tool.CMD"; script.write_text("@echo off\n")
            r = subprocess.run([sys.executable, "-B", "-c", code, str(REPO_ROOT / "agent-tooling"), str(script)], capture_output=True, text=True)
            self.assertEqual((r.stdout.strip(), r.stderr), (sys.executable.replace("/", "\\"), ""))

    def test_shell_orchestrators_and_no_node(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); home = root / "home"; (home / "Projects").mkdir(parents=True)
            sdir, ulog = root / "all/agent-tooling", root / "u.log"; sdir.mkdir(parents=True)
            shutil.copy2(REPO_ROOT / "agent-tooling/update-all.sh", sdir / "update-all.sh")
            steps = ["update-agents.sh", "update-plugins.sh", "update-skill-topology.sh", "generate-skills-matrix.sh", "sync-skill-surfaces.sh"]
            for st in steps: _exec(sdir / st, f'#!/usr/bin/env bash\necho "{st}" >> "{ulog}"\n{"exit 9" if st == "update-plugins.sh" else "exit 0"}\n')
            ldir, glog, llog, gbin = root / "loc/agent-tooling", root / "g.log", root / "l.log", root / "gbin"; ldir.mkdir(parents=True)
            shutil.copy2(REPO_ROOT / "agent-tooling/update-local.sh", ldir / "update-local.sh")
            for st in ("update-agents.sh", "update-plugins.sh", "sync-skill-surfaces.sh"): _exec(ldir / st, f'#!/usr/bin/env bash\necho "{st}" >> "{llog}"\n')
            _exec(gbin / "git", f'#!/usr/bin/env bash\necho "$*" >> "{glog}"\n')
            vbin = root / "vbin"; vbin.mkdir()
            for t in ("bash", "git"):
                if p := shutil.which(t):
                    ext = Path(p).suffix
                    os.symlink(p, vbin / f"{t}{ext}")
            # python3 stub: passes only the PyYAML probe, so the runner can never start inside this test.
            dep = {}
            for case, stubbed in (("pyyaml", "python3"), ("node", "node")):
                d = root / f"dep-{case}"; d.mkdir()
                p = shutil.which("bash"); os.symlink(p, d / f"bash{Path(p).suffix}")
                for t in ("git", "npm", "jq"): _exec(d / t, "#!/bin/sh\nexit 0\n")
                _exec(d / "python3", '#!/bin/sh\n[ "$1" = -c ] && exit 0\necho runner-started >&2; exit 1\n' if case == "node" else "#!/bin/sh\nexit 1\n")
                _exec(d / "node", f"#!/bin/sh\nexit {1 if case == 'node' else 0}\n")
                dep[case] = {"PATH": str(d)}
            nn = root / "no-node"; _exec(nn / "node", "#!/bin/sh\necho node-forbidden >&2; exit 99\n")
            nn_env = {**os.environ, "PATH": f"{nn}{os.pathsep}{os.environ['PATH']}"}
            jobs = [
                (["bash", str(sdir / "update-all.sh"), "--no-ship"], {**os.environ, "HOME": str(home)}),
                (["bash", str(ldir / "update-local.sh")], {**os.environ, "HOME": str(home), "PATH": f"{gbin}{os.pathsep}{os.environ['PATH']}"}),
                (["bash", str(REPO_ROOT / "agent-tooling/verify.sh")], {"PATH": str(vbin)}),
                (["bash", str(REPO_ROOT / "agent-tooling/verify.sh")], dep["pyyaml"]),
                (["bash", str(REPO_ROOT / "agent-tooling/verify.sh")], dep["node"]),
                (["bash", str(REPO_ROOT / "agent-tooling/update-skill-topology.sh"), "--help"], nn_env),
                (["bash", str(REPO_ROOT / "agent-tooling/sync-skill-surfaces.sh"), "--help"], nn_env),
                (["bash", str(REPO_ROOT / "agent-tooling/test-skill-topology-policy")], nn_env),
            ]
            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
                res = list(ex.map(lambda j: subprocess.run(j[0], env=j[1], capture_output=True, text=True, encoding="utf-8", errors="replace"), jobs))
            self.assertEqual(res[0].returncode, 0, res[0].stderr); self.assertEqual(ulog.read_text().splitlines(), steps)
            self.assertEqual(res[1].returncode, 0, res[1].stderr); self.assertEqual(len(glog.read_text().splitlines()), 1)
            self.assertNotEqual(res[2].returncode, 0); self.assertIn("required tool not found: python3", res[2].stderr)
            self.assertNotEqual(res[3].returncode, 0); self.assertIn("required Python package not found: PyYAML", res[3].stderr)
            self.assertNotEqual(res[4].returncode, 0); self.assertIn("Node.js 22.18 or newer is required", res[4].stderr)
            for r in res[2:5]: self.assertNotIn("runner-started", r.stderr)
            for r in res[5:]: self.assertEqual(r.returncode, 0, r.stderr)

    def test_manual_only_refuses_links(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); repo, home, rt, ext = root / "r", root / "h", root / "t", root / "ext"
            (repo / "agent-tooling").mkdir(parents=True); rt.mkdir(); ext.mkdir()
            for d in (".claude/skills", ".agents/skills"): (home / d).mkdir(parents=True)
            (repo / "agent-tooling/skills-matrix.md").write_text("| Skill | Source | Type | Claude | Codex | ~Tokens |\n|---|---|---|---|---|---|\n| `m` | i | skill | Y | N | ~1 |\n")
            (repo / "agent-tooling/manual-only-skills.txt").write_text("m\n")
            sk = repo / "skills/m"; sk.mkdir(parents=True)
            md = ext / "SKILL.md"; md.write_text("---\nname: m\ndescription: d\n---\n"); (ext / "agents").mkdir()
            for link in ("agents", "SKILL.md"):
                tooling._rmtree(sk); sk.mkdir()
                if link == "agents": (sk / "SKILL.md").write_text("---\nname: m\ndescription: d\n---\n"); os.symlink(ext / "agents", sk / "agents")
                else: os.symlink(md, sk / "SKILL.md")
                before = tooling.hash_copy_dir(ext) + md.read_text()
                for args in (["--check", "--json"], ["--json"]):
                    rc, doc, _, _ = tooling.run_distribute(args, repo_root=repo, home=home, tmpdir=rt)
                    self.assertEqual(rc, 1); self.assertTrue(any("symlink" in e for e in doc["errors"]), doc["errors"])
                    self.assertEqual(tooling.hash_copy_dir(ext) + md.read_text(), before); self.assertFalse((ext / "agents/openai.yaml").exists())

    def test_repair_codex_fix_inventory_states(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); sdir, bdir = root / "s", root / "b"; sdir.mkdir()
            (sdir / "sources.json").write_text(json.dumps({"version": 2, "sources": [
                {"id": "waza", "classification": "dual-plugin", "repo": "tw93/Waza", "plugin": {"name": "waza", "marketplaces": {"claude": "waza", "codex": "waza"}}}]}))
            _exec(bdir / "codex", '#!/usr/bin/env bash\necho "codex $*" >> "$MK/log"\nhas() { [ "$CASE" = present ] || [ "$CASE" = warn ] || [ -e "$MK/$1" ]; }\n'
                  'case "$*" in\n"plugin marketplace list --json")\n'
                  '  case $CASE in timeout) PATH=$REAL_PATH exec sleep 5;; malformed) echo \'{"marketplaces":\'; exit 0;; warn) echo "warning: stale cache" >&2;;\n'
                  '    badrow) echo \'{"marketplaces":[{}]}\'; exit 0;; badrecheck) [ -e "$MK/added" ] && { echo \'{"marketplaces":[{"name":5}]}\'; exit 0; };; esac\n'
                  '  if has added; then echo \'{"marketplaces":[{"name":"waza"}]}\'; else echo \'{"marketplaces":[]}\'; fi;;\n'
                  '"plugin list --json -c features.remote_plugin=false")\n'
                  '  if has padded; then echo \'{"installed":[{"pluginId":"waza@waza","installed":true}]}\'; else echo \'{"installed":[]}\'; fi;;\n'
                  '"plugin marketplace add "*) : > "$MK/added";;\n"plugin add "*) : > "$MK/padded";;\nesac\n')
            path = _link_bash(bdir)
            for case, want_rc, mutates in (("present", 0, False), ("warn", 0, False), ("absent", 0, True), ("timeout", 1, False), ("malformed", 1, False), ("badrow", 1, False), ("badrecheck", 1, True)):
                mk = root / case; mk.mkdir(); (mk / "log").write_text("")
                rc = tooling.run_repair_codex(["--fix"], script_dir=sdir, env={**os.environ, "PATH": path, "REAL_PATH": os.environ["PATH"], "CASE": case, "MK": str(mk)}, timeout=1 if case == "timeout" else 30)  # 1 s is too short under parallel load
                calls = (mk / "log").read_text()
                self.assertEqual(rc, want_rc, f"{case}: {calls}")
                self.assertEqual(any(w in calls for w in ("remove", " add ")), mutates, f"{case}: {calls}")
            self.assertIn("codex plugin marketplace add tw93/Waza", (root / "absent/log").read_text())
            self.assertNotIn("codex plugin add", (root / "badrecheck/log").read_text())  # no change after an unreadable recheck

    def test_update_all_default_ship(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); home, repo, gbin = root / "home", root / "ship", root / "gbin"; (home / "Projects").mkdir(parents=True)
            sdir, ulog, glog = repo / "agent-tooling", root / "u.log", root / "g.log"
            sdir.mkdir(parents=True); shutil.copy2(REPO_ROOT / "agent-tooling/update-all.sh", sdir / "update-all.sh")
            steps = ["update-agents.sh", "update-plugins.sh", "update-skill-topology.sh", "generate-skills-matrix.sh", "sync-skill-surfaces.sh"]
            for st in steps: _exec(sdir / st, f'#!/usr/bin/env bash\necho "{st}" >> "{ulog}"\n')
            _exec(sdir / "verify.sh", f'#!/usr/bin/env bash\necho verify >> "{ulog}"\nexit "${{VERIFY_RC:-0}}"\n')
            (repo / "CHANGELOG.md").write_text("# Changelog\n\n## Unreleased\n\n- Existing entry.\n")
            (repo / "other-skills/test").mkdir(parents=True); (repo / "other-skills/test/.source.json").write_text('{"repo": "example/test", "commit": "abcdef1234567890"}\n')
            # Stateful git stub: a pull makes the tree dirty with a refreshed .source.json until the commit.
            _exec(gbin / "git", f'#!/usr/bin/env bash\nM="{root}"\n[ "$1" = -C ] && shift 2\necho "$*" >> "{glog}"\ncase "$1" in\n'
                  'rev-parse) [ "$2" = --is-inside-work-tree ] && echo true;;\n'
                  'status) if [ "$2" = --porcelain ]; then if [ "${GIT_DIRTY:-0}" = 1 ]; then echo " M user-change"; elif [ -e "$M/pulled" ] && [ ! -e "$M/committed" ]; then echo " M other-skills/test/.source.json"; fi; else echo "## main...origin/main"; fi;;\n'
                  'pull) touch "$M/pulled";;\n'
                  'diff) if [ "$2" = --name-only ]; then echo other-skills/test/.source.json; elif [ "$2 $3" = "--cached --quiet" ]; then [ ! -e "$M/added" ]; fi;;\n'
                  'add) touch "$M/added";;\ncommit) [ "$3" = "chore: refresh staged skills" ] && touch "$M/committed";;\npush) [ -e "$M/committed" ];;\n*) exit 97;;\nesac\n')
            def run(**extra):
                for f in (ulog, glog, root / "pulled", root / "added", root / "committed"): f.unlink(missing_ok=True)
                env = {**os.environ, "HOME": str(home), "PATH": f"{gbin}{os.pathsep}{os.environ['PATH']}", **extra}
                r = subprocess.run(["bash", str(sdir / "update-all.sh")], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
                return r, (ulog.read_text().splitlines() if ulog.exists() else []), (glog.read_text().splitlines() if glog.exists() else [])
            r, ups, gits = run(GIT_DIRTY="1")
            self.assertEqual((r.returncode, ups), (1, [])); self.assertIn("ship requires a clean worktree", r.stderr)
            r, ups, gits = run(VERIFY_RC="1")
            self.assertEqual((r.returncode, ups), (1, steps + ["verify"])); self.assertIn("verification failed", r.stderr)
            self.assertFalse([g for g in gits if g.startswith(("commit", "push"))]); self.assertNotIn("abcdef1", (repo / "CHANGELOG.md").read_text())
            r, ups, gits = run()
            self.assertEqual((r.returncode, ups), (0, steps + ["verify"]), r.stderr)
            self.assertIn("pull --ff-only", gits); self.assertIn("commit -m chore: refresh staged skills", gits); self.assertIn("push", gits)
            self.assertIn("test abcdef1", (repo / "CHANGELOG.md").read_text()); self.assertIn("## main...origin/main", r.stdout)

    def test_fixture_git_isolation(self):
        """Review r2 item 3: inherited repo selectors and the overlay manifest override never reach fixtures."""
        with tempfile.TemporaryDirectory() as td:
            sen = Path(td); man = sen / "manifest.json"; man.write_text('{"commit": "keep"}\n')
            env = {**os.environ, "GIT_DIR": str(sen / "gitdir"), "GIT_INDEX_FILE": str(sen / "index"), "GIT_WORK_TREE": str(sen / "wt"),
                   "GIT_COMMON_DIR": str(sen / "common"), "AGENT_SCRIPTS_UPSTREAM_MANIFEST": str(man)}
            names = [f"tests.test_tooling.ToolingRegressionTests.test_{n}" for n in ("upstream_overlay_policy_and_skill_index", "check_privacy_staged_and_merge")]
            r = subprocess.run([sys.executable, "-m", "unittest", *names], cwd=str(REPO_ROOT), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
            self.assertEqual(r.returncode, 0, r.stderr[-3000:])
            self.assertEqual(sorted(p.name for p in sen.iterdir()), ["manifest.json"]); self.assertEqual(man.read_text(), '{"commit": "keep"}\n')
            repo = sen / "r"; _init_git(repo)  # the core drops selectors for git -C even when the caller passes them
            top = tooling._run(["git", "-C", str(repo), "rev-parse", "--show-toplevel"], env=env)
            self.assertEqual((top.returncode, Path(top.stdout.strip()).resolve()), (0, repo.resolve()))

    @unittest.skipIf(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0), "needs POSIX directory permissions")
    def test_managed_removal_failures(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td); stuck = root / "stuck/sub"; stuck.mkdir(parents=True); (stuck / "f").write_text("x"); os.chmod(stuck, 0o500)
            try:
                tooling._rmtree(root / "stuck")  # best effort: no error
                with self.assertRaises(OSError): tooling._rmtree(root / "stuck", strict=True)
                repo, home, rt = root / "r", root / "h", root / "t"; (repo / "agent-tooling").mkdir(parents=True); rt.mkdir()
                (repo / "skills/keep").mkdir(parents=True); (repo / "skills/keep/SKILL.md").write_text("---\nname: keep\ndescription: d\n---\n")
                (repo / "agent-tooling/skills-matrix.md").write_text("| Skill | Source | Type | Claude | Codex | ~Tokens |\n|---|---|---|---|---|---|\n| `keep` | i | skill | Y | N | ~1 |\n")
                old = home / ".claude/skills/old"; (old / "sub").mkdir(parents=True); (home / ".agents/skills").mkdir(parents=True)
                (old / ".agent-scripts-copy").write_text("/x\nskill-matrix\nh\n"); (old / "sub/f").write_text("x"); os.chmod(old / "sub", 0o500)
                rc, doc, _, _ = tooling.run_distribute(["--json"], repo_root=repo, home=home, tmpdir=rt)
                self.assertEqual(rc, 1); self.assertTrue(any("failed to remove unselected managed copy old" in e for e in doc["errors"]))
                self.assertFalse([c for c in doc["changes"] if c["action"] == "removed"])
            finally:
                for d in (root / "stuck", stuck, root / "h/.claude/skills/old", root / "h/.claude/skills/old/sub"):  # parents first
                    try: os.chmod(d, 0o700)
                    except OSError: pass


if __name__ == "__main__":
    unittest.main(verbosity=2)

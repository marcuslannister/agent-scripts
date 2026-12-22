#!/usr/bin/env python3
"""Consolidated fast tests for global/bin/* (replaces slow Bash global tests)."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
GLOBAL_DIR = REPO_ROOT / "global"


class GlobalTests(unittest.TestCase):
    def test_anvil_names_and_real_repo(self):
        script = str(GLOBAL_DIR / "bin/check-anvil-names")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            skill = root / "other-skills/marcus/anvil-advanced-ops/SKILL.md"
            (root / "global/bin").mkdir(parents=True)
            (root / "global/rules").mkdir(parents=True)
            skill.parent.mkdir(parents=True)
            (root / "global/bin/anvil-tools.txt").write_text(
                "mcp__anvil__emacs-eval\nmcp__anvil__emacs-eval-async\n"
                "mcp__anvil-emacs-eval__cron-list\nmcp__anvil-emacs-eval__git-status\n",
                encoding="utf-8",
            )
            (root / "global/AGENTS.md").write_text("", encoding="utf-8")
            env = {**os.environ, "ANVIL_NAMES_ROOT": str(root)}
            run = lambda: subprocess.run(["python3", script], env=env, capture_output=True, text=True)

            (root / "global/rules/tooling.md").write_text("Use `mcp__anvil-emacs-eval__git-status` and `mcp__anvil__emacs-eval*`, not `mcp__codegraph__codegraph_explore`.\n")
            skill.write_text("- `cron-list`\n- `emacs-eval*`\n- `anvil-cron` tasks\n")
            self.assertEqual(run().returncode, 0)

            (root / "global/rules/tooling.md").write_text("Use `mcp__anvil-eval__`.\n")
            self.assertNotEqual(run().returncode, 0)

            (root / "global/rules/tooling.md").write_text("Use `mcp__anvil-emacs-eval__git-stat`.\n")
            self.assertNotEqual(run().returncode, 0)

            (root / "global/rules/tooling.md").write_text("")
            skill.write_text("- `anvil-cron-list`\n")
            self.assertNotEqual(run().returncode, 0)

            skill.unlink()
            (root / "other-skills/marcus/other").mkdir(parents=True)
            (root / "other-skills/marcus/other/SKILL.md").write_text("")
            r = run()
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("other-skills/marcus/anvil-advanced-ops/SKILL.md: no file matches", r.stderr)

        # Check real repository
        real = subprocess.run(["python3", script], env={k: v for k, v in os.environ.items() if k != "ANVIL_NAMES_ROOT"},
                              capture_output=True, text=True)
        self.assertEqual(real.returncode, 0, real.stderr)

    def test_build_and_setup_agent_instructions(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            fix, home = root / "repo", root / "home"
            (fix / "bin").mkdir(parents=True); (fix / "rules").mkdir(); home.mkdir()
            for fn in ("setup-agent-instructions.sh", "build-codex-instructions.sh"):
                shutil.copy2(GLOBAL_DIR / "bin" / fn, fix / "bin" / fn)
            (fix / "AGENTS.md").write_text("# Global\nkeep before\n\n## Topic rules\n- [T](~/.claude/agent-rules/t.md)\n\n## Keep H2\nafter h2\n\n## Always loaded\n@~/.claude/agent-rules/english.md\n\n# Keep H1\nafter h1\n")
            (fix / "rules/topic.md").write_text("topic rules\n")
            env = {**os.environ, "HOME": str(home), "MSYS": "winsymlinks:nativestrict"}

            # Setup refuses before build
            self.assertNotEqual(subprocess.run(["bash", str(fix / "bin/setup-agent-instructions.sh")], env=env, capture_output=True).returncode, 0)

            # Build strips Topic rules & Always loaded, --check passes, stale fails
            self.assertEqual(subprocess.run(["bash", str(fix / "bin/build-codex-instructions.sh")], env=env, capture_output=True).returncode, 0)
            built = (fix / "AGENTS.codex.md").read_text()
            self.assertIn("keep before", built); self.assertIn("after h2", built); self.assertIn("after h1", built)
            self.assertNotIn("## Topic rules", built); self.assertNotIn("## Always loaded", built)
            self.assertEqual(subprocess.run(["bash", str(fix / "bin/build-codex-instructions.sh"), "--check"], env=env, capture_output=True).returncode, 0)
            (fix / "rules/topic.md").write_text("topic v2\n")
            self.assertNotEqual(subprocess.run(["bash", str(fix / "bin/build-codex-instructions.sh"), "--check"], env=env, capture_output=True).returncode, 0)
            self.assertEqual(subprocess.run(["bash", str(fix / "bin/build-codex-instructions.sh")], env=env, capture_output=True).returncode, 0)

            # Setup creates relative links, migrates legacy AGENTS.md links, preserves foreign links & regular files
            r1 = subprocess.run(["bash", str(fix / "bin/setup-agent-instructions.sh")], env=env, capture_output=True, text=True)
            self.assertEqual(r1.returncode, 0, r1.stderr)
            rl = lambda p: os.readlink(p).replace("\\", "/").removeprefix("//?/")
            self.assertEqual(rl(home / ".claude/CLAUDE.md"), "../../repo/AGENTS.md")
            self.assertEqual(rl(home / ".codex/AGENTS.md"), "../../repo/AGENTS.codex.md")
            self.assertEqual(rl(home / ".pi/agent/AGENTS.md"), "../../../repo/AGENTS.codex.md")
            self.assertEqual(rl(home / ".gemini/config/AGENTS.md"), "../../../repo/AGENTS.codex.md")
            r2 = subprocess.run(["bash", str(fix / "bin/setup-agent-instructions.sh")], env=env, capture_output=True, text=True)
            self.assertIn("instruction pointers up to date", r2.stdout)

            # Foreign regular file & dangling symlink preserved; legacy AGENTS.md migrated
            (home / ".claude/CLAUDE.md").unlink(); (home / ".claude/CLAUDE.md").write_text("user\n")
            (home / ".codex/AGENTS.md").unlink(); os.symlink(fix / "AGENTS.md", home / ".codex/AGENTS.md")
            (home / ".pi/agent/AGENTS.md").unlink(); os.symlink(home / "gone.md", home / ".pi/agent/AGENTS.md")
            os.symlink("../../repo/rules", home / ".claude/rules")
            r3 = subprocess.run(["bash", str(fix / "bin/setup-agent-instructions.sh")], env=env, capture_output=True, text=True)
            self.assertEqual(r3.returncode, 0)
            self.assertEqual((home / ".claude/CLAUDE.md").read_text(), "user\n")
            self.assertEqual(rl(home / ".codex/AGENTS.md"), "../../repo/AGENTS.codex.md")
            self.assertEqual(rl(home / ".pi/agent/AGENTS.md"), str(home / "gone.md").replace("\\", "/"))
            self.assertFalse((home / ".claude/rules").is_symlink())

        # Real repo AGENTS.codex.md is fresh and topic links are home-relative
        chk = subprocess.run(["bash", str(GLOBAL_DIR / "bin/build-codex-instructions.sh"), "--check"], capture_output=True, text=True)
        self.assertEqual(chk.returncode, 0, chk.stderr)
        agents_text = (GLOBAL_DIR / "AGENTS.md").read_text(encoding="utf-8")
        links = re.findall(r"^- \[[^\]]+\]\(([^)]+)\)", agents_text, re.MULTILINE)
        self.assertTrue(links)
        for lnk in links:
            self.assertTrue(lnk.startswith("~/.claude/agent-rules/"), f"not home-relative: {lnk}")

    def test_check_agent_setup(self):
        with tempfile.TemporaryDirectory() as td:
            home = Path(td) / "home with spaces"
            home.mkdir()
            env = {**os.environ, "HOME": str(home), "GIT_CONFIG_NOSYSTEM": "1",
                   "GIT_CONFIG_GLOBAL": str(home / ".gitconfig"), "MSYS": "winsymlinks:nativestrict"}
            for k in ("GIT_CONFIG_COUNT", "GIT_CONFIG_PARAMETERS", "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR"):
                env.pop(k, None)
            subprocess.run(["git", "config", "--global", "core.symlinks", "true"], env=env, check=True)
            for name in ("agent-scripts", "claude-code-settings", "codex-settings", "pi-settings"):
                p = home / "Projects" / name
                subprocess.run(["git", "init", "-q", str(p)], env=env, check=True)
                subprocess.run(["git", "-C", str(p), "config", "core.symlinks", "true"], env=env, check=True)
            src = home / "Projects/agent-scripts/global"
            (src / "rules").mkdir(parents=True)
            for d in (".claude", ".codex", ".pi/agent"):
                (home / d).mkdir(parents=True)
            (src / "AGENTS.md").write_text("g\n"); (src / "AGENTS.codex.md").write_text("c\n"); (src / "rules/t.md").write_text("t\n")
            os.symlink(src / "AGENTS.md", home / ".claude/CLAUDE.md")
            os.symlink(src / "rules", home / ".claude/agent-rules")
            os.symlink(src / "AGENTS.codex.md", home / ".codex/AGENTS.md")
            os.symlink(src / "AGENTS.codex.md", home / ".pi/agent/AGENTS.md")

            r = subprocess.run(["bash", str(GLOBAL_DIR / "bin/check-agent-setup.sh")], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
            self.assertEqual(r.returncode, 0, (r.stdout or "") + (r.stderr or ""))
            self.assertNotIn(str(home), r.stdout or "")
            (home / ".claude/CLAUDE.md").unlink(); (home / ".claude/CLAUDE.md").write_text("plain\n")
            r_bad = subprocess.run(["bash", str(GLOBAL_DIR / "bin/check-agent-setup.sh")], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
            self.assertEqual(r_bad.returncode, 1)
            r_pre = subprocess.run(["bash", str(GLOBAL_DIR / "bin/check-agent-setup.sh"), "--preflight"], env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
            self.assertEqual(r_pre.returncode, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)

#!/usr/bin/env python3
"""Zero-dependency property-based test suite covering all 20 executable bug classes
from the 98 historical code fix commits and all 23 invariant counterexamples."""
from __future__ import annotations

import importlib.util, io, json, os, random, shutil, stat, string, subprocess, sys, tarfile, tempfile, time, unittest, urllib.request, zipfile
from importlib.machinery import SourceFileLoader
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "agent-tooling"))
import tooling  # noqa: E402
# Fixture Git must never act on a caller's repository: drop inherited selectors at import, before any test thread starts.
for _k in tooling.GIT_SELECTORS: os.environ.pop(_k, None)

SEED = int(os.environ.get("AGENT_SCRIPTS_PROP_SEED", "20261221"))


def check(cond, msg: str = "") -> None:
    """An assert that PYTHONOPTIMIZE cannot strip (it would also strip the calls under test)."""
    if not cond: raise AssertionError(msg)


def private_bin(d: Path, stubs: dict[str, str], log: Path) -> str:
    """PATH with only bash and logging stubs: tests must not reach a real npm, node, or agent CLI."""
    d.mkdir(parents=True, exist_ok=True)
    # Windows: tooling runs shebang stubs with the PATH bash; an MSYS bash.exe linked elsewhere cannot load its DLLs.
    if os.name != "nt": os.symlink(shutil.which("bash"), d / "bash")
    for nm, body in stubs.items():
        (d / nm).write_text(f'#!/usr/bin/env bash\necho "{nm} $*" >> "{log.as_posix()}"\n{body}\n'); os.chmod(d / nm, 0o755)
    return str(d)


def _shrink(val):
    if isinstance(val, int) and val > 0: yield from (0, val // 2, *(range(val - 1, val) if val > 1 else ()))
    elif isinstance(val, (str, list)) and len(val) > 1: yield from (val[:len(val) // 2], val[1:], val[:-1])
    elif isinstance(val, dict) and len(val) > 1:
        ks = list(val); yield {k: val[k] for k in ks[:len(ks) // 2]}; yield {k: val[k] for k in ks[1:]}


def forall(gen, prop, *, trials: int = 30, name: str = ""):
    rng = random.Random(SEED + sum(ord(c) for c in name))
    for i in range(trials):
        sample = gen(rng)
        try: prop(sample)
        except AssertionError as exc:
            best, best_err = sample, exc
            for _ in range(25):
                for cand in _shrink(best):
                    try: prop(cand)
                    except AssertionError as ce: best, best_err = cand, ce; break
                else: break
            raise AssertionError(f"Property {name!r} failed on trial {i} (seed={SEED}), shrunk to {best!r}: {best_err}") from best_err


def _slug(rng: random.Random) -> str:
    return "-".join("".join(rng.choices("abcdefghijklmnopqrstuvwxyz0123456789", k=rng.randint(1, 5))) for _ in range(rng.randint(1, 3)))


class PropertyTests(unittest.TestCase):
    # 1. Windows CRLF equivalence (169d1a3, 5d11dec, 9bb2091, 6dd22a2, c4c2ab5, a2c8eab, 4be4ccd, 6b7b182)
    def test_prop_crlf_equivalence(self):
        def gen(r): return (_slug(r), "".join(r.choices(string.ascii_letters + " 0123456789-_", k=r.randint(3, 18))).strip() or "ok")
        def prop(s):
            nm, desc = s
            lf = f"---\nname: {nm}\ndescription: {desc}\n---\nbody\n"
            crlf = lf.replace("\n", "\r\n")
            d1, e1 = tooling.load_front_matter(lf); d2, e2 = tooling.load_front_matter(crlf)
            check(e1 is None and e2 is None and d1 == d2)
            check(tooling.patch_manual_skill_md(lf) == tooling.patch_manual_skill_md(crlf).replace("\r\n", "\n"))
            check(tooling._parse_added_lines(f"diff --git a/x b/x\n+++ b/x\n@@ -0,0 +1,1 @@\n+hi {nm}\r\n") == [("x", 1, f"hi {nm}")])
        forall(gen, prop, trials=40, name="crlf")

    # 2. UTF-8 decoding & Unicode character token count (758ca01, 62b87be)
    def test_prop_utf8_and_token_count(self):
        chars = list("abcXYZ123—你好🚀éñ")
        def prop(text):
            with tempfile.TemporaryDirectory() as td:
                repo, home = Path(td) / "r", Path(td) / "h"
                (repo / "skills/u").mkdir(parents=True); (repo / "agent-tooling").mkdir()
                (repo / "skills/u/SKILL.md").write_text(text, encoding="utf-8")
                check(f"| `u` | steipete/agent-scripts | skill | N | N | ~{max(1, len(text) // 4)} |" in tooling.generate_skills_matrix(repo_root=repo, home=home))
        forall(lambda r: "".join(r.choices(chars, k=r.randint(1, 60))), prop, trials=20, name="utf8_tokens")

    # 3. C-locale deterministic ordering & idempotence (12e21e8)
    def test_prop_c_locale_skill_index(self):
        def gen(r): return {n: r.choice(["marcus", "steipete", "extra-z", "extra-a"]) for n in sorted({_slug(r) for _ in range(r.randint(3, 9))})}
        def prop(skills):
            with tempfile.TemporaryDirectory() as td:
                repo = Path(td); (repo / "agent-tooling").mkdir()
                (repo / "agent-tooling/skill-authors.json").write_text(json.dumps({"authorOrder": ["marcus", "steipete"], "skills": skills}), encoding="utf-8")
                check(tooling.run_skill_index([], repo_root=repo)[0] == 0)
                first = (repo / "INDEX.md").read_text(encoding="utf-8")
                check(tooling.run_skill_index(["--check"], repo_root=repo)[0] == 0)
                check(tooling.run_skill_index([], repo_root=repo)[0] == 0 and (repo / "INDEX.md").read_text(encoding="utf-8") == first)
                for sec in first.split("\n## ")[1:]:
                    its = [l[2:] for l in sec.splitlines() if l.startswith("- ")]
                    check(its == sorted(its, key=lambda s: s.encode()))
        forall(gen, prop, trials=20, name="c_locale")

    # 4. Sync-time hash determinism, hidden-file invariance, symlink/empty-dir detection (a4b5d3d, 9bd179b, acfca67 + CE-6)
    def test_prop_hash_copy_dir(self):
        def gen(r): return ({f"f{i}.txt": bytes(r.getrandbits(8) for _ in range(r.randint(1, 24))) for i in range(r.randint(1, 4))}, [f".h{i}" for i in range(r.randint(1, 3))])
        def prop(s):
            files, hidden = s
            with tempfile.TemporaryDirectory() as td:
                d1, d2 = Path(td) / "a", Path(td) / "b"; d1.mkdir(); d2.mkdir()
                for k, v in files.items(): (d1 / k).write_bytes(v)
                for k, v in reversed(list(files.items())): (d2 / k).write_bytes(v)
                h1 = tooling.hash_copy_dir(d1)
                check(h1 == tooling.hash_copy_dir(d2))
                for h in hidden: (d1 / h).write_bytes(b"hidden")
                check(tooling.hash_copy_dir(d1) == h1)
                k0 = next(iter(files)); (d1 / k0).write_bytes(files[k0] + b"X")
                check(tooling.hash_copy_dir(d1) != h1)
                (d1 / k0).write_bytes(files[k0]); (d1 / "empty-dir").mkdir()
                check(tooling.hash_copy_dir(d1) != h1)
        forall(gen, prop, trials=20, name="hash_copy_dir")

    # 5. Manual-only YAML rewriting idempotence & duplicate-key freedom (CE-3, CE-4, CE-5)
    def test_prop_manual_skill_yaml(self):
        fms = [
            "---\nname: s\ndescription: d\n---\nbody\n",
            "---\r\nname: s\r\ndescription: d\r\n---\r\nbody\r\n",
            "---\nname: s\ndisable-model-invocation: false # note\ndescription: d\n---\nbody\n",
            "---\nname: s\ndisable-model-invocation: true\ndescription: d\n---\nbody\n",
            "---\nname: s\ndisable-model-invocation: \"false\"\ndescription: d\n---\nbody\n",
            "---\nname: s\n\"disable-model-invocation\": false\ndescription: d\n---\nbody\n",
            "---\nname: s\nmeta:\n  disable-model-invocation: false\ndescription: d\n---\nbody\n",
        ]
        oais = [None, "", "interface:\n  display_name: X\n", "policy: {}\n", "policy: {foo: bar}\n",
                "policy:\n  allow_implicit_invocation: true # note\n", "policy:\n  allow_implicit_invocation: false\n",
                "policy:\n  other: 1\n", "interface:\r\n  x: 1\r\npolicy:\r\n  allow_implicit_invocation: true\r\n",
                "policy:\n    other: 1\n", "policy:\n  nested:\n    allow_implicit_invocation: true\n",
                "\"policy\":\n  allow_implicit_invocation: true\n", "policy:\n  # c\n    other: 1\n    allow_implicit_invocation: true\n"]
        def prop(s):
            fm, oai = s
            # The patch must change exactly the one top-level flag; other keys, nested ones included, stay as parsed.
            orig = tooling._strict_yaml(tooling.FRONT_MATTER_RE.match(fm).group(1))
            p1 = tooling.patch_manual_skill_md(fm)
            d, e = tooling.load_front_matter(p1)
            check(e is None and d == {**orig, "disable-model-invocation": True} and tooling.patch_manual_skill_md(p1) == p1, f"{fm!r} -> {p1!r}")
            check(p1.endswith(fm[tooling.FRONT_MATTER_RE.match(fm).end():]))
            o0 = (tooling._strict_yaml(oai) if oai else None) or {}
            o1 = tooling.patch_manual_openai_yaml(oai)
            od, oe = tooling.load_front_matter(f"---\n{o1}\n---\n")
            check(oe is None and od == {**o0, "policy": {**(o0.get("policy") or {}), "allow_implicit_invocation": False}}, f"{oai!r} -> {o1!r}")
            check(tooling.patch_manual_openai_yaml(o1) == o1)
        for fm in fms:
            for oai in oais: prop((fm, oai))

    # 6. Stateful surface reconciliation model (5136140, 2aa3eba, 99257b6, 9bd179b, a4b5d3d, d290350, 37e4460, 79aa7c4)
    def test_prop_distribute_surface_safety(self):
        states = ["absent", "owned", "legacy", "foreign-owner", "unmarked-user", "unmarked-adopt", "symlink", "dangling"]
        def gen(r):
            sks = [f"sk-{i}" for i in range(4)]
            sel = {s: (r.choice(["Y", "N"]), r.choice(["Y", "N"])) for s in sks}
            if all(v == ("N", "N") for v in sel.values()): sel[sks[0]] = ("Y", "N")
            return (sel, {s: r.choice(states) for s in sks}, r.choice(["unmarked-user", "foreign-owner", "symlink", "dangling", "legacy"]))
        def prop(sample):
            sel, pre, extra = sample
            with tempfile.TemporaryDirectory() as td:
                root = Path(td); repo, home, tmp = root / "r", root / "h", root / "t"
                (repo / "agent-tooling").mkdir(parents=True); (home / ".claude/skills").mkdir(parents=True); (home / ".agents/skills").mkdir(parents=True); tmp.mkdir()
                lines = ["| Skill | Source | Type | Claude | Codex | ~Tokens |", "|---|---|---|---|---|---|"]
                for s, (c, x) in sel.items():
                    (repo / "skills" / s).mkdir(parents=True)
                    (repo / "skills" / s / "SKILL.md").write_text(f"---\nname: {s}\ndescription: ok\n---\n")
                    lines.append(f"| `{s}` | s | skill | {c} | {x} | ~1 |")
                (repo / "agent-tooling/skills-matrix.md").write_text("\n".join(lines) + "\n")
                csurf, sym_t = home / ".claude/skills", root / "sym-t"; sym_t.mkdir()
                (sym_t / "keep.txt").write_text("precious"); (sym_t / ".agent-scripts-copy").write_text("/x\nskill-matrix\nh\n")
                protected = []
                def seed(nm, st):
                    p = csurf / nm
                    if st == "absent": return
                    if st in ("symlink", "dangling"): os.symlink(sym_t if st == "symlink" else root / "gone", p); protected.append((p, "link"))
                    elif st in ("owned", "legacy"):
                        p.mkdir(); (p / "SKILL.md").write_text("old"); (p / ".agent-scripts-copy").write_text(f"/old\n{'skill-matrix' if st == 'owned' else 'matt-skills'}\nh\n")
                    elif st in ("foreign-owner", "unmarked-user"):
                        p.mkdir(); (p / "keep.txt").write_text("k"); protected.append((p, "dir"))
                        if st == "foreign-owner": (p / ".agent-scripts-copy").write_text("/f\nother-tool\nh\n")
                    elif st == "unmarked-adopt":
                        p.mkdir()
                        if (repo / "skills" / nm / "SKILL.md").exists(): (p / "SKILL.md").write_bytes((repo / "skills" / nm / "SKILL.md").read_bytes())
                for s, st in pre.items(): seed(s, st)
                seed("extra-entry", extra)
                before = sorted(p.name for p in csurf.iterdir())
                tooling.run_distribute(["--check", "--json"], repo_root=repo, home=home, tmpdir=tmp)
                check(sorted(p.name for p in csurf.iterdir()) == before)
                rc, _, _, _ = tooling.run_distribute(["--json"], repo_root=repo, home=home, tmpdir=tmp)
                for p, kind in protected: check(p.is_symlink() if kind == "link" else (p.is_dir() and not p.is_symlink()))
                check((sym_t / "keep.txt").read_text() == "precious")
                if extra == "legacy": check(not (csurf / "extra-entry").exists())
                if rc == 0:
                    rc2, doc2, _, _ = tooling.run_distribute(["--json"], repo_root=repo, home=home, tmpdir=tmp)
                    check(rc2 == 0 and doc2["changes"] == [] and doc2["drift"] == [])
        forall(gen, prop, trials=20, name="distribute_state_machine")

    # 7. Privacy guard: Unix+Windows paths, anchored noreply, merge multisets (375800e + CE-12..15)
    def test_prop_privacy_guard(self):
        def gen(r): return ("".join(r.choices("abcdefghijklmnopqrstuvwxyz", k=r.randint(3, 8))), "".join(r.choices("abcdefghijklmnopqrstuvwxyz", k=r.randint(3, 8))) + ".io")
        def prop(s):
            u, dom = s
            for bad in (f"p=/Users/{u}/x", f"p=/home/{u}/x", f"p=C:\\Users\\{u}\\x", f"p=C:/Users/{u}/x", f"{u}@{dom}", f"{u}.noreply@{dom}", f"{u}@evilopenssh.com"):
                check(tooling.scan_privacy_records([("f", 1, bad)]), f"missed: {bad}")
            for ok in ("/Users/Shared/x", "/home/linuxbrew/x", "C:\\Users\\Public\\x", "~/home/x", "./home/x",
                       f"noreply@{dom} 1+x@users.noreply.github.com aes@openssh.com a@example.com git@github.com:o/r.git"):
                check(not tooling.scan_privacy_records([("f", 1, ok)]), f"fp: {ok}")
            check(not tooling.scan_privacy_records([("f", 1, f"{u.upper()}@{dom}")], own_email=f"{u}@{dom}"))
            check(len(tooling.merge_new_records([("a", 1, "x"), ("a", 2, "x")], [("a", 1, "x")])) == 1)
        forall(gen, prop, trials=35, name="privacy_guard")

    # 8. Well-known archive Zip Slip & symlink safety (CE-16, CE-17)
    def test_prop_well_known_archive_safety(self):
        attacks = ["dotdot", "abs", "win_drive", "win_mid_drive", "symlink_escape", "hardlink", "no_skill_md", "too_big", "too_many"]
        def prop(s):
            fmt, atk = s
            with tempfile.TemporaryDirectory() as td:
                root = Path(td); victim = root / "victim"; victim.mkdir(); arch = root / f"bad.{fmt}"
                if fmt == "tar":
                    with tarfile.open(arch, "w:gz") as tf:
                        def add(n, b=b"x", typ=tarfile.REGTYPE, lnk=""):
                            ti = tarfile.TarInfo(n); ti.type = typ; ti.linkname = lnk; ti.size = len(b) if typ == tarfile.REGTYPE else 0
                            tf.addfile(ti, io.BytesIO(b) if typ == tarfile.REGTYPE else None)
                        # A valid root SKILL.md in every fixture: only the attack itself can cause the rejection.
                        if atk != "no_skill_md": add("SKILL.md", b"ok")
                        if atk == "dotdot": add("../escape.txt")
                        elif atk == "abs": add(str(victim / "escape.txt"))
                        elif atk == "win_drive": add("C:/escape.txt")
                        elif atk == "win_mid_drive": add("nested/D:folder/item")
                        elif atk == "symlink_escape": add("sub", b"", tarfile.SYMTYPE, str(victim)); add("sub/pwned.txt", b"boom")
                        elif atk == "hardlink": add("hl", b"", tarfile.LNKTYPE, "SKILL.md")
                        elif atk == "too_big": add("big.bin", bytes(tooling.WK_MAX_BYTES + 1))
                        elif atk == "too_many": [add(f"f{i}") for i in range(tooling.WK_MAX_ENTRIES)]
                        else: add("other.md", b"hi")
                else:
                    with zipfile.ZipFile(arch, "w", zipfile.ZIP_DEFLATED) as zf:
                        if atk != "no_skill_md": zf.writestr("SKILL.md", "ok")
                        if atk == "dotdot": zf.writestr("../escape.txt", "x")
                        elif atk == "abs": zf.writestr("/tmp/escape.txt", "x")
                        elif atk == "win_drive": zf.writestr("C:/escape.txt", "x")
                        elif atk == "win_mid_drive": zf.writestr("nested/D:folder/item", "x")
                        elif atk in ("symlink_escape", "hardlink"):
                            zi = zipfile.ZipInfo("sub"); zi.external_attr = (stat.S_IFLNK | 0o777) << 16
                            zf.writestr(zi, str(victim)); zf.writestr("sub/pwned.txt", "boom")
                        elif atk == "too_big": zf.writestr("big.bin", bytes(tooling.WK_MAX_BYTES + 1))
                        elif atk == "too_many": [zf.writestr(f"f{i}", "x") for i in range(tooling.WK_MAX_ENTRIES)]
                        else: zf.writestr("other.md", "hi")
                try: tooling.unpack_well_known_archive(arch, root / "out", "https://example.test/a"); raised = False
                except ValueError: raised = True
                check(raised and not list(victim.iterdir()) and not (root / "out").exists() and not (root / "out.unpack").exists(), f"{fmt} {atk}")
        for fmt in ("tar", "zip"):
            for atk in attacks: prop((fmt, atk))
        with tempfile.TemporaryDirectory() as td:  # metadata is bounded before tarfile reads it (review r2 item 5)
            for fmt, ti in ((tarfile.PAX_FORMAT, tarfile.TarInfo("SKILL.md")), (tarfile.GNU_FORMAT, tarfile.TarInfo("d/" + "n" * 200_000))):
                if fmt == tarfile.PAX_FORMAT: ti.pax_headers = {"comment": "c" * 200_000}
                arch = Path(td) / f"meta-{fmt}.tar.gz"
                with tarfile.open(arch, "w:gz", format=fmt) as tf: ti.size = 2; tf.addfile(ti, io.BytesIO(b"ok"))
                try: tooling.unpack_well_known_archive(arch, Path(td) / "out", "https://example.test/a", stream_cap=64 * 1024); raised = False
                except ValueError as exc: raised = "exceeds" in str(exc)
                check(raised, f"metadata past the stream cap was read (format {fmt})")
        with tempfile.TemporaryDirectory() as td:  # tar first: an embedded ZIP never selects the format (review r3)
            import gzip
            zb = io.BytesIO()
            with zipfile.ZipFile(zb, "w") as zf: zf.writestr("SKILL.md", "inner"); zf.writestr("sample.txt", "s")
            def tar_of(members):
                tb = io.BytesIO()
                with tarfile.open(fileobj=tb, mode="w") as tf:
                    for n, b in members: ti = tarfile.TarInfo(n); ti.size = len(b); tf.addfile(ti, io.BytesIO(b))
                return tb.getvalue()
            skill = b"---\nname: s\ndescription: d\n---\n"
            for name, wrap in (("stored.tar.gz", lambda b: gzip.compress(b, compresslevel=0)), ("plain.tar", lambda b: b)):
                arch = Path(td) / name; arch.write_bytes(wrap(tar_of([("SKILL.md", skill), ("assets/sample.zip", zb.getvalue())])))
                check(zipfile.is_zipfile(arch), "fixture must look like a ZIP to the probe")
                out = Path(td) / f"out-{name}"; tooling.unpack_well_known_archive(arch, out, "https://example.test/a")
                check((out / "SKILL.md").read_bytes() == skill and (out / "assets/sample.zip").read_bytes() == zb.getvalue(), name)
                bad = Path(td) / f"bad-{name}"; bad.write_bytes(wrap(tar_of([("../escape.txt", b"x"), ("assets/sample.zip", zb.getvalue())])))
                try: tooling.unpack_well_known_archive(bad, Path(td) / f"bad-out-{name}", "https://example.test/a"); raised = False
                except ValueError as exc: raised = "unsafe path" in str(exc)
                check(raised and not (Path(td) / f"bad-out-{name}").exists(), f"a rejected tar fell back to ZIP ({name})")
        with tempfile.TemporaryDirectory() as td:  # the same SKILL.md fixture passes without an attack
            arch = Path(td) / "ok.zip"
            with zipfile.ZipFile(arch, "w") as zf: zf.writestr("SKILL.md", "ok"); zf.writestr("nested/item", "x")
            tooling.unpack_well_known_archive(arch, Path(td) / "out", "https://example.test/a")
            check((Path(td) / "out/nested/item").read_text() == "x")

    # 9. Matrix selection preservation, orphaned caches, & algebraic counts (80363b7, 5eff098 + CE-18)
    def test_prop_matrix_algebra_and_toml(self):
        def gen(r):
            sks = [f"s{i}" for i in range(r.randint(2, 4))]
            pls = [f"p{i}" for i in range(r.randint(1, 3))]
            return (sks, {s: (r.choice(["Y", "N"]), r.choice(["Y", "N"])) for s in sks[:2]}, pls,
                    {p: r.choice([True, False]) for p in pls}, {p: r.choice([True, False]) for p in pls},
                    {p: (r.choice(["Y", "N"]), r.choice(["Y", "N"])) for p in pls})
        def prop(sample):
            sks, existing, pls, enc, enx, psel = sample
            with tempfile.TemporaryDirectory() as td:
                repo, home = Path(td) / "r", Path(td) / "h"; (repo / "agent-tooling").mkdir(parents=True)
                for s in sks: (repo / "skills" / s).mkdir(parents=True); (repo / "skills" / s / "SKILL.md").write_text(f"s {s}\n")
                orph = home / ".claude/plugins/cache/mp/orph/1.0"; orph.mkdir(parents=True); (orph / "SKILL.md").write_text("o\n"); (orph / ".orphaned_at").write_text("")
                for p in pls: pd = home / f".claude/plugins/cache/mp/{p}/1.0"; pd.mkdir(parents=True); (pd / "SKILL.md").write_text(f"p {p}\n")
                (home / ".claude/settings.json").write_text(json.dumps({"enabledPlugins": {f"{p}@mp": en for p, en in enc.items()}}))
                (home / ".codex").mkdir(parents=True)
                (home / ".codex/config.toml").write_text("\n".join(f'[plugins."{p}"]\n# note\nsource = "local"\nenabled = {"true" if en else "false"}\n' for p, en in enx.items()))
                ml = ["| Skill | Source | Type | Claude | Codex | ~Tokens |", "|---|---|---|---|---|---|",
                      *(f"| `{s}` | old | skill | {c} | {x} | ~1 |" for s, (c, x) in existing.items()),
                      *(f"| `{p}` | old | plugin | {c} | {x} | ~1 |" for p, (c, x) in psel.items())]
                (repo / "agent-tooling/skills-matrix.md").write_text("\n".join(ml) + "\n")
                out = tooling.generate_skills_matrix(repo_root=repo, home=home)
                check("orph" not in out)
                for s, (c, x) in existing.items(): check(f"| `{s}` | steipete/agent-scripts | skill | {c} | {x} |" in out)
                pair = lambda lbl: tuple(int(q.strip()) for q in next(l for l in out.splitlines() if l.startswith(f"| {lbl} |")).split("|")[2:4])
                tc, tx = pair("Total"); sc, sx = pair("Shared"); ac, ax = pair("Agent-only")
                ec, ex = pair("Enabled"); dc, dx = pair("Disabled"); lc, lx = pair("Always-on")
                check(sc == sx and tc == sc + ac == ec + dc + lc and tx == sx + ax == ex + dx + lx)
                check(ex == sum(1 for p in pls if psel[p][1] == "Y" and enx[p]))
        forall(gen, prop, trials=20, name="matrix_algebra")

    # 10. Lock mutual exclusion, stale recovery, & foreign recovery dir safety (7a57d2a + CE-8, CE-9)
    def test_prop_lock_safety(self):
        def prop(mode):
            with tempfile.TemporaryDirectory() as td:
                base = Path(td); uid = str(os.getuid()) if hasattr(os, "getuid") else "user"
                ldir = base / f"agent-scripts-skill-topology-{uid}.lock"
                frec = base / f"agent-scripts-skill-topology-{uid}.recovered-999999-1"; frec.mkdir()
                if mode == "live": ldir.mkdir(); (ldir / "pid").write_text(f"{os.getpid()}\n")
                elif mode == "dead": ldir.mkdir(); (ldir / "pid").write_text("99999999\n")
                elif mode == "stale_pending": ldir.mkdir(); old = os.path.getmtime(ldir) - 20; os.utime(ldir, (old, old))
                elif mode == "fresh_pending": ldir.mkdir()
                lk = tooling.TopologyLock(base, pending_poll_steps=1); ok = lk.acquire()
                try:
                    check((not ok and lk.error) if mode in ("live", "fresh_pending") else ok)
                    if mode == "dead": check(lk.recovered_pid == "99999999")
                    if mode == "stale_pending": check(lk.recovered_pending)
                    check(frec.is_dir())
                finally: lk.release()
                if ok: check(not ldir.exists())
        forall(lambda r: r.choice(["clean", "live", "dead", "stale_pending", "fresh_pending"]), prop, trials=15, name="lock_safety")

    # 10b. Two processes recover the same stale lock; one pauses at its last PID read (review item 7)
    def test_lock_stale_recovery_race(self):
        child = (
            "import sys, time, pathlib; sys.path.insert(0, sys.argv[1]); import tooling\n"
            "role, base = sys.argv[2], pathlib.Path(sys.argv[3])\n"
            "def until(n, t):\n"
            "    end = time.time() + t\n"
            "    while not (base / n).exists() and time.time() < end: time.sleep(0.01)\n"
            # B pauses after its last PID read, just before the recovery rename (child-only patch).
            "real = tooling.os.rename\n"
            "def paused(src, dst):\n"
            "    if not (base / 'b-read').exists(): (base / 'b-read').touch(); until('a-held', 2)\n"
            "    return real(src, dst)\n"
            "if role == 'b': tooling.os.rename = paused\n"
            "lk = tooling.TopologyLock(base, pending_poll_steps=1); ok = lk.acquire()\n"
            "if ok and role == 'a': (base / 'a-held').touch()\n"
            "(base / f'{role}-done').touch(); print('ok' if ok else 'busy', flush=True)\n"
            "until('a-done' if role == 'b' else 'b-done', 6); lk.release()\n")
        with tempfile.TemporaryDirectory() as td:
            base = Path(td); uid = str(os.getuid()) if hasattr(os, "getuid") else "user"
            ldir = base / f"agent-scripts-skill-topology-{uid}.lock"; ldir.mkdir(); (ldir / "pid").write_text("99999999\n")
            run = lambda role: subprocess.Popen([sys.executable, "-c", child, str(REPO_ROOT / "agent-tooling"), role, td], stdout=subprocess.PIPE, text=True)
            b = run("b")
            for _ in range(500):
                if (base / "b-read").exists(): break
                time.sleep(0.01)
            a = run("a")
            outs = sorted(x.communicate(timeout=30)[0].strip() for x in (a, b))
            check(outs == ["busy", "ok"], f"both or neither acquired the lock: {outs}")

    # 11. Frontmatter validation (62b87be, c3df29f + CE-22)
    def test_prop_validate_skills(self):
        cases = {"ok": "---\nname: a\ndescription: ok\n---\n", "bom": "\ufeff---\nname: a\ndescription: ok\n---\n",
                 "dup_key": "---\nname: a\nname: b\ndescription: ok\n---\n", "no_close": "---\nname: a\n", "not_map": "---\n- a\n---\n"}
        def prop(k):
            d, e = tooling.load_front_matter(cases[k])
            check((e is None and d["name"] == "a") if k in ("ok", "bom") else (e is not None))
        forall(lambda r: r.choice(list(cases)), prop, trials=20, name="validate_skills")

    # 12. Gitignore block removal (5d88393)
    def test_prop_gitignore_block_removal(self):
        def gen(r): return ([f"b{i}" for i in range(r.randint(0, 2))], [f"a{i}" for i in range(r.randint(0, 2))], r.choice(["valid", "absent", "misordered", "dup_start", "unclosed"]))
        def prop(s):
            b, a, k = s
            with tempfile.TemporaryDirectory() as td:
                gi = Path(td) / ".gitignore"
                ls = {"valid": b + ["# own start (g)", "i", "# own end"] + a, "absent": b + a,
                      "misordered": b + ["# own end", "i", "# own start"] + a, "dup_start": b + ["# own start", "# own start", "# own end"] + a,
                      "unclosed": b + ["# own start"] + a}[k]
                orig = "\n".join(ls) + "\n"; gi.write_text(orig)
                ok = tooling.remove_gitignore_block(gi, "own")
                if k in ("valid", "absent"): check(ok and gi.read_text() == (("\n".join(b + a) + "\n") if (b + a) else ""))
                else: check(not ok and gi.read_text() == orig)
        forall(gen, prop, trials=25, name="gitignore_block")

    # 13. Sources v2 schema validation (2d7ca32, b679f16, ad5f904 + CE-17)
    def test_prop_sources_schema(self):
        base = {"id": "a-1", "classification": "source-only", "repo": "o/r", "subroot": "", "staging": "a", "discovery": "flat"}
        cases = {
            "valid_git": ({"version": 2, "sources": [base]}, True),
            "valid_wk": ({"version": 2, "sources": [{"id": "wk", "classification": "source-only", "wellKnown": "https://x.test", "subroot": "", "staging": "wk", "discovery": "flat"}]}, True),
            "dup_id": ({"version": 2, "sources": [base, dict(base)]}, False),
            "bad_dash": ({"version": 2, "sources": [{**base, "id": "-bad"}]}, False),
            "wk_repo": ({"version": 2, "sources": [{**base, "wellKnown": "https://x.test"}]}, False),
            "bad_up": ({"version": 2, "sources": [{"id": "p", "classification": "dual-plugin", "repo": "o/r", "plugin": {"name": "p", "marketplaces": {"codex": "p"}, "codexUpgrade": "auto"}}]}, False),
        }
        forall(lambda r: r.choice(list(cases)), lambda k: self.assertEqual(tooling.validate_sources_doc(cases[k][0]), cases[k][1]), trials=20, name="sources_schema")

    # 14. Upstream overlay set invariant — reuses 1 repo for speed (c3a2023, 0a29c01)
    def test_prop_upstream_overlay_set_invariant(self):
        with tempfile.TemporaryDirectory() as td:
            loc = Path(td) / "loc"; loc.mkdir()
            subprocess.run(["git", "init", "-q", "-b", "main", str(loc)], check=True)
            subprocess.run(["git", "-C", str(loc), "config", "user.email", "tests@example.com"], check=True)
            subprocess.run(["git", "-C", str(loc), "config", "user.name", "t"], check=True)
            files = ["a.txt", "b.txt", "sub/c.txt", "sub/d.txt"]
            for f in files: p = loc / f; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(f"up-{f}\n")
            subprocess.run(["git", "-C", str(loc), "add", "."], check=True)
            subprocess.run(["git", "-C", str(loc), "commit", "-qm", "seed"], check=True)
            commit = subprocess.check_output(["git", "-C", str(loc), "rev-parse", "HEAD"], text=True).strip()
            (loc / "agent-tooling").mkdir()
            def prop(s):
                deleted, excluded = s
                for f in files: p = loc / f; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(f"up-{f}\n")
                for f in deleted: (loc / f).unlink(missing_ok=True)
                (loc / "agent-tooling/upstream-overlay.json").write_text(json.dumps({"repository": "x", "branch": "main", "commit": commit, "excluded": excluded}))
                rc, _, _ = tooling.run_overlay(["--check"], repo_root=loc)
                check((rc == 0) == (len(set(deleted) - set(excluded)) == 0))
            forall(lambda r: ([f for f in files if r.random() < 0.4], [f for f in files if r.random() < 0.4]), prop, trials=20, name="overlay_set")

    # 15. Acquire skills-lock decision gate (3367d52, 12df593, 1d0a65f, 4d767c8)
    def test_prop_acquire_skills_lock_gate(self):
        def gen(r): return {f"sk-{i}": r.choice(["mattpocock/skills", "vercel-labs/skills", f"other/r-{i}"]) for i in range(r.randint(1, 4))}
        def prop(entries):
            with tempfile.TemporaryDirectory() as td:
                root = Path(td); repo, home, rt = root / "r", root / "h", root / "t"
                (repo / "agent-tooling").mkdir(parents=True); (home / ".agents").mkdir(parents=True); rt.mkdir()
                subprocess.run(["git", "init", "-q", str(repo)], check=True)  # acquire needs a readable mirror listing
                (repo / "agent-tooling/sources.json").write_text(json.dumps({"version": 2, "sources": [{"id": "w", "classification": "npx-only", "repo": "mattpocock/skills", "retiredRepos": ["vercel-labs/skills"], "plugin": {"name": "w", "marketplaces": {"claude": "w"}}}]}))
                raw = json.dumps({"skills": entries}); (home / ".agents/.skill-lock.json").write_text(raw)
                rc, doc, _, _ = tooling.run_acquire(["--json"], repo_root=repo, home=home, tmpdir=rt)
                check(rc == 3 and doc["status"] == "decision-required" and (home / ".agents/.skill-lock.json").read_text() == raw)
                codes = {d["skill"]: d["code"] for d in doc["decisions"]}
                for sk, src in entries.items():
                    check(codes[sk] == ("legacy-npx-lock-entry" if src in ("mattpocock/skills", "vercel-labs/skills") else "unknown-npx-lock-source"))
        forall(gen, prop, trials=15, name="skills_lock_gate")

    # 16. Well-known loose reference regex never traverses out of skill_dir (CE-17)
    def test_prop_well_known_loose_refs_safe(self):
        def gen(r):
            seg = "".join(r.choices("abcdefghijklmnopqrstuvwxyz0123456789_-", k=r.randint(1, 6)))
            return r.choice([f"See `references/{seg}.md` and scripts/{seg}.sh", f"Attack references/../{seg}.md", f"Bad assets/./{seg}.png", f"[x](assets/{seg}/{seg}.json)"])
        def prop(text):
            for m in tooling.LOOSE_REF_RE.findall(text):
                ps = m.split("/")
                check(ps[0] in ("references", "scripts", "assets") and all(p not in ("", ".", "..") and not p.startswith(".") for p in ps[1:]))
        forall(gen, prop, trials=30, name="loose_refs_safe")

    # 17. Anvil names checker prefixes & wildcards (758ca01, 163a36d, 8bb852f)
    def test_prop_anvil_names_prefixes(self):
        ldr = SourceFileLoader("can", str(REPO_ROOT / "global/bin/check-anvil-names"))
        mod = importlib.util.module_from_spec(importlib.util.spec_from_loader("can", ldr)); ldr.exec_module(mod)
        tools = {"mcp__anvil__emacs-eval", "mcp__anvil__emacs-eval-async", "mcp__anvil-emacs-eval__git-status"}
        cases = [("mcp__anvil__emacs-eval", True), ("mcp__anvil__emacs-eval*", True), ("mcp__anvil__bad", False),
                 ("mcp__anvil-emacs-eval__git-status", True), ("mcp__anvil-emacs-eval__git-stat", False),
                 ("mcp__codegraph__any", None), ("mcp__anvil-bad__emacs-eval", False)]
        def prop(s):
            nm, want = s; m = mod.PREFIXED.search(nm)
            if want is None: check(m is None)
            else:
                pfx = f"mcp__{m.group(1)}__"
                check((pfx in {f"mcp__{x}__" for x in mod.SERVERS.values()} and mod.matches(pfx + m.group(2), tools)) == want)
        forall(lambda r: r.choice(cases), prop, trials=20, name="anvil_names")

    # 18. Plugin refresh is always non-fatal (exit 0) even on broken inventories (3c2039c, 6811723, 05f2e2e, e9c6824)
    def test_prop_plugin_refresh_non_fatal(self):
        def prop(mode):
            with tempfile.TemporaryDirectory() as td:
                root = Path(td); sdir, bdir, home = root / "s", root / "b", root / "h"
                sdir.mkdir(); bdir.mkdir(); home.mkdir()
                (sdir / "sources.json").write_text(json.dumps({"version": 2, "sources": [{"id": "w", "classification": "dual-plugin", "repo": "o/r", "plugin": {"name": "w", "marketplaces": {"claude": "w", "codex": "w"}}}]}))
                if mode != "missing":
                    for cli in ("claude", "codex"):
                        p = bdir / cli; p.write_text("#!/bin/sh\necho bad\n" if mode == "bad_json" else "#!/bin/sh\nexit 1\n"); os.chmod(p, 0o755)
                check(tooling.run_update_plugins(script_dir=sdir, home=home, env={**os.environ, "PATH": str(bdir), "HOME": str(home), "CODEX_HOME": str(home / ".codex")}) == 0)
        forall(lambda r: r.choice(["missing", "bad_json", "exit1"]), prop, trials=6, name="plugin_non_fatal")

    # 19. Windows agent updater never runs Unix install.sh scripts (54a7b3e, 58f5b62, f0bb561)
    def test_prop_windows_agent_updater_no_unix_install(self):
        def prop(kernel):
            with tempfile.TemporaryDirectory() as td:
                root = Path(td); home, log = root / "h", root / "cmd.log"; home.mkdir()
                stubs = {"uname": f"echo {kernel}", "curl": "exit 98", "npm": "exit 1", "pi": "exit 1", "agy": "exit 1"}
                path = private_bin(root / "b", stubs, log)
                tooling.run_update_agents(env={**os.environ, "PATH": path, "HOME": str(home), "CODEX_HOME": str(home / ".codex")})
                calls = log.read_text().splitlines() if log.exists() else []
                check(not [c for c in calls if c.split()[0] in ("curl", "pi", "agy")], f"unexpected calls: {calls}")
        forall(lambda r: r.choice(["MINGW64_NT-10.0", "MSYS_NT-10.0", "CYGWIN_NT-10.0"]), prop, trials=3, name="win_agent_safety")

    # 20. Stage tree excludes .git & legacy markers (e2832b1)
    def test_prop_stage_tree_excludes_git_and_markers(self):
        def prop(payload):
            with tempfile.TemporaryDirectory() as td:
                src, dst = Path(td) / "s", Path(td) / "d"; (src / ".git").mkdir(parents=True)
                (src / ".git/HEAD").write_text("ref\n"); (src / "SKILL.md").write_text(payload); (src / ".agent-scripts-copy").write_text("x\n")
                check(tooling.install_stage_tree(src, dst) and (dst / "SKILL.md").read_text() == payload)
                check(not (dst / ".git").exists() and not (dst / ".agent-scripts-copy").exists())
                check(tooling.inspect_stage_tree(src, dst) == ("present", "managed"))
                for d in ("a", "b"): (src / d).mkdir(); (src / d / "x").write_text(d)
                os.symlink("a", src / "cur", target_is_directory=True); tooling.install_stage_tree(src, dst)
                check(tooling.inspect_stage_tree(src, dst) == ("present", "managed"))
                (src / "cur").unlink(); os.symlink("b", src / "cur", target_is_directory=True)
                check(tooling.inspect_stage_tree(src, dst) == ("drift", "content-mismatch"), "directory link change not seen")
                tooling.install_stage_tree(src, dst); check(tooling.inspect_stage_tree(src, dst) == ("present", "managed"))
        forall(lambda r: "".join(r.choices(string.ascii_lowercase, k=r.randint(3, 12))), prop, trials=5, name="stage_excludes_git")

    # 21. Review items 2, 5, 9: lookup ignores the current directory, LF-only diff records, HTTPS-only transport
    def test_transport_and_lookup_boundaries(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td); (d / "tool").write_text("#!/bin/sh\n"); os.chmod(d / "tool", 0o755)
            check(tooling._which("tool", path=str(d)) == str(d / "tool"))
            check(tooling._which("tool", path=os.pathsep.join(["", ".", os.path.relpath(d)])) is None, "relative PATH entry resolved")
        recs = tooling._parse_added_lines("diff --git a/x b/x\n+++ b/x\n@@ -0,0 +1,2 @@\n+alpha\u2028omega\r\n+next\x85end\n".encode())
        check(recs == [("x", 1, "alpha\u2028omega"), ("x", 2, "next\x85end")], repr(recs))
        h = tooling._HttpsOnlyRedirect(); req = urllib.request.Request("https://example.test/a")
        for bad in ("http://example.test/b", "file:///etc/passwd", "ftp://example.test/c"):
            try: h.redirect_request(req, None, 302, "Found", {}, bad); raised = False
            except ValueError: raised = True
            check(raised, f"followed redirect to {bad}")
        check(h.redirect_request(req, None, 302, "Found", {}, "https://example.test/b").full_url == "https://example.test/b")
        for url, origin in (("http://example.test/x", "https://example.test"), ("file:///etc/hosts", "https://example.test")):
            try: tooling._well_known_get(url, Path("unused"), origin); raised = False
            except ValueError: raised = True
            check(raised, f"fetched {url} for {origin}")


if __name__ == "__main__":
    unittest.main(verbosity=2)

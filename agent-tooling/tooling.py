#!/usr/bin/env python3
"""Consolidated Python 3 core for agent-scripts tooling (stdlib + lazy PyYAML)."""
from __future__ import annotations

import collections, contextlib, datetime, glob, hashlib, io, json, os, random, re
import shutil, stat, subprocess, sys, tarfile, tempfile, time, urllib.request, zipfile
from pathlib import Path

try:
    import tomllib
except ImportError:  # pragma: no cover
    tomllib = None

_yaml = None
def _get_yaml():
    global _yaml
    if _yaml is None:
        import yaml
        _yaml = yaml
    return _yaml

SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
WELLKNOWN_RE = re.compile(r"^(https|file)://[^ ]+$")
FRONT_MATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.DOTALL)
LOOSE_REF_RE = re.compile(r"""(?:^|[\s(`"'\[\]])((?:references|scripts|assets)(?:/[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*)+)""")
MANAGED_OWNERS = frozenset({"skill-matrix", "repo-skills", "anthropic-skills", "khazix-skills", "matt-skills", "humanlayer-skills", "visual-explainer", "cli-skills"})
HOME_PATH_RE = re.compile(r"(?:^|[^A-Za-z0-9._~-])(/(?:Users|home)/[A-Za-z0-9][A-Za-z0-9._-]*|[A-Za-z]:[/\\]Users[/\\][A-Za-z0-9][A-Za-z0-9._-]*)")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
ALLOW_EMAIL_RE = re.compile(r"^no-?reply@|@users\.noreply\.github\.com$|^git@|@(?:[a-z0-9-]+\.)*example\.(?:com|org|net)$|\.(?:invalid|test|example|localhost)$|@openssh\.com$")
GIT_SELECTORS = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_COMMON_DIR")
ALLOWED_HOME_NAMES = frozenset({"Shared", "linuxbrew", "Public", "Default"})
SELF_REPO, UPSTREAM_MIRROR = "marcuslannister/agent-scripts", "steipete/agent-scripts"
NMEM_NOTE = (
    '[Nowledge Mem] Memory is available. For prior decisions, history, or '
    'continuation work, search first: nmem --json m search "query" -n 5, or '
    'nmem --json t search "query" --limit 5. If retrieval fails, say so. '
    'Save durable decisions with nmem m add "content" -t "Title" -i 0.8.'
)
NMEM_MARKER = "local patch: nowledge-lean"
PONYTAIL_SKILLS = ("ponytail-gain", "ponytail-help", "ponytail-debt", "ponytail-audit")

def _info(m: str) -> None: print(f"\033[0;32m==>\033[0m {m}")
def _warn(m: str) -> None: print(f"\033[0;31m!!!\033[0m {m}", file=sys.stderr)
def _section(m: str) -> None: print(f"\n\033[1;33m>>> {m}\033[0m")

def _norm_path(p: str | Path) -> Path:
    s = str(p)
    if os.name == "nt" and len(s) >= 2 and s[0] == "/" and not os.path.exists(s):
        if len(s) >= 3 and s[2] == "/" and s[1].isalpha():
            return Path(f"{s[1].upper()}:{s[2:]}")
        try:
            cyg = _which("cygpath")
            out = subprocess.check_output([cyg, "-w", s], text=True).strip() if cyg else ""
            if out: return Path(out)
        except (OSError, subprocess.CalledProcessError):
            pass
    return Path(s)

def _home() -> Path: return _norm_path(os.environ.get("HOME") or str(Path.home()))
def _tmpdir() -> Path: return _norm_path(os.environ.get("TMPDIR") or tempfile.gettempdir())
def _default_repo_root() -> Path:
    env = os.environ.get("AGENT_SCRIPTS_REPO_ROOT")
    return _norm_path(env) if env else Path(__file__).resolve().parent.parent

def _rmtree(path: Path, strict: bool = False) -> None:
    """strict: a removal that still fails after chmod raises (managed state); otherwise best effort (temp dirs)."""
    def _on_err(fn, p, _):
        try: os.chmod(p, stat.S_IWRITE | stat.S_IREAD); fn(p)
        except OSError:
            if strict: raise
    if path.is_symlink() or path.is_file(): path.unlink(missing_ok=True)
    elif path.exists(): shutil.rmtree(path, onerror=_on_err)

def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as fh: fh.write(text.encode("utf-8"))
        if path.exists(): shutil.copymode(path, tmp)
        os.replace(tmp, path)
    except Exception:
        try: os.unlink(tmp)
        except OSError: pass
        raise

def _which(name: str, path: str | None = None) -> str | None:
    """Resolve only in absolute PATH directories: never the current directory (Windows' shutil.which adds it)."""
    nt = os.name == "nt"
    exts = [e for e in os.environ.get("PATHEXT", ".COM;.EXE;.BAT;.CMD").split(";") if e] + [""] if nt else [""]
    if os.path.sep in name or "/" in name:
        return name if Path(name).is_absolute() and Path(name).is_file() else None
    for d in (path if path is not None else os.environ.get("PATH", "")).split(os.pathsep):
        if not d or not os.path.isabs(d): continue
        for ext in exts:
            cand = os.path.join(d, name + ext)
            if os.path.isfile(cand) and (nt or os.access(cand, os.X_OK)): return cand
    return None

def _run(cmd: list[str], *, cwd: Path | None = None, env: dict | None = None, timeout: float | None = None,
         input_text: str | None = None, raw: bool = False) -> subprocess.CompletedProcess:
    rcmd = list(cmd)
    if rcmd[:1] == ["git"] and "-C" in rcmd[1:2]:  # hooks keep GIT_INDEX_FILE: only git -C calls name their own repo
        env = {k: v for k, v in (env if env is not None else os.environ).items() if k not in GIT_SELECTORS}
    if os.name == "nt" and rcmd:
        envp = (env or os.environ).get("PATH")
        p0 = rcmd[0]
        resolved = p0 if (os.path.sep in p0 or "/" in p0) and Path(p0).is_file() else _which(p0, envp)
        if not resolved: raise FileNotFoundError(f"command not found in PATH: {p0}")
        try: is_shebang = Path(resolved).open("rb").read(2) == b"#!"
        except OSError: is_shebang = False
        if is_shebang:
            bash = _which("bash", envp) or _which("bash")
            if not bash: raise FileNotFoundError(f"bash not found in PATH to run {resolved}")
            rcmd = [bash, resolved, *rcmd[1:]]
        elif resolved.lower().endswith((".bat", ".cmd")):
            com = _which("cmd", envp) or os.environ.get("ComSpec", "")
            if not (os.path.isabs(com) and os.path.isfile(com)): raise FileNotFoundError("cmd.exe not found as an absolute path")
            # MSYS2 python3 joins paths with "/", and cmd.exe reads one in its own path as a switch: ".../cmd.EXE" runs "md".
            rcmd = [com.replace("/", "\\"), "/c", resolved, *rcmd[1:]]
        else:
            rcmd[0] = resolved
    txt = {} if raw else {"text": True, "encoding": "utf-8", "errors": "replace"}
    return subprocess.run(rcmd, cwd=str(cwd) if cwd else None, env=env, input=input_text, capture_output=True, timeout=timeout, **txt)

def _is_windows_kernel(env: dict | None = None) -> bool:
    try:
        r = _run(["uname", "-s"], env=env)
        if r.returncode == 0: return r.stdout.strip().startswith(("MINGW", "MSYS", "CYGWIN"))
    except OSError: pass
    return os.name == "nt"

def _effective_path_env(include_win_claude: bool = False, base_env: dict | None = None) -> dict[str, str]:
    env = dict(base_env) if base_env is not None else os.environ.copy()
    if include_win_claude and _is_windows_kernel(env) and not _which("claude", path=env.get("PATH")):
        local_bin = (_norm_path(env["HOME"]) if "HOME" in env else _home()) / ".local/bin"
        if (local_bin / "claude.exe").is_file():
            env["PATH"] = f"{env.get('PATH', '')}{os.pathsep}{local_bin}"
    return env

def _within(p: Path, root: Path) -> bool: return p == root or root in p.parents

def _github_repo(value: str) -> str | None:
    v = (value or "").strip()
    for pfx in ("http://github.com/", "https://github.com/", "git@github.com:"):
        if v.startswith(pfx): v = v[len(pfx):]; break
    v = v[:-4] if v.endswith(".git") else v
    return v if REPO_RE.match(v) else None

# --- Copies & Hashing -------------------------------------------------------

def hash_copy_dir(root: Path) -> str:
    entries: list[tuple[str, str, Path | str]] = []
    for dp, dns, fns in os.walk(root):
        dns[:] = sorted(d for d in dns if not d.startswith("."))
        vis = sorted(f for f in fns if not f.startswith("."))
        rel_d = os.path.relpath(dp, root).replace(os.sep, "/")
        if rel_d != "." and not dns and not vis: entries.append((f"./{rel_d}/", "d", ""))
        for d in list(dns):
            fd = Path(dp) / d
            if fd.is_symlink():
                dns.remove(d); entries.append((f"./{os.path.relpath(fd, root).replace(os.sep, '/')}", "l", os.readlink(fd)))
        for fn in vis:
            full = Path(dp) / fn
            rel = f"./{os.path.relpath(full, root).replace(os.sep, '/')}"
            if full.is_symlink(): entries.append((rel, "l", os.readlink(full)))
            elif full.is_file(): entries.append((rel, "f", full))
    entries.sort(key=lambda x: x[0].encode("utf-8"))
    outer = hashlib.sha256()
    for rel, kind, pl in entries:
        if kind == "f":
            outer.update(rel.encode() + b"\0" + hashlib.sha256(Path(pl).read_bytes()).hexdigest().encode() + b"\0")
        elif kind == "l":
            outer.update(b"L\0" + rel.encode() + b"\0" + str(pl).encode() + b"\0")
        else:
            outer.update(b"D\0" + rel.encode() + b"\0")
    return outer.hexdigest()

def copy_is_adoptable(src: Path, dst: Path) -> bool:
    if (dst / ".agent-scripts-copy-source").is_file(): return True
    s_md, d_md = src / "SKILL.md", dst / "SKILL.md"
    if s_md.is_file() and d_md.is_file() and s_md.read_bytes() == d_md.read_bytes(): return True
    try: return not any(dst.iterdir())
    except OSError: return False

def copy_dir_replace(src: Path, dst: Path, *, exclude_git: bool = False) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    _rmtree(dst, strict=True)
    shutil.copytree(src, dst, symlinks=True, ignore=shutil.ignore_patterns(".git") if exclude_git else None)

def install_skill_copy(src: Path, dst: Path, owner: str, marker_source: str | None = None,
                       precomputed_hash: str | None = None) -> bool:
    if not src.is_dir(): _warn(f"missing source: {src}"); return False
    msrc = marker_source if marker_source is not None else str(src)
    marker = dst / ".agent-scripts-copy"
    if dst.is_symlink(): dst.unlink()
    elif dst.exists() and not dst.is_dir(): _warn(f"not a directory or symlink, refusing to replace: {dst}"); return False
    elif dst.is_dir() and not marker.is_file() and not (copy_is_adoptable(src, dst) or copy_is_adoptable(_norm_path(msrc), dst)):
        _warn(f"existing directory is not an agent-scripts copy, refusing to overwrite: {dst}"); return False
    copy_dir_replace(src, dst)
    _atomic_write(marker, f"{msrc}\n{owner}\n{precomputed_hash or hash_copy_dir(src)}\n")
    return True

def remove_gitignore_block(gitignore: Path, marker: str) -> bool:
    if not gitignore.is_file(): return True
    lines = gitignore.read_text(encoding="utf-8").splitlines(keepends=True)
    starts = [i for i, l in enumerate(lines) if re.match(rf"^# {re.escape(marker)} start", l)]
    ends = [i for i, l in enumerate(lines) if re.match(rf"^# {re.escape(marker)} end\r?\n?$", l)]
    if not starts and not ends: return True
    if len(starts) != 1 or len(ends) != 1: _warn(f"invalid '# {marker}' block in {gitignore}; fix it by hand, not rewriting"); return False
    if starts[0] >= ends[0]: _warn(f"misordered '# {marker}' block in {gitignore}; fix it by hand, not rewriting"); return False
    _atomic_write(gitignore, "".join(lines[:starts[0]] + lines[ends[0] + 1:]))
    return True

# --- Lock (fixes CE-8 & CE-9) -----------------------------------------------

def _pid_alive(pid: int) -> bool:
    if pid <= 0: return False
    if os.name == "nt":
        try:
            import ctypes
            k32 = ctypes.windll.kernel32
            h = k32.OpenProcess(0x1000, False, pid)
            if not h: return False
            code = ctypes.c_ulong()
            ok = k32.GetExitCodeProcess(h, ctypes.byref(code)); k32.CloseHandle(h)
            return bool(ok and code.value == 259)
        except Exception: pass
    try: os.kill(pid, 0); return True
    except PermissionError: return True
    except OSError: return False

@contextlib.contextmanager
def _os_lock(path: Path):
    """Exclusive OS lock on a stable guard file; the OS drops it if the holder dies."""
    fd = os.open(str(path), os.O_RDWR | os.O_CREAT, 0o600)
    try:
        if os.name == "nt":
            import msvcrt
            while True:
                try: os.lseek(fd, 0, 0); msvcrt.locking(fd, msvcrt.LK_NBLCK, 1); break
                except OSError: time.sleep(0.01)
            try: yield
            finally: os.lseek(fd, 0, 0); msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
    finally: os.close(fd)

class TopologyLock:
    def __init__(self, tmpdir: Path | None = None, pending_poll_steps: int = 50):
        uid = str(os.getuid()) if hasattr(os, "getuid") else "user"
        self.base, self.pending_poll_steps = tmpdir or _tmpdir(), pending_poll_steps
        self.path = self.base / f"agent-scripts-skill-topology-{uid}.lock"
        self.held, self.recovered_pid, self.recovered_pending, self.error = False, None, False, None

    def _read_pid(self, d: Path) -> str:
        try: return (d / "pid").read_text(encoding="utf-8").splitlines()[0].strip()
        except (OSError, IndexError): return ""

    def acquire(self) -> bool:
        self.base.mkdir(parents=True, exist_ok=True)
        # Check, recovery, and the PID write run under one guard, so no contender can act on a stale read.
        with _os_lock(self.base / f"{self.path.stem}.guard"): return self._acquire()

    def _acquire(self) -> bool:
        my_pid = os.getpid()
        while True:
            try: os.mkdir(self.path); break
            except FileExistsError:
                pid_s = self._read_pid(self.path)
                if not pid_s:
                    for _ in range(self.pending_poll_steps):
                        time.sleep(0.01); pid_s = self._read_pid(self.path)
                        if pid_s or not self.path.exists(): break
                if pid_s.isdigit() and int(pid_s) > 0 and _pid_alive(int(pid_s)):
                    self.error = f"skill topology is already running (PID {pid_s})"; return False
                if not pid_s:
                    try: age = time.time() - self.path.stat().st_mtime
                    except OSError: continue
                    if age < 5: self.error = "skill topology is already running (PID pending)"; return False
                rec = self.base / f"{self.path.stem}.recovered-{my_pid}-{random.randint(1000, 999999)}"
                try: os.rename(self.path, rec)
                except OSError: continue
                rpid = self._read_pid(rec)
                if rpid: self.recovered_pid = self.recovered_pid or rpid
                else: self.recovered_pending = True
                _rmtree(rec)
        _atomic_write(self.path / "pid", f"{my_pid}\n")
        self.held = True
        return True

    def release(self) -> None:
        if self.held and self._read_pid(self.path) == str(os.getpid()): _rmtree(self.path)
        self.held = False

# --- Manual-Only Skill Preparation (fixes CE-3, CE-4, CE-5) -----------------

def _strict_yaml(text: str):
    """Parse YAML, rejecting duplicate keys. Raises yaml.YAMLError."""
    yaml = _get_yaml()
    class _UL(yaml.SafeLoader): pass
    def _cmap(loader, node):
        mp = {}
        for kn, vn in node.value:
            k = loader.construct_object(kn)
            if k in mp: raise yaml.constructor.ConstructorError(None, None, f"duplicate key: {k!r}", kn.start_mark)
            mp[k] = loader.construct_object(vn)
        return mp
    _UL.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _cmap)
    return yaml.load(text, Loader=_UL)

def _parses_to(text: str, want: dict) -> bool:
    try: return _strict_yaml(text) == want
    except Exception: return False

def patch_manual_skill_md(text: str) -> str | None:
    cr = "\r\n" if "\r\n" in text else "\n"
    m = FRONT_MATTER_RE.match(text)
    if not m: return None
    try: data = _strict_yaml(m.group(1))
    except Exception: return None
    if not isinstance(data, dict): return None
    if data.get("disable-model-invocation") is True: return text
    want = {**data, "disable-model-invocation": True}
    fm = m.group(1).splitlines()
    i = next((i for i, l in enumerate(fm) if re.match(r"^disable-model-invocation\s*:", l)), None)
    if i is None: fm.append("disable-model-invocation: true")
    else: fm[i] = "disable-model-invocation: true"
    trail = cr if m.group(0).endswith(("\n", "\r\n")) else ""
    for body in (cr.join(fm), _get_yaml().safe_dump(want, sort_keys=False, allow_unicode=True).rstrip("\n").replace("\n", cr)):
        if _parses_to(body, want): return f"---{cr}{body}{cr}---{trail}{text[m.end():]}"
    return None

def _patch_policy_lines(lines: list[str]) -> list[str]:
    flag = "allow_implicit_invocation: false"
    pi = next((i for i, l in enumerate(lines) if re.match(r"^policy\s*:", l)), None)
    if pi is None: return lines + ["policy:", "  " + flag]
    if re.match(r"^policy\s*:\s*\{\s*\}\s*(?:#.*)?$", lines[pi]): return lines[:pi] + ["policy:", "  " + flag] + lines[pi + 1:]
    ind = None
    for j in range(pi + 1, len(lines)):
        l = lines[j]
        if not l.strip() or l.lstrip().startswith("#"): continue
        if not l[0].isspace(): break
        cur = len(l) - len(l.lstrip())
        ind = cur if ind is None else ind
        if cur == ind and re.match(r"^\s+allow_implicit_invocation\s*:", l): return lines[:j] + [" " * ind + flag] + lines[j + 1:]
    return lines[:pi + 1] + [" " * (ind or 2) + flag] + lines[pi + 1:]

def patch_manual_openai_yaml(text: str | None) -> str | None:
    if text is None: return "policy:\n  allow_implicit_invocation: false\n"
    cr = "\r\n" if "\r\n" in text else "\n"
    try: data = _strict_yaml(text) if text.strip() else {}
    except Exception: return None
    data = {} if data is None else data
    if not isinstance(data, dict): return None
    pol = data.get("policy")
    if pol is not None and not isinstance(pol, dict): return None
    if isinstance(pol, dict) and pol.get("allow_implicit_invocation") is False: return text
    want = {**data, "policy": {**(pol or {}), "allow_implicit_invocation": False}}
    # Keep comments with a line edit; fall back to a full dump when the edit does not parse to the exact mapping.
    for out in (cr.join(_patch_policy_lines(text.splitlines())) + cr,
                _get_yaml().safe_dump(want, sort_keys=False, allow_unicode=True).replace("\n", cr)):
        if _parses_to(out, want): return out
    return None

def prepare_manual_skill(skill: str, source_path: Path, work_root: Path) -> tuple[Path | None, str | None]:
    prepared = work_root / "manual" / skill
    copy_dir_replace(source_path, prepared)
    md, agents, oai = prepared / "SKILL.md", prepared / "agents", prepared / "agents/openai.yaml"
    # The copy keeps symlinks: refuse any link on an edit path, so no write can leave the prepared copy.
    if any(p.is_symlink() for p in (md, agents, oai)) or (agents.exists() and not agents.is_dir()):
        return None, f"manual-only skill {skill} has a symlink or non-directory on SKILL.md or agents/openai.yaml; refusing to edit"
    patched = patch_manual_skill_md(md.read_text(encoding="utf-8"))
    if patched is None: return None, f"manual-only skill {skill} has invalid SKILL.md frontmatter"
    oai_out = patch_manual_openai_yaml(oai.read_text(encoding="utf-8") if oai.is_file() else None)
    if oai_out is None: return None, f"failed to update agents/openai.yaml for manual-only skill {skill}"
    _atomic_write(md, patched); _atomic_write(oai, oai_out)
    return prepared, None

# --- Distribute Phase (sync-skill-surfaces) ---------------------------------

def _read_marker(marker: Path) -> tuple[str, str, str]:
    try: ls = marker.read_text(encoding="utf-8").splitlines()
    except OSError: return "", "", ""
    return tuple((ls[i].strip() if i < len(ls) else "") for i in range(3))

def _resolve_skill(repo: Path, skill: str) -> tuple[str | None, Path | None, str | None]:
    for sid, sub in (("repo-claude", "skills"), ("repo-codex", "codex-skills")):
        if (repo / sub / skill / "SKILL.md").is_file(): return sid, repo / sub / skill, None
    other = repo / "other-skills"
    valid = [d / skill for d in (sorted(other.iterdir(), key=lambda p: p.name) if other.is_dir() else [])
             if d.is_dir() and (d / skill / "SKILL.md").is_file()]
    if len(valid) == 1: return valid[0].parent.name, valid[0], None
    if len(valid) > 1: return None, None, f"ambiguous skill {skill} resolves to: {' '.join(map(str, valid))}"
    return None, None, f"matrix selects {skill} but no tracked source directory resolves it"

def run_distribute(args: list[str], *, repo_root: Path | None = None,
                   home: Path | None = None, tmpdir: Path | None = None) -> tuple[int, dict | None, str, str]:
    mode, json_out = "reconcile", False
    for a in args:
        if a == "--check": mode = "check"
        elif a == "--json": json_out = True
        elif a in ("-h", "--help"): return 0, None, "Usage: sync-skill-surfaces.sh [--check] [--json]\n", ""
        else: return 2, None, "", f"invalid argument: {a}\n"

    repo, home_dir, tmp_base = repo_root or _default_repo_root(), home or _home(), tmpdir or _tmpdir()
    doc: dict = {"schemaVersion": 1, "mode": mode, "status": "failed",
                 "plan": [], "drift": [], "changes": [], "skipped": [], "errors": [], "warnings": []}

    def fin(status: str, rc: int):
        doc["status"] = status
        if json_out: return rc, doc, json.dumps(doc, indent=2) + "\n", ""
        out_l = ([f"Skill surface {mode}: {status}"]
                 + [f"- {d['action']} {d['skill']} on {d['destination']} ({d['reason']})" for d in doc["drift"]]
                 + [f"- {c['action']} {c['skill']} on {c['destination']}" for c in doc["changes"]])
        err_l = [f"warning: {w['message']}" for w in doc["warnings"]] + [f"error: {e}" for e in doc["errors"]]
        return rc, doc, "\n".join(out_l) + "\n", ("\n".join(err_l) + "\n" if err_l else "")

    lock = TopologyLock(tmp_base)
    if not lock.acquire():
        doc["errors"].append(lock.error or "could not acquire topology lock"); return fin("failed", 1)
    work = Path(tempfile.mkdtemp(prefix="agent-scripts-distribute-", dir=str(tmp_base)))
    try:
        if lock.recovered_pid: doc["warnings"].append({"message": f"recovered stale topology lock held by PID {lock.recovered_pid}"})
        elif lock.recovered_pending: doc["warnings"].append({"message": "recovered stale topology lock with no recorded PID"})

        mpath = repo / "agent-tooling/skills-matrix.md"
        if not mpath.is_file():
            doc["errors"].append("skills matrix is missing: agent-tooling/skills-matrix.md"); return fin("failed", 1)

        rows = [(p[1].strip("`"), p[4], p[5]) for l in mpath.read_text(encoding="utf-8").splitlines()
                if re.match(r"^\|\s*`", l) and len(p := [x.strip() for x in l.split("|")]) >= 6 and p[3] == "skill"]
        invalid, seen, dups = not rows, set(), set()
        if not rows: doc["errors"].append("skills matrix contains no skill rows")
        for sk, cl, cx in rows:
            if not SKILL_NAME_RE.match(sk): doc["errors"].append(f"invalid skill name in matrix: {sk}"); invalid = True
            if cl not in ("Y", "N") or cx not in ("Y", "N"): doc["errors"].append(f"invalid selection for matrix skill {sk}: Claude={cl} Codex={cx}"); invalid = True
            if sk in seen: dups.add(sk)
            seen.add(sk)
        for dup in sorted(dups): doc["errors"].append(f"duplicate skill row in matrix: {dup}"); invalid = True

        manual: set[str] = set()
        mlist = repo / "agent-tooling/manual-only-skills.txt"
        if mlist.is_file():
            for raw in mlist.read_text(encoding="utf-8").splitlines():
                ln = raw.split("#", 1)[0].strip()
                if not ln: continue
                if not SKILL_NAME_RE.match(ln): doc["errors"].append(f"invalid skill name in manual-only-skills.txt: {ln}"); invalid = True
                else: manual.add(ln)
        if invalid: return fin("invalid", 2)

        surfaces = {"claude": home_dir / ".claude/skills", "codex": home_dir / ".agents/skills"}
        roots_safe = True
        for root in surfaces.values():
            if root.is_symlink(): doc["errors"].append(f"refusing symlinked skill surface root: {root}"); roots_safe = False
            elif root.exists() and not root.is_dir(): doc["errors"].append(f"skill surface root is not a directory: {root}"); roots_safe = False

        desired: dict[str, list[tuple[str, str, Path, Path]]] = {"claude": [], "codex": []}
        selected: dict[str, set[str]] = {"claude": set(), "codex": set()}
        for sk, cl, cx in rows:
            dests = [d for d, f in (("claude", cl), ("codex", cx)) if f == "Y"]
            for d in dests: selected[d].add(sk)
            if not dests: doc["plan"].append({"sourceId": "matrix", "skill": sk, "sourcePath": "", "destinations": []}); continue
            sid, spath, rerr = _resolve_skill(repo, sk)
            if rerr or spath is None or sid is None:
                doc["errors"].append(rerr or f"unresolved skill: {sk}")
                doc["plan"].append({"sourceId": "unresolved", "skill": sk, "sourcePath": "", "destinations": dests}); continue
            eff = spath
            if sk in manual:
                eff, merr = prepare_manual_skill(sk, spath, work)
                if merr or eff is None:
                    doc["errors"].append(merr or f"manual skill error: {sk}")
                    doc["plan"].append({"sourceId": "unresolved", "skill": sk, "sourcePath": "", "destinations": dests}); continue
            doc["plan"].append({"sourceId": sid, "skill": sk, "sourcePath": str(spath), "destinations": dests})
            for d in dests: desired[d].append((sk, sid, spath, eff))

        if roots_safe:
            hcache: dict[Path, str] = {}
            get_hash = lambda p: hcache.setdefault(p, hash_copy_dir(p))
            skipped_k, drift_k = set(), set()
            for dest, root in surfaces.items():
                for sk, sid, spath, eff in desired[dest]:
                    t = root / sk
                    if t.is_symlink():
                        doc["errors"].append(f"symlinked skill surface entry blocks selected skill {sk} on {dest}: {t}")
                        doc["skipped"].append({"skill": sk, "destination": dest, "reason": "symlink"}); skipped_k.add((sk, dest)); continue
                    if not t.is_dir():
                        r = "changed" if (t.exists() or t.is_symlink()) else "missing"
                        doc["drift"].append({"sourceId": sid, "skill": sk, "destination": dest, "reason": r, "action": "install"}); drift_k.add((sk, dest)); continue
                    mk = t / ".agent-scripts-copy"
                    if not mk.is_file():
                        if copy_is_adoptable(spath, t) or copy_is_adoptable(eff, t):
                            doc["drift"].append({"sourceId": sid, "skill": sk, "destination": dest, "reason": "unmarked", "action": "install"}); drift_k.add((sk, dest))
                        else:
                            doc["errors"].append(f"unmarked directory blocks selected skill {sk} on {dest}: {t}")
                            doc["skipped"].append({"skill": sk, "destination": dest, "reason": "unmarked-directory"}); skipped_k.add((sk, dest))
                        continue
                    rsrc, own, shash = _read_marker(mk)
                    if own not in MANAGED_OWNERS:
                        doc["errors"].append(f"foreign-owned directory blocks selected skill {sk} on {dest}: {t}")
                        doc["skipped"].append({"skill": sk, "destination": dest, "reason": "other-owner"}); skipped_k.add((sk, dest)); continue
                    if own == "skill-matrix" and rsrc == str(spath) and shash and shash == get_hash(eff) and shash == get_hash(t): continue
                    doc["drift"].append({"sourceId": sid, "skill": sk, "destination": dest, "reason": "changed", "action": "install"}); drift_k.add((sk, dest))

                for e in (sorted(root.iterdir(), key=lambda p: p.name) if root.is_dir() else []):
                    nm = e.name
                    if e.is_symlink():
                        if (nm, dest) not in skipped_k and (nm, dest) not in drift_k:
                            doc["skipped"].append({"skill": nm, "destination": dest, "reason": "symlink"}); skipped_k.add((nm, dest))
                            doc["warnings"].append({"message": f"preserving symlink on {dest}: {nm}"})
                        continue
                    if not e.is_dir(): continue
                    _, own, _ = _read_marker(e / ".agent-scripts-copy")
                    if own in MANAGED_OWNERS:
                        if nm not in selected[dest]:
                            doc["drift"].append({"sourceId": "matrix", "skill": nm, "destination": dest, "reason": "unselected", "action": "remove"}); drift_k.add((nm, dest))
                    else:
                        sr = "other-owner" if own else "unmarked-directory"
                        if (nm, dest) not in skipped_k and (nm, dest) not in drift_k:
                            doc["skipped"].append({"skill": nm, "destination": dest, "reason": sr}); skipped_k.add((nm, dest))
                            doc["warnings"].append({"message": f"preserving {sr} on {dest}: {nm}"})

            if mode == "reconcile":
                for dest, root in surfaces.items():
                    root.mkdir(parents=True, exist_ok=True)
                    for sk, sid, spath, eff in desired[dest]:
                        if (sk, dest) in skipped_k or (sk, dest) not in drift_k: continue
                        if install_skill_copy(eff, root / sk, "skill-matrix", str(spath), precomputed_hash=get_hash(eff)):
                            doc["changes"].append({"sourceId": sid, "skill": sk, "destination": dest, "action": "installed"})
                        else: doc["errors"].append(f"failed to install {sk} on {dest}")
                    for d in doc["drift"]:
                        if d["destination"] == dest and d["action"] == "remove":
                            try: _rmtree(root / d["skill"], strict=True); doc["changes"].append({"sourceId": d["sourceId"], "skill": d["skill"], "destination": dest, "action": "removed"})
                            except OSError: doc["errors"].append(f"failed to remove unselected managed copy {d['skill']} on {dest}")

        if doc["errors"]: return fin("failed", 1)
        if mode == "check" and doc["drift"]: return fin("drift", 1)
        return fin("clean" if mode == "check" else "reconciled", 0)
    finally:
        lock.release(); _rmtree(work)

# --- Staging & Well-Known Sources (fixes CE-16 & CE-17) ---------------------

def source_cache_dir(home: Path, source_id: str) -> Path:
    return home / ".cache/agent-scripts/source-clones" / source_id

def refresh_cached_clone(cache_dir: Path, repo_url: str, *, env: dict | None = None) -> bool:
    if (cache_dir / ".git").is_dir():
        r = _run(["git", "-C", str(cache_dir), "remote", "get-url", "origin"], env=env)
        if r.returncode == 0 and r.stdout.strip() == repo_url and _run(["git", "-C", str(cache_dir), "pull", "--ff-only", "--quiet"], env=env).returncode == 0:
            return True
    _rmtree(cache_dir); cache_dir.parent.mkdir(parents=True, exist_ok=True)
    return _run(["git", "clone", "--depth", "1", "--quiet", repo_url, str(cache_dir)], env=env).returncode == 0

def _dir_snapshot(root: Path, skip: frozenset[str]) -> dict[str, tuple[str, bytes | str]] | None:
    if not root.is_dir(): return None
    snap: dict[str, tuple[str, bytes | str]] = {}
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in skip]
        for d in [d for d in dns if (Path(dp) / d).is_symlink()]:  # record the link target, as hash_copy_dir does
            dns.remove(d); snap[os.path.relpath(Path(dp) / d, root).replace(os.sep, "/")] = ("l", os.readlink(Path(dp) / d))
        for fn in fns:
            if fn in skip: continue
            full = Path(dp) / fn; rel = os.path.relpath(full, root).replace(os.sep, "/")
            if full.is_symlink(): snap[rel] = ("l", os.readlink(full))
            elif full.is_file(): snap[rel] = ("f", full.read_bytes())
    return snap

def copy_contents_match(src: Path, dst: Path) -> bool:
    skip = frozenset({".agent-scripts-copy", ".agent-scripts-copy-source", ".git"})
    a, b = _dir_snapshot(src, skip), _dir_snapshot(dst, skip)
    return a is not None and b is not None and a == b

def install_stage_tree(src: Path, dst: Path) -> bool:
    if not src.is_dir(): _warn(f"missing source: {src}"); return False
    if dst.is_symlink(): dst.unlink()
    elif dst.exists() and not dst.is_dir(): _warn(f"not a directory or symlink, refusing to replace: {dst}"); return False
    copy_dir_replace(src, dst, exclude_git=True)
    for m in (".agent-scripts-copy", ".agent-scripts-copy-source"): (dst / m).unlink(missing_ok=True)
    return True

def inspect_stage_tree(src: Path, dst: Path) -> tuple[str, str]:
    if dst.is_symlink() or (dst.exists() and not dst.is_dir()): return "foreign", "unowned"
    if not dst.exists(): return "absent", "missing"
    if (dst / ".agent-scripts-copy").is_file() or (dst / ".agent-scripts-copy-source").is_file(): return "drift", "legacy-marker"
    return ("present", "managed") if copy_contents_match(src, dst) else ("drift", "content-mismatch")

class _HttpsOnlyRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.lower().startswith("https://"): raise ValueError(f"refusing non-HTTPS redirect to {newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)

_WK_OPENER = urllib.request.build_opener(_HttpsOnlyRedirect)
_WK_OPENER.addheaders = [("User-Agent", "agent-scripts/1.0")]  # some hosts (metrix.bar) answer 403 to the default Python-urllib agent
WK_MAX_ENTRIES, WK_MAX_BYTES = 1000, 25 * 1024 * 1024
WK_MAX_TAR_STREAM = 26 * 1024 * 1024  # file data plus headers, PAX/GNU records, and padding

class _CappedReader:
    """Decompressed tar stream that fails past `cap` bytes, so tarfile metadata reads stay bounded too."""
    def __init__(self, f, cap: int): self.f, self.cap = f, cap
    def _check(self, pos: int) -> None:
        if pos > self.cap: raise ValueError(f"archive stream exceeds {self.cap} bytes")
    def read(self, n: int = -1) -> bytes:
        room = self.cap - self.f.tell() + 1
        data = self.f.read(room if n is None or n < 0 else min(n, room)); self._check(self.f.tell()); return data
    def seek(self, off: int, whence: int = 0) -> int:
        tgt = off if whence == 0 else self.f.tell() + off
        if whence not in (0, 1): raise io.UnsupportedOperation("seek")
        self._check(tgt); return self.f.seek(tgt)
    def tell(self) -> int: return self.f.tell()

def _open_decompressed(archive: Path):
    """Return (stream, compressed): a gzip, bzip2, or xz stream is always a tar candidate."""
    import gzip, bz2, lzma
    with open(archive, "rb") as fh: head = fh.read(6)
    for magic, opener in ((b"\x1f\x8b", gzip.open), (b"BZh", bz2.open), (b"\xfd7zXZ", lzma.open)):
        if head.startswith(magic): return opener(archive, "rb"), True
    return open(archive, "rb"), False

def _well_known_get(url: str, out: Path, origin: str = "") -> None:
    # An https origin fetches only https; file:// payloads are fixtures and need a file:// origin.
    want = "file://" if origin.startswith("file://") else "https://"
    if not url.startswith(want): raise ValueError(f"disallowed URL scheme: {url}")
    with _WK_OPENER.open(url, timeout=60) as resp:
        data = resp.read(10_485_761)
        if len(data) > 10_485_760: raise ValueError(f"response exceeds 10 MiB: {url}")
    out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(data)

def _check_archive_path(name: str, url: str) -> list[str]:
    norm = name.replace("\\", "/")
    parts = [p for p in norm.split("/") if p not in ("", ".")]
    # A drive or stream (":") in any component can reset a Windows path mid-way.
    if norm.startswith("/") or any(p == ".." or ":" in p for p in parts): raise ValueError(f"unsafe path in archive {url}: {name}")
    return parts

def unpack_well_known_archive(archive: Path, skill_dir: Path, url: str, stream_cap: int = WK_MAX_TAR_STREAM) -> None:
    """Validate every member and bound sizes before reading payloads; extract only after all pass."""
    entries: list[tuple[Path, bytes, int | None]] = []
    total, count = 0, 0
    def take(parts: list[str], size: int, read, mode: int | None) -> None:
        nonlocal total
        if size > WK_MAX_BYTES - total: raise ValueError(f"archive {url} unpacks to more than 25 MiB")
        data = read(WK_MAX_BYTES - total + 1); total += len(data)
        if total > WK_MAX_BYTES: raise ValueError(f"archive {url} unpacks to more than 25 MiB")
        entries.append((Path(*parts), data, mode))
    def counted() -> None:
        nonlocal count
        count += 1
        if count > WK_MAX_ENTRIES: raise ValueError(f"archive {url} has more than {WK_MAX_ENTRIES} entries")
    # Tar first, as the old lib-staging.sh did: the ZIP probe finds any end record near the end of the file,
    # so a tar (stored gzip blocks included) that carries a .zip asset would look like a ZIP. Only input that does
    # not open as a tar and is not compressed falls back to ZIP; a tar rejected later never does.
    raw, compressed = _open_decompressed(archive)
    with raw:
        try: tf = tarfile.open(fileobj=_CappedReader(raw, stream_cap), mode="r:")
        except (tarfile.ReadError, OSError, EOFError) as exc:
            if compressed or not zipfile.is_zipfile(archive): raise ValueError(f"cannot read archive {url}: {exc}") from None
            tf = None
        if tf is not None:
            with tf:
                for m in tf:  # iterate lazily: stop at the entry limit, not after a full inventory
                    counted(); parts = _check_archive_path(m.name, url)
                    if m.issym() or m.islnk(): raise ValueError(f"archive {url} contains links")
                    if m.isdir() or not parts: continue
                    if not m.isfile(): raise ValueError(f"archive {url} contains unsupported entry")
                    fh = tf.extractfile(m)
                    take(parts, m.size, fh.read if fh else (lambda n: b""), m.mode & 0o777)
    if tf is None:
        with zipfile.ZipFile(archive, "r") as zf:
            infos = zf.infolist()
            if len(infos) > WK_MAX_ENTRIES: raise ValueError(f"archive {url} has more than {WK_MAX_ENTRIES} entries")
            for info in infos:
                parts = _check_archive_path(info.filename, url)
                if stat.S_ISLNK(info.external_attr >> 16): raise ValueError(f"archive {url} contains links")
                if info.is_dir() or not parts: continue
                with zf.open(info) as fh: take(parts, info.file_size, fh.read, ((info.external_attr >> 16) & 0o777) or None)
    if not any(rel == Path("SKILL.md") for rel, _, _ in entries): raise ValueError(f"archive {url} has no SKILL.md at its root")
    unpack = skill_dir.parent / f"{skill_dir.name}.unpack"
    _rmtree(unpack); unpack.mkdir(parents=True, exist_ok=True)
    root = unpack.resolve()
    for rel, data, mode in entries:
        dest = unpack / rel
        if not _within(dest.resolve(), root) or dest.resolve() == root: _rmtree(unpack); raise ValueError(f"unsafe path in archive {url}: {rel}")
        dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(data)
        if mode is not None and (mode & 0o111): os.chmod(dest, mode)
    _rmtree(skill_dir); os.replace(unpack, skill_dir)

def fetch_well_known_skills(origin: str, dest: Path) -> None:
    origin = origin.rstrip("/"); dest.mkdir(parents=True, exist_ok=True)
    idx_p = dest / ".index.json"
    _well_known_get(f"{origin}/.well-known/agent-skills/index.json", idx_p, origin)
    skills = json.loads(idx_p.read_text(encoding="utf-8")).get("skills")
    if not isinstance(skills, list) or not skills: raise ValueError("index lists no skills")
    seen: set[str] = set()
    for e in skills:
        nm, et, url, dig = e.get("name", ""), e.get("type", ""), e.get("url", ""), e.get("digest", "")
        if not isinstance(nm, str) or not SKILL_NAME_RE.match(nm): raise ValueError(f"invalid skill name: {nm}")
        if nm in seen: raise ValueError(f"duplicate skill name: {nm}")
        seen.add(nm)
        if et not in ("skill-md", "archive"): raise ValueError(f"unsupported entry type for {nm}: {et}")
        if not isinstance(dig, str) or not dig.startswith("sha256:"): raise ValueError(f"missing sha256 digest for {nm}")
        surl = url if "://" in url else (f"{origin}{url}" if url.startswith("/") else f"{origin}/.well-known/agent-skills/{url}")
        art = dest / f".artifact-{nm}"
        _well_known_get(surl, art, origin)
        if "sha256:" + hashlib.sha256(art.read_bytes()).hexdigest() != dig: raise ValueError(f"digest mismatch for {nm}")
        sdir = dest / nm
        if et == "skill-md":
            sdir.mkdir(parents=True, exist_ok=True); os.replace(art, sdir / "SKILL.md")
            base, cnt = surl.rsplit("/", 1)[0], 0
            while True:
                refs = {r for md in sdir.rglob("*.md") for r in LOOSE_REF_RE.findall(md.read_text(encoding="utf-8", errors="replace"))}
                new = [r for r in sorted(refs) if not (sdir / r).exists()]
                if not new: break
                for ref in new:
                    cnt += 1
                    if cnt > 200: raise ValueError(f"more than 200 files linked from {surl}")
                    _well_known_get(f"{base}/{ref}", sdir / ref, origin)
        else:
            unpack_well_known_archive(art, sdir, surl); art.unlink(missing_ok=True)

def _write_source_json(staging_root: Path, key: str, payload: dict) -> bool:
    sj = staging_root / ".source.json"
    if sj.is_file():
        try:
            cur = json.loads(sj.read_text(encoding="utf-8"))
            if cur.get("repo") == payload["repo"] and cur.get(key) == payload[key]: return True
        except Exception: pass
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    _atomic_write(sj, json.dumps({**payload, "syncedAt": now}, indent=2) + "\n")
    return True

def write_staging_source_json(staging_root: Path, repo: str, clone_dir: Path) -> bool:
    r = _run(["git", "-C", str(clone_dir), "rev-parse", "HEAD"])
    commit = r.stdout.strip() if r.returncode == 0 else ""
    return bool(commit) and _write_source_json(staging_root, "commit", {"repo": repo, "commit": commit})

def write_well_known_source_json(staging_root: Path, origin: str, fetch_root: Path) -> bool:
    idx = json.loads((fetch_root / ".index.json").read_text(encoding="utf-8"))
    return _write_source_json(staging_root, "digests", {"repo": origin, "digests": {s["name"]: s["digest"] for s in idx["skills"]}})

# --- Acquire Phase (update-skill-topology) ----------------------------------

def validate_sources_doc(data: object) -> bool:
    if not isinstance(data, dict) or data.get("version") != 2: return False
    srcs = data.get("sources")
    if not isinstance(srcs, list) or not srcs: return False
    ids = [s.get("id") for s in srcs if isinstance(s, dict)]
    if len(ids) != len(srcs) or len(set(ids)) != len(ids): return False
    for s in srcs:
        if not isinstance(s.get("id"), str) or not SKILL_NAME_RE.match(s["id"]): return False
        if s.get("classification") not in ("source-only", "npx-only", "plugin-claude-only", "dual-plugin"): return False
        if "wellKnown" in s:
            if "repo" in s or s["classification"] != "source-only" or "staging" not in s or not isinstance(s["wellKnown"], str) or not WELLKNOWN_RE.match(s["wellKnown"]): return False
        elif not isinstance(s.get("repo"), str) or not REPO_RE.match(s["repo"]): return False
        if "staging" in s and (not isinstance(s["staging"], str) or not SKILL_NAME_RE.match(s["staging"]) or s.get("discovery") not in ("flat", "recursive") or "subroot" not in s): return False
        if "plugin" in s:
            pl = s["plugin"]
            if not isinstance(pl, dict) or not isinstance(pl.get("name"), str) or not isinstance(pl.get("marketplaces"), dict): return False
            if "codexUpgrade" in pl and pl["codexUpgrade"] != "manual": return False
    return True

def run_acquire(args: list[str], *, repo_root: Path | None = None, home: Path | None = None,
                tmpdir: Path | None = None, env: dict | None = None) -> tuple[int, dict | None, str, str]:
    mode, json_out = "reconcile", False
    for a in args:
        if a == "--check": mode = "check"
        elif a == "--json": json_out = True
        elif a in ("-h", "--help"): return 0, None, "Usage: update-skill-topology.sh [--check] [--json]\n", ""
        else: return 2, None, "", f"invalid argument: {a}\n"

    repo, home_dir, tmp_base = repo_root or _default_repo_root(), home or _home(), tmpdir or _tmpdir()
    doc: dict = {"schemaVersion": 2, "mode": mode, "status": "failed",
                 "sources": [], "drift": [], "changes": [], "decisions": [], "errors": [], "warnings": []}

    def fin(status: str, rc: int):
        doc["status"] = status
        if json_out: return rc, doc, json.dumps(doc, indent=2) + "\n", ""
        out_l = ([f"Skill acquire {mode}: {status}"]
                 + [f"- {d['action']} {d['skill']} in staging ({d['reason']})" for d in doc["drift"]]
                 + [f"- {c['action']} {c['skill']} in {c['sourceId']} staging" for c in doc["changes"]]
                 + [f"decision: {d['message']}" for d in doc["decisions"]])
        err_l = [f"warning: {w['message']}" for w in doc["warnings"]] + [f"error: {e}" for e in doc["errors"]]
        return rc, doc, "\n".join(out_l) + "\n", ("\n".join(err_l) + "\n" if err_l else "")

    lock = TopologyLock(tmp_base)
    if not lock.acquire():
        doc["errors"].append(lock.error or "could not acquire topology lock"); return fin("failed", 1)
    work = Path(tempfile.mkdtemp(prefix="agent-scripts-acquire-", dir=str(tmp_base)))
    try:
        if lock.recovered_pid: doc["warnings"].append({"message": f"recovered stale topology lock held by PID {lock.recovered_pid}"})
        elif lock.recovered_pending: doc["warnings"].append({"message": "recovered stale topology lock with no recorded PID"})

        spath = repo / "agent-tooling/sources.json"
        if not spath.is_file(): doc["errors"].append("sources list is missing: agent-tooling/sources.json"); return fin("failed", 2)
        try: sdoc = json.loads(spath.read_text(encoding="utf-8"))
        except Exception: sdoc = None
        if not validate_sources_doc(sdoc): doc["errors"].append("invalid sources list: agent-tooling/sources.json"); return fin("invalid", 2)

        ls = _run(["git", "-C", str(repo), "ls-files", "--", "skills"], env=env)
        if ls.returncode != 0: doc["errors"].append(f"cannot list tracked mirror skills: {ls.stderr.strip()}"); return fin("failed", 1)
        mirrors = {p.split("/")[1] for p in ls.stdout.splitlines() if len(p.split("/")) == 3 and p.endswith("/SKILL.md")}

        for src in sorted((s for s in sdoc["sources"] if "staging" in s), key=lambda s: s["id"]):
            sid, cls, staging, disc = src["id"], src["classification"], src["staging"], src["discovery"]
            wk, rurl = src.get("wellKnown", ""), (f"https://github.com/{src['repo']}.git" if src.get("repo") else "")
            sroot = repo / "other-skills" / staging
            def fail_src(msg: str, cnt: int = 0):
                doc["errors"].append(msg); doc["sources"].append({"id": sid, "classification": cls, "inventoryCount": cnt, "result": "failed"})
            if wk:
                cdir = work / "wellknown" / sid
                try: fetch_well_known_skills(wk, cdir)
                except Exception as exc: fail_src(f"source {sid} fetch failed: {wk}: {exc}"); continue
            elif mode == "check":
                cdir = work / "clones" / sid
                if not (cdir / ".git").is_dir() and _run(["git", "clone", "--depth", "1", "--quiet", rurl, str(cdir)], env=env).returncode != 0:
                    fail_src(f"source {sid} clone failed: {rurl}"); continue
            else:
                cdir = source_cache_dir(home_dir, sid)
                if not refresh_cached_clone(cdir, rurl, env=env): fail_src(f"source {sid} clone refresh failed: {rurl}"); continue

            root_dir = cdir / src["subroot"] if src.get("subroot") else cdir
            if not root_dir.is_dir(): fail_src(f"source {sid} inventory root missing: {root_dir}"); continue
            creal = cdir.resolve()
            if root_dir.is_symlink() or not _within(root_dir.resolve(), creal): fail_src(f"source {sid} inventory root leaves the clone: {root_dir}"); continue
            sfs = sorted(
                (p for p in root_dir.rglob("SKILL.md") if p.is_file() and ".git" not in p.parts) if disc == "recursive"
                else (p / "SKILL.md" for p in root_dir.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()),
                key=lambda p: str(p).encode("utf-8"),
            )
            inv, sfail = [], False
            for sf in sfs:
                sk = sf.parent.name
                # copytree follows a linked root: a linked skill directory could stage files from outside the clone.
                if sf.parent.is_symlink() or not _within(sf.parent.resolve(), creal):
                    doc["errors"].append(f"source {sid} skill directory leaves the clone: {sk}"); sfail = True
                elif not SKILL_NAME_RE.match(sk): doc["errors"].append(f"source {sid} returned an invalid inventory skill: {sk}"); sfail = True
                elif sk not in mirrors: inv.append((sk, sf.parent))
            if sfail:  # stop before any write: a rejected inventory must not prune staging or advance provenance
                doc["sources"].append({"id": sid, "classification": cls, "inventoryCount": len(inv), "result": "failed"}); continue
            if not inv: fail_src(f"source {sid} inventory is empty"); continue
            if len({k for k, _ in inv}) != len(inv): fail_src(f"source {sid} inventory contains duplicate skill names", len(inv)); continue

            chg = drf = False
            inv_names = {k for k, _ in inv}
            for sk, rdir in inv:
                st, dt = inspect_stage_tree(rdir, sroot / sk)
                if st == "present": continue
                if st in ("absent", "drift"):
                    act, pl = ("installed", "install") if st == "absent" else ("updated", "update")
                    if mode == "check": doc["drift"].append({"sourceId": sid, "skill": sk, "reason": dt, "action": pl}); drf = True
                    elif install_stage_tree(rdir, sroot / sk): doc["changes"].append({"sourceId": sid, "skill": sk, "action": act}); chg = True
                    else: doc["errors"].append(f"source {sid} failed to stage {sk}"); sfail = True
                else: doc["errors"].append(f"source {sid} refusing unsafe staging adoption: {sk} ({dt})"); sfail = True

            for e in (sorted(sroot.iterdir(), key=lambda p: p.name) if sroot.is_dir() else []):
                if not (e.is_dir() and (e / "SKILL.md").is_file()) or e.name in inv_names: continue
                if mode == "check": doc["drift"].append({"sourceId": sid, "skill": e.name, "reason": "orphan", "action": "remove"}); drf = True
                else:
                    try: _rmtree(e, strict=True); doc["changes"].append({"sourceId": sid, "skill": e.name, "action": "removed"}); chg = True
                    except OSError: doc["errors"].append(f"source {sid} failed to remove orphaned staged skill: {e.name}"); sfail = True

            if mode != "check":
                if not remove_gitignore_block(repo / ".gitignore", sid) or not remove_gitignore_block(repo / ".gitignore", staging):
                    doc["errors"].append(f"source {sid} has an invalid .gitignore block; fix it by hand"); sfail = True
                if not sfail and not (write_well_known_source_json(sroot, wk, cdir) if wk else write_staging_source_json(sroot, rurl, cdir)):
                    doc["errors"].append(f"source {sid} could not record staging provenance"); sfail = True
            doc["sources"].append({"id": sid, "classification": cls, "inventoryCount": len(inv),
                                   "result": "failed" if sfail else ("changed" if chg else ("drift" if drf else "clean"))})

        lfile = home_dir / ".agents/.skill-lock.json"
        if lfile.is_file():
            try:
                ld = json.loads(lfile.read_text(encoding="utf-8"))
                smap = ld.get("skills", {}) if isinstance(ld, dict) else None
                if not isinstance(ld, dict) or not isinstance(smap, dict): raise ValueError
            except Exception: doc["errors"].append(f"invalid skills lock: {lfile}")
            else:
                known = {r for s in sdoc["sources"] if s.get("classification") == "npx-only" for r in ([s["repo"]] if s.get("repo") else []) + s.get("retiredRepos", [])}
                for sk, v in smap.items():
                    ls_src = v if isinstance(v, str) else (v.get("source", "") if isinstance(v, dict) else "")
                    code, msg = (("legacy-npx-lock-entry", f"skills lock entry {sk} still belongs to known npx source {ls_src}; remove it deliberately")
                                 if ls_src in known else ("unknown-npx-lock-source", f"skills lock entry {sk} belongs to unknown npx source {ls_src}"))
                    doc["decisions"].append({"code": code, "skill": sk, "lockSource": ls_src, "message": msg})

        if doc["errors"]: return fin("failed", 1)
        if doc["decisions"]: return fin("decision-required", 3)
        if mode == "check" and doc["drift"]: return fin("drift", 1)
        return fin("clean" if mode == "check" else "reconciled", 0)
    finally:
        lock.release(); _rmtree(work)

# --- Skills Matrix Generator (fixes CE-18) ----------------------------------

def _parse_codex_enabled_plugins(p: Path) -> set[str]:
    if not p.is_file(): return set()
    raw = p.read_text(encoding="utf-8")
    if tomllib is not None:
        try:
            pl = tomllib.loads(raw).get("plugins", {})
            if isinstance(pl, dict): return {k for k, v in pl.items() if isinstance(v, dict) and v.get("enabled") is True}
        except Exception: pass
    enabled, cur = set(), None
    for line in raw.splitlines():
        s = line.strip()
        if not s or s.startswith("#"): continue
        m = re.match(r'^\[plugins\."([^"]+)"\]$', s)
        if m: cur = m.group(1)
        elif s.startswith("["): cur = None
        elif cur and re.match(r"^enabled\s*=\s*true(?:\s*(?:#.*)?)?$", s): enabled.add(cur)
    return enabled

def generate_skills_matrix(*, repo_root: Path | None = None, home: Path | None = None) -> str:
    repo, home_dir = repo_root or _default_repo_root(), home or _home()
    mpath = repo / "agent-tooling/skills-matrix.md"
    rows: dict[tuple[str, str], dict] = {}
    tok = lambda p: max(1, len(p.read_text(encoding="utf-8", errors="replace")) // 4)

    def staged_src(owner_root: Path) -> str:
        sj = owner_root / ".source.json"
        if sj.is_file():
            try:
                gh = _github_repo(json.loads(sj.read_text(encoding="utf-8")).get("repo", ""))
                if gh: return gh
            except Exception: pass
        return owner_root.name

    if mpath.is_file():
        for l in mpath.read_text(encoding="utf-8").splitlines():
            if not l.startswith("|"): continue
            ps = [x.strip() for x in l.split("|")]
            if len(ps) >= 7 and re.match(r"^`[^`]+`$", ps[1]) and ps[3] in ("skill", "plugin") and ps[4] in ("Y", "N") and ps[5] in ("Y", "N") and re.match(r"^~?[0-9]+$", ps[6]):
                rows[(ps[1][1:-1], ps[3])] = {"display": ps[1][1:-1], "source": ps[2], "delivery": ps[3], "claude": ps[4], "codex": ps[5], "tokens": ps[6].lstrip("~"), "ck": "", "xk": ""}

    def merge(disp, src, deliv, path, ck="", xk=""):
        cur = rows.get((disp, deliv))
        rows[(disp, deliv)] = {"display": disp, "source": src, "delivery": deliv, "claude": cur["claude"] if cur else "N",
                               "codex": cur["codex"] if cur else "N", "tokens": str(tok(path)), "ck": ck, "xk": xk}

    sreal = (repo / "other-skills").resolve() if (repo / "other-skills").exists() else None
    mirrors, staged = set(), set()
    for p in (sorted((repo / "skills").iterdir(), key=lambda x: x.name.encode()) if (repo / "skills").is_dir() else []):
        if not (p / "SKILL.md").is_file(): continue
        mirrors.add(p.name); src = UPSTREAM_MIRROR
        if sreal:
            try:
                rp = p.resolve()
                if len(rp.relative_to(sreal).parts) == 2: src = staged_src(rp.parent)
            except ValueError: pass
        merge(p.name, src, "skill", p / "SKILL.md")
    for p in (sorted((repo / "codex-skills").iterdir(), key=lambda x: x.name.encode()) if (repo / "codex-skills").is_dir() else []):
        if (p / "SKILL.md").is_file() and p.name not in mirrors: merge(p.name, SELF_REPO, "skill", p / "SKILL.md")
    for od in (sorted((repo / "other-skills").iterdir(), key=lambda x: x.name.encode()) if (repo / "other-skills").is_dir() else []):
        if not od.is_dir(): continue
        for p in sorted(od.iterdir(), key=lambda x: x.name.encode()):
            if (p / "SKILL.md").is_file() and p.name not in mirrors and p.name not in staged:
                staged.add(p.name); merge(p.name, staged_src(od), "skill", p / "SKILL.md")

    km_p = home_dir / ".claude/plugins/known_marketplaces.json"
    km = json.loads(km_p.read_text(encoding="utf-8")) if km_p.is_file() else {}
    croot = home_dir / ".claude/plugins/cache"
    if croot.is_dir():
        for mp in sorted(croot.iterdir(), key=lambda x: x.name):
            if not mp.is_dir(): continue
            for pl in sorted(mp.iterdir(), key=lambda x: x.name):
                if not pl.is_dir(): continue
                for ver in sorted(pl.iterdir(), key=lambda x: x.name):
                    if not ver.is_dir() or (ver / ".orphaned_at").exists(): continue
                    mds = sorted((Path(dp) / "SKILL.md" for dp, dns, fns in os.walk(ver, followlinks=True)
                                  if not dns.__setitem__(slice(None), sorted(d for d in dns if not d.startswith("."))) and "SKILL.md" in fns),
                                 key=lambda p: str(p).encode())
                    if not mds: continue
                    src = _github_repo(((km.get(mp.name) or {}).get("source") or {}).get("repo", "")) or mp.name
                    for md in mds:
                        nm = pl.name if md.parent == ver else md.parent.name
                        merge(nm if len(mds) == 1 else f"{pl.name}:{nm}", src, "plugin", md, f"{pl.name}@{mp.name}", pl.name)

    srows = sorted(rows.values(), key=lambda r: (r["display"].encode(), r["source"].encode(), r["delivery"].encode()))
    cs_p = home_dir / ".claude/settings.json"
    en_c = {k for k, v in (json.loads(cs_p.read_text(encoding="utf-8")).get("enabledPlugins") or {}).items() if v} if cs_p.is_file() else set()
    en_x = _parse_codex_enabled_plugins(home_dir / ".codex/config.toml")
    both = sum(1 for r in srows if r["claude"] == "Y" and r["codex"] == "Y")
    co = sum(1 for r in srows if r["claude"] == "Y" and r["codex"] == "N")
    xo = sum(1 for r in srows if r["claude"] == "N" and r["codex"] == "Y")
    tc, tx = both + co, both + xo
    cs, xs = collections.Counter(), collections.Counter()
    for r in srows:
        if r["claude"] == "Y": cs["always-on" if r["delivery"] == "skill" else ("enabled" if r["ck"] in en_c else "disabled")] += 1
        if r["codex"] == "Y": xs["always-on" if r["delivery"] == "skill" else ("enabled" if r["xk"] in en_x else "disabled")] += 1

    out = [
        "## Counts", "", "| Availability | Claude | Codex |", "|---|---|---|",
        f"| Total | {tc} | {tx} |", f"| Shared | {both} | {both} |", f"| Agent-only | {co} | {xo} |", "",
        "| Skill | Source | Type | Claude | Codex | ~Tokens |", "|---|---|---|---|---|---|",
        *[f"| `{r['display']}` | {r['source']} | {r['delivery']} | {r['claude']} | {r['codex']} | ~{r['tokens']} |" for r in srows],
        "", f"<!-- total={len(srows)} both={both} claude_only={co} codex_only={xo} total_claude={tc} total_codex={tx} -->",
        "", "## Enable-state", "",
        "Config truth on this machine, point-in-time (mutable — retoggling a plugin changes these). *Enabled/disabled* apply only to native plugin-delivered skills; selected plain copies have no toggle and count as *always-on*. Claude Code's `/skills` picker reports fewer because it lists only enabled, plugin-registered skills, while this is the full selected inventory.",
        "", "| State | Claude | Codex |", "|---|---|---|",
        f"| Enabled | {cs['enabled']} | {xs['enabled']} |", f"| Disabled | {cs['disabled']} | {xs['disabled']} |",
        f"| Always-on | {cs['always-on']} | {xs['always-on']} |", f"| Total | {sum(cs.values())} | {sum(xs.values())} |",
        "", "## Repos", "", "| Repo | URL |", "|---|---|",
        *[f"| `{s}` | {'https://github.com/' + gh if (gh := _github_repo(s)) else '?'} |" for s in sorted({r["source"] for r in srows}, key=lambda x: x.encode())],
    ]
    return "\n".join(out) + "\n"

# --- Privacy Guard (fixes CE-12..15) ----------------------------------------

def scan_privacy_records(records: list[tuple[str, int, str]], own_email: str = "") -> list[str]:
    own, hits = own_email.strip().lower(), []
    for path, ln, text in records:
        for m in HOME_PATH_RE.finditer(text):
            val = m.group(1)
            if val.replace("\\", "/").split("/")[-1] not in ALLOWED_HOME_NAMES:
                hits.append(f"{path}:{ln}: home path: {val}")
        for m in EMAIL_RE.finditer(text):
            val = m.group(0); low = val.lower()
            if (own and low == own) or ALLOW_EMAIL_RE.search(low): continue
            hits.append(f"{path}:{ln}: email: {val}")
    return hits

def _lf_lines(data: bytes | str) -> list[str]:
    """Split on LF only and drop one trailing CR: str.splitlines() also splits on U+2028/U+2029 and loses text."""
    text = data.decode("utf-8", errors="replace") if isinstance(data, bytes) else data
    return [l[:-1] if l.endswith("\r") else l for l in text.split("\n")]

def _parse_added_lines(diff: bytes | str) -> list[tuple[str, int, str]]:
    out, path, ln, left = [], "", 0, 0
    for line in _lf_lines(diff):
        if line.startswith("diff --git "): left = 0
        elif left == 0 and line.startswith("+++ "): path = line[6:]
        elif line.startswith("@@ "):
            if m := re.match(r"^@@ -[0-9,]+ \+([0-9]+)(?:,([0-9]+))?", line):
                ln, left = int(m.group(1)), int(m.group(2)) if m.group(2) is not None else 1
        elif left > 0 and line.startswith("+"):
            out.append((path, ln, line[1:])); ln += 1; left -= 1
    return out

def merge_new_records(head_recs: list[tuple[str, int, str]], parent_recs: list[tuple[str, int, str]]) -> list[tuple[str, int, str]]:
    pc, kept = collections.Counter((p, t) for p, _, t in parent_recs), []
    for p, ln, t in head_recs:
        if pc[(p, t)] > 0: kept.append((p, ln, t)); pc[(p, t)] -= 1
    return kept

def run_check_privacy(args: list[str], *, cwd: Path | None = None, gitleaks: str | None = None) -> tuple[int, str, str]:
    work = cwd or Path.cwd()
    own_r = _run(["git", "config", "user.email"], cwd=work)
    own = own_r.stdout.strip().lower() if own_r.returncode == 0 else ""
    recs: list[tuple[str, int, str]] = []
    if args == ["--staged"]:
        top_r = _run(["git", "rev-parse", "--show-toplevel"], cwd=work)
        if top_r.returncode != 0: return 1, "", top_r.stderr
        top = _norm_path(top_r.stdout.strip())
        excl = [f":(top,glob,exclude){g}" for g in ((top / ".privacy-allow").read_text(encoding="utf-8").splitlines() if (top / ".privacy-allow").is_file() else []) if g.rstrip("\r") and not g.startswith("#")]
        hr = _run(["git", "rev-parse", "-q", "--verify", "HEAD"], cwd=work)
        base = hr.stdout.strip() if hr.returncode == 0 else _run(["git", "hash-object", "-t", "tree", os.devnull], cwd=work).stdout.strip()
        def gadd(rev: str):
            r = _run(["git", "-c", "core.quotePath=false", "diff", "--cached", "-U0", "--no-color", "--no-ext-diff", "--no-textconv", "--src-prefix=a/", "--dst-prefix=b/", rev, "--", ":/", *excl], cwd=work, raw=True)
            if r.returncode != 0: raise RuntimeError(r.stderr.decode("utf-8", errors="replace"))
            return _parse_added_lines(r.stdout)
        recs = gadd(base)
        gdir = _norm_path(_run(["git", "rev-parse", "--git-dir"], cwd=work).stdout.strip())
        gdir = gdir if gdir.is_absolute() else work / gdir
        if (gdir / "MERGE_HEAD").is_file():
            for p in (gdir / "MERGE_HEAD").read_text(encoding="utf-8").splitlines():
                if p.strip(): recs = merge_new_records(recs, gadd(p.strip()))
    elif len(args) == 2 and args[0] == "--message" and _norm_path(args[1]).is_file():
        for i, l in enumerate(_lf_lines(_norm_path(args[1]).read_bytes()), 1):
            if re.match(r"^# -+ >8 -+$", l): break
            if not l.startswith("#"): recs.append(("commit message", i, l))
    elif len(args) >= 2 and args[0] == "--files":
        for p in args[1:]:
            fp = _norm_path(p); fp = fp if fp.is_absolute() else work / fp
            recs += [(p, i, l) for i, l in enumerate(_lf_lines(fp.read_bytes()), 1)]
    else:
        return 2, "", "usage: check-privacy --staged | --message <file> | --files <path>...\n"

    hits, errs, leaks = scan_privacy_records(recs, own), [], False
    gl = gitleaks or os.environ.get("GITLEAKS", "gitleaks")
    rgl = gl if (os.path.sep in gl or "/" in gl) and Path(gl).is_file() else _which(gl)
    if not rgl: errs.append("check-privacy: warning: gitleaks not found; secret scan skipped")
    else:
        gr = _run([rgl, "stdin", "--redact", "--no-banner", "--log-level", "warn"], cwd=work, input_text="\n".join(t for _, _, t in recs) + ("\n" if recs else ""))
        for s in (gr.stdout, gr.stderr):
            if s: errs.append(s.rstrip("\n"))
        leaks = gr.returncode != 0
    if hits or leaks:
        errs += hits + (["check-privacy: gitleaks found a secret (redacted above)"] if leaks else [])
        errs.append("check-privacy: blocked. Use ~, $HOME, or a repo-relative path, and a noreply\naddress. For upstream or fixture files, add a path glob to .privacy-allow.")
        return 1, "", "\n".join(errs) + "\n"
    return 0, "", ("\n".join(errs) + "\n" if errs else "")

# --- Overlay, Skill Index, Validate Skills, Policy --------------------------

def run_overlay(args: list[str], *, repo_root: Path | None = None, upstream_url: str | None = None,
                manifest: Path | None = None, branch: str = "main") -> tuple[int, str, str]:
    repo = repo_root or _default_repo_root()
    manifest, url = manifest or repo / "agent-tooling/upstream-overlay.json", upstream_url or "https://github.com/steipete/agent-scripts"
    if args in (["-h"], ["--help"]): return 0, "Usage: sync-upstream-overlay.sh [--check]\n", ""
    if args not in ([], ["--check"]): return 2, "", f"upstream overlay: unknown option: {args[0]}\n"
    excl = [x for x in json.loads(manifest.read_text(encoding="utf-8")).get("excluded", []) if isinstance(x, str)] if manifest.is_file() else []
    def missing_of(c: str):
        lt = _run(["git", "-C", str(repo), "ls-tree", "-rz", "--name-only", c])
        if lt.returncode != 0: return None, 0
        ps = [p for p in lt.stdout.split("\0") if p]
        return [p for p in ps if p not in set(excl) and not (repo / p).exists() and not (repo / p).is_symlink()], len(ps)
    if args == ["--check"]:
        if not manifest.is_file(): return 1, "", f"upstream overlay: missing source record: {manifest}\n"
        try: commit = json.loads(manifest.read_text(encoding="utf-8")).get("commit", "")
        except Exception: commit = ""
        if not isinstance(commit, str) or not re.match(r"^[0-9a-f]{40}$", commit): return 1, "", "upstream overlay: source record has an invalid commit\n"
        if _run(["git", "-C", str(repo), "cat-file", "-e", f"{commit}^{{commit}}"]).returncode != 0: return 1, "", f"upstream overlay: recorded upstream commit is not in local Git history: {commit}\n"
        miss, tot = missing_of(commit)
        if miss is None: return 1, "", f"upstream overlay: cannot list the tree of {commit}\n"
        if miss: return 1, "", f"upstream overlay: missing {len(miss)} path(s) from {commit}:\n" + "\n".join(f"  {p}" for p in miss) + "\n"
        return 0, f"Upstream overlay complete at {commit} ({tot} paths).\n", ""
    if (sr := _run(["git", "-C", str(repo), "status", "--porcelain"])).returncode != 0 or sr.stdout.strip(): return 1, "", "upstream overlay: sync requires a clean worktree\n"
    if (fr := _run(["git", "-C", str(repo), "fetch", "--no-tags", url, branch])).returncode != 0: return 1, "", fr.stderr
    commit = _run(["git", "-C", str(repo), "rev-parse", "FETCH_HEAD"]).stdout.strip()
    if not re.match(r"^[0-9a-f]{40}$", commit): return 1, "", "upstream overlay: cannot resolve FETCH_HEAD\n"
    if (mr := _run(["git", "-C", str(repo), "merge", "--no-edit", commit])).returncode != 0: return 1, "", mr.stderr
    miss, tot = missing_of(commit)
    if miss is None: return 1, "", f"upstream overlay: cannot list the tree of {commit}\n"
    if miss:
        ar = _run(["git", "-C", str(repo), "archive", "--format=tar", commit, "--", *miss], raw=True)
        if ar.returncode != 0: return 1, "", ar.stderr.decode("utf-8", errors="replace")
        try:
            with tarfile.open(fileobj=io.BytesIO(ar.stdout), mode="r:") as tf:
                tf.extractall(path=repo, **({"filter": "data"} if hasattr(tarfile, "data_filter") else {}))
        except tarfile.ReadError: pass  # a lone pax header when every path is export-ignore; the recheck below reports it
        left, _ = missing_of(commit)  # export-ignore paths are absent from a successful archive
        if left is None or left: return 1, "", f"upstream overlay: {len(left) if left else 'some'} path(s) not restored from {commit}:\n" + "".join(f"  {p}\n" for p in left or [])
    rec = {"repository": url, "branch": branch, "commit": commit, **({"excluded": excl} if excl else {})}
    _atomic_write(manifest, json.dumps(rec, indent=2) + "\n")
    return 0, f"Restored {len(miss)} missing upstream path(s).\nUpstream overlay complete at {commit} ({tot} paths).\n", ""

def run_skill_index(args: list[str], *, repo_root: Path | None = None) -> tuple[int, str, str]:
    repo = repo_root or _default_repo_root()
    if args not in ([], ["--check"]): return 2, "", "usage: generate-skill-index.sh [--check]\n"
    rpath, ipath = repo / "agent-tooling/skill-authors.json", repo / "INDEX.md"
    try:
        reg = json.loads(rpath.read_text(encoding="utf-8"))
        order, skills = reg["authorOrder"], reg["skills"]
        if not isinstance(order, list) or not isinstance(skills, dict) or not skills: raise ValueError
    except Exception: return 1, "", f"invalid registry: {rpath}\n"
    sdir = repo / "skills"
    if sdir.is_dir():
        miss = [p.name for p in sorted(sdir.iterdir(), key=lambda x: x.name.encode())
                if not p.is_symlink() and p.is_dir() and (p / "SKILL.md").is_file() and not (p / "SKILL.md").is_symlink() and p.name not in skills]
        if miss: return 1, "", f"skill(s) missing an author in {rpath}: {' '.join(miss)}\n"
    authors = list(order) + [a for a in sorted(set(skills.values()), key=lambda s: s.encode()) if a not in order]
    lines = ["# Skill author index", "", "Generated from `skill-authors.json` by `agent-tooling/generate-skill-index.sh` — do not edit by hand (`--check` gates freshness).", "",
             "Every distributed skill grouped by true upstream author, independent of delivery mechanism (repo, synced copy, or plugin). See ADR-0003 and issue #26."]
    for a in authors:
        its = sorted((k for k, v in skills.items() if v == a), key=lambda s: s.encode())
        if its: lines += ["", f"## {a} ({len(its)})", "", *(f"- {s}" for s in its)]
    rendered = "\n".join(lines) + "\n"
    if args == ["--check"]:
        return (0, "INDEX.md up to date\n", "") if ipath.is_file() and ipath.read_text(encoding="utf-8") == rendered else (1, "", "INDEX.md is stale; run agent-tooling/generate-skill-index.sh\n")
    _atomic_write(ipath, rendered); return 0, f"wrote {ipath}\n", ""

def load_front_matter(text: str) -> tuple[dict | None, str | None]:
    yaml = _get_yaml()
    m = FRONT_MATTER_RE.match(text[1:] if text.startswith("\ufeff") else text)
    if not m: return None, "front matter must start on the first line and close with ---"
    try: data = _strict_yaml(m.group(1))
    except yaml.YAMLError as err:
        mk = getattr(err, "problem_mark", None)
        return None, (f"YAML: {getattr(err, 'problem', None) or err} at line {mk.line} column {mk.column}" if mk else f"YAML: {err}")
    except Exception as err: return None, f"YAML: {err}"
    return (data, None) if isinstance(data, dict) else (None, "front matter must be a YAML mapping")

def run_validate_skills(*, repo_root: Path | None = None) -> tuple[int, str, str]:
    repo = repo_root or _default_repo_root()
    files = sorted(list((repo / "skills").glob("*/SKILL.md")) + list((repo / "codex-skills").glob("*/SKILL.md")), key=lambda p: str(p.relative_to(repo)))
    if not files: return 0, "", "No repo-owned SKILL.md files found.\n"
    errs, names = [], {}
    for fp in files:
        rel = str(fp.relative_to(repo)).replace(os.sep, "/")
        data, err = load_front_matter(fp.read_text(encoding="utf-8"))
        if err: errs.append((rel, err)); continue
        for f in ("name", "description"):
            if not (isinstance(data.get(f), str) and data[f].strip()): errs.append((rel, f"missing non-empty string field: {f}"))
        if isinstance(nm := data.get("name"), str) and nm.strip():
            norm = nm.strip()
            if norm in names: errs.append((rel, f"duplicate skill name {json.dumps(norm, ensure_ascii=False)} also used by {names[norm]}"))
            else: names[norm] = rel
    return (1, "", "Skill validation failed:\n" + "\n".join(f"- {p}: {e}" for p, e in errs) + "\n") if errs else (0, f"Validated {len(files)} skill(s).\n", "")

def run_policy(args: list[str], *, repo_root: Path | None = None) -> tuple[int, str, str]:
    repo = _norm_path(args[0]) if args else (repo_root or _default_repo_root())
    tl, topo, errs = repo / "agent-tooling", repo / "agent-tooling/distribution-topology", []
    fail = lambda m: errs.append(f"skill topology policy: {m}")
    rt = lambda p: p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""
    for req in ("update-agents.sh", "update-all.sh", "update-local.sh", "update-plugins.sh", "update-skill-topology.sh", "generate-skills-matrix.sh", "sync-skill-surfaces.sh", "sync-upstream-overlay.sh", "lib-copies.sh", "lib-staging.sh"):
        if not (tl / req).is_file(): fail(f"missing public command: {req}")
    allowed = {"update-agents.sh", "update-all.sh", "update-codex-plugins.sh", "update-local.sh", "update-plugins.sh", "update-skill-topology.sh"}
    for p in (sorted(tl.glob("update-*.sh")) if tl.is_dir() else []):
        if p.name not in allowed: fail(f"unexpected public updater: {p.name}")
    for r in ("topology.sh", "schema.sh", "report.sh", "state.sh", "errors.sh", "repo-owned-paths.sh", "codex-root-hygiene.sh", "registry.json", "matrix.sh", "claude-root.sh"):
        if (topo / r).exists(): fail(f"retired topology module remains: {r}")
    if (topo / "adapters").exists(): fail("retired private-adapter directory remains")
    if (tl / "skill-topology.json").exists(): fail("retired topology manifest remains")
    if topo.is_dir() and list(topo.glob("*.mjs")): fail("retired Node topology implementation remains")
    if not ((topo / "distribute.sh").is_file() and os.access(topo / "distribute.sh", os.X_OK)): fail("private Bash distribute core missing or not executable")
    if not ((tl / "update-skill-topology.sh").is_file() and os.access(tl / "update-skill-topology.sh", os.X_OK)): fail("acquire command missing or not executable")

    acq_t, loc_t, all_t = rt(tl / "update-skill-topology.sh"), rt(tl / "update-local.sh"), rt(tl / "update-all.sh")
    if re.search(r"claude plugin|codex plugin", acq_t): fail("acquire must not run native plugin commands (ADR-0009)")
    if "skills-matrix" in acq_t: fail("acquire must stay selection-blind")
    if "plugins-only" in acq_t or "plugins-only" in loc_t: fail("retired --plugins-only mode remains")
    if re.search(r"sources\.json|distribution-topology/topology\.sh", rt(tl / "sync-skill-surfaces.sh") + rt(topo / "distribute.sh")):
        fail("distribute must read neither the sources list nor a topology engine")
    for g in ("update-all.sh", "update-local.sh", "update-skill-topology.sh"):
        if re.search(r"claude plugin marketplace|codex plugin marketplace", rt(tl / g)): fail(f"native plugin commands belong in update-plugins.sh, not {g}")
    if "codexUpgrade" not in rt(tl / "update-plugins.sh"): fail("update-plugins.sh must honor manual-upgrade markers (ADR-0007)")
    if re.findall(r"\$SCRIPT_DIR/(update-[a-z-]+\.sh|generate-skills-matrix\.sh|sync-skill-surfaces\.sh)", all_t) != ["update-agents.sh", "update-plugins.sh", "update-skill-topology.sh", "generate-skills-matrix.sh", "sync-skill-surfaces.sh"]:
        fail("update-all.sh must run agent updates, plugins, acquire, matrix refresh, then distribute")
    if [s for s in re.findall(r"\$SCRIPT_DIR/(update-[a-z-]+\.sh|sync-skill-surfaces\.sh)", loc_t) if s != "update-local.sh"] != ["update-agents.sh", "update-plugins.sh", "sync-skill-surfaces.sh"]:
        fail("update-local.sh must run agent updates, plugins, then distribute")
    if "pull --ff-only" not in loc_t: fail("update-local.sh must fast-forward pull before updating")
    if "$SCRIPT_DIR/update-skill-topology" in loc_t: fail("secondary machines must not acquire staging")
    try:
        sdoc = json.loads((tl / "sources.json").read_text(encoding="utf-8"))
        ok_s = validate_sources_doc(sdoc) and all("staging" in s or "plugin" in s for s in sdoc["sources"])
    except Exception: sdoc, ok_s = None, False
    if not ok_s: fail("sources list policy failed")
    elif sdoc:
        for s in sdoc["sources"]:
            if "staging" in s and not (repo / "other-skills" / s["staging"]).is_dir(): fail(f"sources list names an absent staging directory: other-skills/{s['staging']}")
    legacy = repo / "scripts/sync-skills"
    if not legacy.is_file(): fail("upstream path scripts/sync-skills must not be deleted (ADR-0008)")
    elif re.search(r"ln -sfn|^CLAUDE_ROOT=", rt(legacy), re.MULTILINE): fail("scripts/sync-skills must be a retired stub, not a symlink mirror")
    return (1, "", "\n".join(errs) + "\n") if errs else (0, "skill topology policy passed\n", "")

# --- Plugins, Codex Registry Repair, Lean Patches, Agent CLIs ---------------

def _run_to(cmd: list[str], env: dict[str, str], timeout: float = 60) -> tuple[int, str, str]:
    try: r = _run(cmd, env=env, timeout=timeout); return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired: return 124, "", f"❌ timed out after {int(timeout)}s: {' '.join(cmd)}\n"

def run_nowledge_lean(args: list[str], *, home: Path | None = None, env: dict | None = None) -> int:
    mode = args[0] if args else ""
    if len(args) > 1 or mode not in ("", "--pi-only", "--codex-only"):
        print("Usage: nowledge-lean-codex-pi.sh [--pi-only|--codex-only]", file=sys.stderr); return 2
    e, h, failed = (env if env is not None else os.environ), home or _home(), False
    codex_home = _norm_path(e.get("CODEX_HOME") or str(h / ".codex"))
    def patch(lbl: str, p: Path, edits: list[tuple[str, str]], needs=()):
        nonlocal failed
        src = p.read_text(encoding="utf-8")
        if NMEM_MARKER in src: print(f"nowledge lean patch, {lbl}: already patched"); return
        if any(n not in src for n in needs) or any(src.count(o) != 1 for o, _ in edits):
            print(f"nowledge-lean: anchor not found in {p}; patch skipped", file=sys.stderr); failed = True; return
        for o, n in edits: src = src.replace(o, n)
        _atomic_write(p, src); print(f"nowledge lean patch, {lbl}: patched")
    if mode != "--pi-only":
        if e.get("NOWLEDGE_LEAN_CODEX") != "1":
            print("nowledge lean patch, Codex: skipped (Codex asks to approve the Nowledge hooks again after this patch; set NOWLEDGE_LEAN_CODEX=1 to apply it)")
        else:
            old = '    if event_name == "UserPromptSubmit":\n        guidance = PROMPT_ROUTING_GUIDANCE\n    elif event_name == "SubagentStart":'
            new = (f"    # {NMEM_MARKER}\n"
                   '    if os.environ.get("NMEM_FULL_CONTEXT") != "1" and event_name in {"SessionStart", "UserPromptSubmit"}:\n'
                   f'        lean = ([{json.dumps(NMEM_NOTE)}] if event_name == "SessionStart" else []) + ([resume_context] if resume_context else [])\n'
                   '        if lean:\n            _write_hook_response(event_name, "\\n\\n".join(lean))\n        return 0\n') + old
            files = sorted(glob.glob(str(codex_home / "plugins/cache/nowledge-community/nowledge-mem/*/hooks/nmem-context.py")))
            if not files:
                print(f"nowledge lean patch, Codex: not found (no nowledge-mem plugin under {codex_home}/plugins/cache)")
                if mode == "--codex-only": failed = True
            for fp in files:
                patch("Codex " + Path(fp).parents[1].name, Path(fp), [(old, new)], needs=("def _write_hook_response(", 'resume_context = ""'))
    if mode == "--codex-only": return 1 if failed else 0
    pi_p = h / ".pi/agent/npm/node_modules/nowledge-mem-pi/extensions/nowledge-mem.ts"
    if pi_p.is_file():
        ref = "async function refreshStartupContext(ctx: ExtensionContext): Promise<void> {\n"
        app = "async function appendMemoryContext(systemPrompt: string, ctx: ExtensionContext): Promise<string> {\n"
        patch("Pi", pi_p, [(ref, ref + f'\t// {NMEM_MARKER}\n\tif (process.env.NMEM_FULL_CONTEXT !== "1") return;\n'),
                           (app, app + f'\tif (process.env.NMEM_FULL_CONTEXT !== "1") return systemPrompt + "\\n\\n" + {json.dumps(NMEM_NOTE)};\n')])
    else: print(f"nowledge lean patch, Pi: not found ({pi_p})")
    return 1 if failed else 0

def run_ponytail_lean(*, home: Path | None = None) -> int:
    h, failed = home or _home(), False
    for lbl, root in (("agy", h / ".gemini/config/plugins/ponytail"), ("Pi", h / ".pi/agent/git/github.com/DietrichGebert/ponytail")):
        sd = root / "skills"
        if not sd.is_dir(): print(f"ponytail lean patch, {lbl}: not found ({sd})"); continue
        chg = tf = False
        for sk in PONYTAIL_SKILLS:
            fp = sd / sk / "SKILL.md"
            if not fp.is_file(): print(f"ponytail-lean: missing {fp}", file=sys.stderr); tf = True; continue
            raw = fp.read_text(encoding="utf-8"); cr = "\r\n" if "\r\n" in raw else "\n"
            m = FRONT_MATTER_RE.match(raw)
            fm = m.group(1).splitlines() if m else []
            if not m or (f"name: {sk}" not in fm and "disable-model-invocation: true" not in fm):
                print(f"ponytail-lean: anchor not found in {fp}; patch skipped", file=sys.stderr); tf = True; continue
            if "disable-model-invocation: true" in fm: continue
            fm.insert(fm.index(f"name: {sk}") + 1, "disable-model-invocation: true")
            trail = cr if m.group(0).endswith(("\n", "\r\n")) else ""
            _atomic_write(fp, f"---{cr}{cr.join(fm)}{cr}---{trail}{raw[m.end():]}"); chg = True
        if tf: failed = True
        else: print(f"ponytail lean patch, {lbl}: {'patched' if chg else 'already patched'}")
    return 1 if failed else 0

def run_update_plugins(*, script_dir: Path | None = None, home: Path | None = None, env: dict | None = None) -> int:
    sdir = script_dir or (_default_repo_root() / "agent-tooling")
    sp = sdir / "sources.json"
    if not sp.is_file(): _warn("cannot refresh plugins: missing sources.json"); return 0
    sdoc, env, h = json.loads(sp.read_text(encoding="utf-8")), _effective_path_env(include_win_claude=True, base_env=env), home or _home()
    def rn(lbl, cmd):
        r = _run(cmd, env=env)
        if r.returncode == 0: return True
        _warn(f"{lbl}: {(r.stdout + r.stderr).replace(chr(10), ' ').strip()}"); return False

    if _which("claude", path=env.get("PATH")):
        rc = _run(["claude", "plugin", "list", "--json"], env=env)
        if rc.returncode != 0: _warn(f"Claude plugin inventory failed; skipping Claude plugin refresh: {(rc.stdout + rc.stderr).replace(chr(10), ' ').strip()}")
        else:
            try:
                cd = json.loads(rc.stdout)
                if not isinstance(cd, list): raise ValueError
                inst = {i["id"] for i in cd if isinstance(i, dict) and "id" in i}
                if cd and not inst: raise ValueError  # a new format would make every plugin look uninstalled
            except Exception: _warn("Claude plugin inventory has an unexpected format; skipping Claude plugin refresh")
            else:
                for s in sdoc["sources"]:
                    mp = (s.get("plugin") or {}).get("marketplaces", {}).get("claude")
                    if not mp: continue
                    pid = f"{s['plugin']['name']}@{mp}"
                    # No marketplace update for an uninstalled plugin: the marketplace can be absent too.
                    if pid not in inst: _info(f"{s['id']}: Claude plugin {pid} not installed; skipping (install once with: claude plugin marketplace add {s['repo']} && claude plugin install {pid})"); continue
                    if not rn(f"{s['id']}: Claude marketplace update failed", ["claude", "plugin", "marketplace", "update", mp]): continue
                    if rn(f"{s['id']}: Claude plugin update failed", ["claude", "plugin", "update", pid]): _info(f"{s['id']}: Claude plugin {pid} refreshed")
    else: _info("claude CLI not found; skipping Claude plugin refresh")

    if _which("codex", path=env.get("PATH")):
        cc, co, ce = _run_to(["codex", "plugin", "list", "--json", "-c", "features.remote_plugin=false"], env, 60)
        if cc != 0: _warn(f"Codex plugin inventory failed; skipping Codex plugin refresh: {(co + ce).replace(chr(10), ' ').strip()}")
        else:
            try:
                xd = json.loads(co); arr = xd.get("installed", []) if isinstance(xd, dict) else None
                if not isinstance(arr, list): raise ValueError
            except Exception: _warn("Codex plugin inventory returned invalid JSON; skipping Codex plugin refresh")
            else:
                xinst = {i["pluginId"] for i in arr if isinstance(i, dict) and i.get("installed") is True and "pluginId" in i}
                for s in sdoc["sources"]:
                    pl = s.get("plugin") or {}; mp = (pl.get("marketplaces") or {}).get("codex")
                    if not mp: continue
                    pid = f"{pl['name']}@{mp}"
                    if pl.get("codexUpgrade") == "manual": _info(f"{s['id']}: Codex marketplace {mp} is manual-upgrade (ADR-0007); skipping"); continue
                    if not rn(f"{s['id']}: Codex marketplace upgrade failed", ["codex", "plugin", "marketplace", "upgrade", mp]): continue
                    if pid in xinst:
                        if rn(f"{s['id']}: Codex plugin refresh failed", ["codex", "plugin", "add", pid]): _info(f"{s['id']}: Codex plugin {pid} refreshed")
                    else: _info(f"{s['id']}: Codex plugin {pid} not installed; skipping (install once with: codex plugin add {pid})")
    else: _info("codex CLI not found; skipping Codex plugin refresh")

    for pl in ("nowledge", "ponytail", "eli5"):
        hk = h / f".claude/hooks/{pl}-lean.sh"
        if hk.is_file() and rn(f"{pl}: lean context patch failed", ["bash", hk.as_posix()]): _info(f"{pl}: lean context patch applied")
    # Run in-process (avoids 2 cold Python spawns per refresh).
    for lbl, fn in (("nowledge (Pi)", lambda: run_nowledge_lean(["--pi-only"], home=h, env=env)),
                    ("ponytail (agy, Pi)", lambda: run_ponytail_lean(home=h))):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf): rc_l = fn()
        out = buf.getvalue().strip()
        if rc_l == 0:
            for l in out.splitlines(): (_warn if "not found" in l else _info)(l)
        else: _warn(f"{lbl}: lean context patch failed: {out.replace(chr(10), ' ')}")
    return 0

def run_update_codex_plugins(args: list[str], *, script_dir: Path | None = None, home: Path | None = None) -> int:
    sdir, env = script_dir or (_default_repo_root() / "agent-tooling"), os.environ.copy()
    if not _which("codex", path=env.get("PATH")): print("codex CLI not found", file=sys.stderr); return 1
    sdoc = json.loads((sdir / "sources.json").read_text(encoding="utf-8"))
    by_id = {s["id"]: s for s in sdoc["sources"]}
    ids = args or [s["id"] for s in sdoc["sources"] if (s.get("plugin") or {}).get("codexUpgrade") == "manual"]
    rc, up = 0, False
    for sid in ids:
        pl = (by_id.get(sid) or {}).get("plugin") or {}; mp, nm = (pl.get("marketplaces") or {}).get("codex"), pl.get("name", "")
        if not mp: print(f"{sid}: no Codex marketplace in sources.json; skipped", file=sys.stderr); rc = 1; continue
        print(f"== {sid}: upgrading marketplace {mp}")
        if _run(["codex", "plugin", "marketplace", "upgrade", mp], env=env).returncode == 0 and _run(["codex", "plugin", "add", f"{nm}@{mp}"], env=env).returncode == 0:
            up = True; print(f"{sid}: {nm}@{mp} upgraded")
            if sid == "nowledge-mem" and run_nowledge_lean(["--codex-only"], home=home, env=env) != 0: rc = 1
        else: print(f"{sid}: upgrade failed", file=sys.stderr); rc = 1
    if up: print("Start Codex and use /hooks to review any hooks that need approval.")
    return rc

def run_repair_codex(args: list[str], *, script_dir: Path | None = None, env: dict | None = None, timeout: float = 60) -> int:
    fix = False
    for a in args:
        if a in ("-h", "--help"): print("Usage: repair-codex-registry.sh [--fix]"); return 0
        if a == "--fix": fix = True
        else: _warn(f"unknown option: {a}"); print("Run repair-codex-registry.sh --help for usage.", file=sys.stderr); return 2
    sdir, env = script_dir or (_default_repo_root() / "agent-tooling"), (dict(env) if env is not None else os.environ.copy())
    if not _which("codex", path=env.get("PATH")): _warn("required tool not found: codex"); return 2
    sp = sdir / "sources.json"
    if not sp.is_file(): _warn(f"missing sources list: {sp}"); return 2
    nonempty = lambda v: isinstance(v, str) and bool(v.strip())
    def inventory(cmd: list[str], key: str, valid, pick) -> set[str] | None:
        """None means unknown (failed, timed out, malformed JSON, or any malformed row); only stdout is JSON."""
        c, o, e = _run_to(cmd, env, timeout)
        try: arr = json.loads(o).get(key) if c == 0 else None
        except Exception: arr = None
        if not isinstance(arr, list) or not all(isinstance(i, dict) and valid(i) for i in arr):
            _warn(f"cannot read Codex inventory ({' '.join(cmd[1:])}): exit {c} {e.strip()}"); return None
        return {pick(i) for i in arr if pick(i)}
    lm = lambda: inventory(["codex", "plugin", "marketplace", "list", "--json"], "marketplaces", lambda m: nonempty(m.get("name")), lambda m: m["name"])
    lp = lambda: inventory(["codex", "plugin", "list", "--json", "-c", "features.remote_plugin=false"], "installed",
                           lambda p: nonempty(p.get("pluginId")) and isinstance(p.get("installed"), bool), lambda p: p["pluginId"] if p["installed"] else None)
    markets, plugins, desynced, failed = lm(), lp(), 0, 0
    if markets is None or plugins is None: _warn("Codex registry state is unknown; nothing was changed"); return 1
    for s in json.loads(sp.read_text(encoding="utf-8"))["sources"]:
        pl = s.get("plugin") or {}; mp = (pl.get("marketplaces") or {}).get("codex")
        if not mp: continue
        sid, repo, pid = s["id"], s.get("repo", ""), f"{pl['name']}@{mp}"
        mo, po = mp in markets, pid in plugins
        if mo and po: print(f"\033[0;32m✓\033[0m {sid:<14} marketplace {mp:<20} plugin {pid}"); continue
        desynced += 1
        print(f"\033[0;31m✗\033[0m {sid:<14} marketplace {mp:<20} {'present' if mo else 'missing'}; plugin {pid} {'installed' if po else 'missing'}")
        if not fix: continue
        _info(f"repairing {sid}"); ok = True
        if not mo:
            _run(["codex", "plugin", "marketplace", "remove", mp], env=env)
            if _run(["codex", "plugin", "marketplace", "add", repo], env=env).returncode != 0: _warn(f"{sid}: could not add marketplace {mp} from {repo}"); ok = False
            elif (markets := lm()) is None: _warn("Codex registry state is unknown after add; stopping repair"); return 1
            elif mp not in markets: _warn(f"{sid}: marketplace {mp} is still missing after add"); ok = False
        if ok:
            if _run(["codex", "plugin", "add", pid], env=env).returncode != 0: _warn(f"{sid}: could not install plugin {pid}"); ok = False
            elif (plugins := lp()) is None: _warn("Codex registry state is unknown after install; stopping repair"); return 1
            elif pid not in plugins: _warn(f"{sid}: plugin {pid} is still missing after install"); ok = False
        if not ok: failed += 1
    if desynced == 0: _info("Codex registry matches every expected marketplace and plugin"); return 0
    w = "entry" if desynced == 1 else "entries"
    if not fix: _warn(f"{desynced} Codex {w} desynced; rerun with --fix to re-register"); return 1
    if failed: _warn(f"{failed} of {desynced} repairs failed"); return 1
    _info(f"repaired {desynced} Codex {w}"); return 0

def run_update_agents(*, env: dict | None = None) -> int:
    env = _effective_path_env(include_win_claude=True, base_env=env)
    win, fail = _is_windows_kernel(env), 0
    has = lambda t: _which(t, path=env.get("PATH")) is not None
    ver = lambda t: (r.stdout.strip() if (r := _run([t, "--version"], env=env)).returncode == 0 and r.stdout.strip() else "unknown")

    _section("Claude Code CLI")
    if win and not has("claude"): _warn("claude not found; install it from PowerShell: irm https://claude.ai/install.ps1 | iex"); fail = 1
    elif not has("claude"):
        _info("claude not found; installing")
        if _run(["bash", "-c", "curl -fsSL https://claude.ai/install.sh | bash"], env=env).returncode == 0 and has("claude"): _info(f"installed: {ver('claude')}")
        else: _warn("claude install failed"); fail = 1
    else:
        _info(f"current: {ver('claude')}")
        if _run(["claude", "update"], env=env).returncode == 0: _info(f"now:     {ver('claude')}")
        else: _warn("claude update failed"); fail = 1

    _section("Codex CLI")
    pr = _run(["npm", "prefix", "-g"], env=env) if has("npm") else None
    np = pr.stdout.strip() if pr and pr.returncode == 0 else ""
    if os.name != "nt" and re.match(r"^[A-Za-z]:[\\/]", np) and has("cygpath") and (cr := _run(["cygpath", "-u", np], env=env)).returncode == 0 and cr.stdout.strip(): np = cr.stdout.strip()
    pd = _norm_path(np) if np else None
    pkg, bdir, lay = ((pd / "lib/node_modules/@openai/codex/bin/codex.js", pd / "bin", "unix") if pd and (pd / "lib/node_modules/@openai/codex/bin/codex.js").is_file()
                      else (pd / "node_modules/@openai/codex/bin/codex.js", pd, "windows") if pd and (pd / "node_modules/@openai/codex/bin/codex.js").is_file()
                      else (None, None, None))
    if pkg and bdir and ((lay == "unix" and not (bdir / "codex").exists()) or (lay == "windows" and (not (bdir / "codex").exists() or not (bdir / "codex.cmd").exists()))):
        _info("codex package present but bin link missing; relinking")
        created, ok = [], True
        try:
            bdir.mkdir(parents=True, exist_ok=True)
            if lay == "unix":
                t = bdir / "codex"; t.unlink(missing_ok=True)
                rel_js = "..\\lib\\node_modules\\@openai\\codex\\bin\\codex.js" if os.name == "nt" else "../lib/node_modules/@openai/codex/bin/codex.js"
                os.symlink(rel_js, t); created.append(t)
            else:
                if not (bdir / "codex").exists():
                    (bdir / "codex").write_bytes(b'#!/bin/sh\nexec "$(dirname "$0")/node_modules/@openai/codex/bin/codex.js" "$@"\n')
                    os.chmod(bdir / "codex", 0o755); created.append(bdir / "codex")
                if not (bdir / "codex.cmd").exists():
                    (bdir / "codex.cmd").write_bytes(b'@ECHO off\r\nnode "%~dp0node_modules\\@openai\\codex\\bin\\codex.js" %*\r\n'); created.append(bdir / "codex.cmd")
        except OSError: ok = False
        if ok and _run([str(bdir / "codex"), "--version"], env=env).returncode == 0:
            _info("relinked codex")
            for pat in (".codex-*", ".codex.cmd-*", ".codex.ps1-*"):
                for lf in bdir.glob(pat): lf.unlink(missing_ok=True)
        else:
            _warn("could not restore a runnable codex launcher; reinstalling")
            for c in created: c.unlink(missing_ok=True)
    if not has("codex"):
        _info("codex not found; installing"); _warn("this pulls a ~126MB tarball that cannot resume — do not interrupt it,"); _warn("and do not run this step under a short command timeout")
        if has("npm") and _run(["npm", "install", "-g", "@openai/codex"], env=env).returncode == 0 and has("codex"): _info(f"installed: {ver('codex')}")
        else: _warn("codex install failed"); fail = 1
    else:
        cur = ver("codex"); lat_r = _run(["npm", "view", "@openai/codex", "version"], env=env) if has("npm") else None
        lat = lat_r.stdout.strip() if lat_r and lat_r.returncode == 0 else ""
        _info(f"current: {cur}")
        if lat and cur.split()[-1] == lat: _info(f"latest:  {lat}"); _info("codex already up to date; skipping npm install"); _info(f"now:     {ver('codex')}")
        elif has("npm") and _run(["npm", "install", "-g", "@openai/codex"], env=env).returncode == 0: _info(f"now:     {ver('codex')}")
        else: _warn("codex update failed"); fail = 1

    _section("Pi CLI")
    if win: _info("pi skipped on Windows")
    elif not has("pi"):
        _info("pi not found; installing")
        if _run(["bash", "-c", "curl -fsSL https://pi.dev/install.sh | sh"], env=env).returncode == 0 and has("pi"): _info("pi installed")
        else: _warn("pi install failed"); fail = 1
    else:
        for lbl, cmd in (("pi update", ["pi", "update"]), ("pi extensions update", ["pi", "update", "--extensions"])):
            if _run(cmd, env=env).returncode == 0: _info(f"{lbl} complete")
            else: _warn(f"{lbl} failed"); fail = 1
        if (pl := _run(["pi", "list"], env=env)).returncode == 0 and "npm:nowledge-mem-pi" in pl.stdout:
            if _run(["pi", "update", "--extension", "npm:nowledge-mem-pi"], env=env).returncode == 0: _info("pi nowledge-mem-pi extension update complete")
            else: _warn("pi nowledge-mem-pi extension update failed"); fail = 1

    _section("Antigravity CLI")
    if win: _info("agy skipped on Windows")
    elif not has("agy"):
        _info("agy not found; installing")
        if _run(["bash", "-c", "curl -fsSL https://antigravity.google/cli/install.sh | bash"], env=env).returncode == 0 and has("agy"): _info(f"installed: {ver('agy')}")
        else: _warn("agy install failed"); fail = 1
    else: _info(f"current: {ver('agy')}"); _info("agy self-updates in the background; nothing to run")
    _section("Agent CLIs done")
    return fail

# --- CLI Dispatcher ---------------------------------------------------------

def _emit(res: tuple) -> int:
    rc, out, err = (res[0], res[2], res[3]) if len(res) == 4 else res
    sys.stdout.write(out); sys.stderr.write(err); return rc

def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args: print("usage: tooling.py <command> [args...]", file=sys.stderr); return 2
    cmd, r = args[0], args[1:]
    table = {
        "distribute": lambda: _emit(run_distribute(r)),
        "acquire": lambda: _emit(run_acquire(r)),
        "matrix": lambda: (sys.stdout.write(generate_skills_matrix()), 0)[1],
        "check-privacy": lambda: _emit(run_check_privacy(r)),
        # Environment overrides apply to the CLI only, never to callers that pass their own repository.
        "overlay": lambda: _emit(run_overlay(r, upstream_url=os.environ.get("AGENT_SCRIPTS_UPSTREAM_URL"), branch=os.environ.get("AGENT_SCRIPTS_UPSTREAM_BRANCH", "main"),
                                             manifest=_norm_path(e) if (e := os.environ.get("AGENT_SCRIPTS_UPSTREAM_MANIFEST")) else None)),
        "skill-index": lambda: _emit(run_skill_index(r)),
        "validate-skills": lambda: _emit(run_validate_skills()),
        "policy": lambda: _emit(run_policy(r)),
        "update-plugins": lambda: run_update_plugins(),
        "update-codex-plugins": lambda: run_update_codex_plugins(r),
        "repair-codex": lambda: run_repair_codex(r),
        "nowledge-lean": lambda: run_nowledge_lean(r),
        "ponytail-lean": lambda: run_ponytail_lean(),
        "update-agents": lambda: run_update_agents(),
        "hash-dirs": lambda: ([print(f"{p}\t{hash_copy_dir(rp)}") for p in r if (rp := _norm_path(p)).is_dir()], 0)[1],
        "copy-adoptable": lambda: 0 if copy_is_adoptable(_norm_path(r[0]), _norm_path(r[1])) else 1,
        "copy-replace": lambda: (copy_dir_replace(_norm_path(r[0]), _norm_path(r[1])), 0)[1],
        "install-copy": lambda: 0 if install_skill_copy(_norm_path(r[0]), _norm_path(r[1]), r[2], r[3] if len(r) > 3 else None) else 1,
        "remove-gitignore": lambda: 0 if remove_gitignore_block(_norm_path(r[0]), r[1]) else 1,
        "refresh-clone": lambda: 0 if refresh_cached_clone(_norm_path(r[0]), r[1]) else 1,
        "install-stage": lambda: 0 if install_stage_tree(_norm_path(r[0]), _norm_path(r[1])) else 1,
        "inspect-stage": lambda: (print("\t".join(inspect_stage_tree(_norm_path(r[0]), _norm_path(r[1])))), 0)[1],
        "contents-match": lambda: 0 if copy_contents_match(_norm_path(r[0]), _norm_path(r[1])) else 1,
        "write-source-json": lambda: 0 if write_staging_source_json(_norm_path(r[0]), r[1], _norm_path(r[2])) else 1,
        "write-well-known-json": lambda: 0 if write_well_known_source_json(_norm_path(r[0]), r[1], _norm_path(r[2])) else 1,
    }
    if cmd == "fetch-well-known":
        try: fetch_well_known_skills(r[0], _norm_path(r[1])); return 0
        except Exception as exc: print(str(exc), file=sys.stderr); return 1
    if cmd in table: return table[cmd]()
    print(f"unknown command: {cmd}", file=sys.stderr); return 2

if __name__ == "__main__":
    sys.exit(main())

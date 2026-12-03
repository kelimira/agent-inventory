"""Scanner: locate installs, usage timestamps and credential reachability."""
from __future__ import annotations

import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

from .catalog import CATALOG, Spec

SKIP_DIRS = {"node_modules", ".git", "venv", ".venv", "__pycache__", "site-packages", "Library",
             "AppData", ".Trash", "target", "dist", "build", ".cache", ".npm", ".cargo", ".rustup"}
PROJECT_MARKERS = {"CLAUDE.md": "Claude Code", ".claude": "Claude Code", "AGENTS.md": "OpenAI Codex CLI",
                   "GEMINI.md": "Gemini CLI", ".cursor": "Cursor", ".cursorrules": "Cursor",
                   ".windsurfrules": "Windsurf", ".aider.conf.yml": "Aider", ".mcp.json": "MCP SDK",
                   ".continue": "Continue", ".clinerules": "Cline / Roo", ".kiro": "Kiro"}
SECRET_KEY = re.compile(r"(token|secret|key|password|credential)", re.I)
MAX_FILES = 20000


def iso(ts: float | None) -> str | None:
    return None if ts is None else datetime.fromtimestamp(ts, timezone.utc).isoformat(timespec="seconds")


def birth(st: os.stat_result) -> float:
    # st_birthtime exists on macOS/Windows; elsewhere the oldest known time is the best proxy
    return getattr(st, "st_birthtime", None) or min(st.st_mtime, st.st_ctime)


@dataclass
class Result:
    name: str
    kind: str
    installs: list[dict] = field(default_factory=list)
    usage: dict = field(default_factory=dict)
    credentials: dict = field(default_factory=dict)
    mcp_servers: list[str] = field(default_factory=list)
    projects: list[str] = field(default_factory=list)


def _json_version(start: Path, pkg: str | None = None) -> str | None:
    for p in [start, *start.parents][:6]:
        f = p / "package.json"
        if f.is_file():
            try:
                d = json.loads(f.read_text("utf-8"))
            except (OSError, ValueError):
                continue
            if pkg is None or d.get("name") == pkg:
                return d.get("version")
    return None


def _exec_version(path: str) -> str | None:
    try:
        r = subprocess.run([path, "--version"], capture_output=True, text=True, timeout=5, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError):
        return None
    m = re.search(r"\d+\.\d+(?:\.\d+)?(?:[-+.\w]*)", r.stdout + r.stderr)
    return m.group(0) if m else None


def _app_version(app: Path) -> str | None:
    try:
        with open(app / "Contents" / "Info.plist", "rb") as f:
            return plistlib.load(f).get("CFBundleShortVersionString")
    except (OSError, plistlib.InvalidFileException):
        return None


def _npm_roots(home: Path) -> list[Path]:
    roots = [Path("/usr/local/lib/node_modules"), Path("/opt/homebrew/lib/node_modules"),
             Path("/usr/lib/node_modules"), home / ".npm-global/lib/node_modules",
             home / ".bun/install/global/node_modules"]
    if appdata := os.environ.get("APPDATA"):
        roots.append(Path(appdata) / "npm" / "node_modules")
    if (prefix := os.environ.get("npm_config_prefix")):
        roots.append(Path(prefix) / "lib" / "node_modules")
    roots += sorted((home / ".nvm/versions/node").glob("*/lib/node_modules"))
    return [r for r in roots if r.is_dir()]


def find_installs(spec: Spec, probe: bool, home: Path) -> list[dict]:
    out: list[dict] = []
    for b in spec.bins:
        if exe := shutil.which(b):
            real = Path(exe).resolve()
            ver = _json_version(real.parent) or (_exec_version(exe) if probe else None)
            out.append({"type": "binary", "path": str(real), "version": ver})
    for a in spec.apps:
        if (p := Path(a)).exists():
            out.append({"type": "app", "path": str(p), "version": _app_version(p)})
    for pkg in spec.npm:
        for root in _npm_roots(home):
            if (p := root / pkg).is_dir():
                out.append({"type": "npm-global", "path": str(p), "version": _json_version(p, pkg)})
    for dist in spec.pip:
        try:
            d = metadata.distribution(dist)
        except metadata.PackageNotFoundError:
            continue
        out.append({"type": "python", "path": str(Path(str(d.locate_file(""))).resolve()), "version": d.version})
    if not out:
        for d in spec.dirs:
            if (p := home / d).is_dir():
                out.append({"type": "config-dir", "path": str(p), "version": None})
                break
    return out


def usage_stats(spec: Spec, home: Path) -> dict:
    first = last = None
    files = 0
    recent: tuple[float, str] | None = None
    for rel in spec.usage:
        base = home / rel
        if not base.exists():
            continue
        for root, dirs, names in os.walk(base):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for n in (names or [""]):
                p = Path(root) / n
                try:
                    st = p.stat()
                except OSError:
                    continue
                files += 1
                b = birth(st)
                first = b if first is None else min(first, b)
                last = st.st_mtime if last is None else max(last, st.st_mtime)
                if recent is None or st.st_mtime > recent[0]:
                    recent = (st.st_mtime, str(p))
                if files >= MAX_FILES:
                    break
            if files >= MAX_FILES:
                break
    if first is None:
        return {}
    return {"first_used": iso(first), "last_used": iso(last), "files_examined": files,
            "most_recent_file": recent[1] if recent else None}


def _json_keys(path: Path) -> list[str]:
    try:
        d = json.loads(path.read_text("utf-8"))
    except (OSError, ValueError):
        return []
    return [k for k in d if SECRET_KEY.search(k)] if isinstance(d, dict) else []


def credential_info(spec: Spec, home: Path) -> dict:
    files = []
    for rel in spec.cred_files:
        p = home / rel
        try:
            st = p.stat()
        except OSError:
            continue
        if not p.is_file():
            continue
        files.append({"path": str(p), "modified": iso(st.st_mtime), "created": iso(birth(st)),
                      "size": st.st_size, "mode": oct(st.st_mode & 0o777),
                      "secret_like_keys": _json_keys(p) if p.suffix == ".json" else []})
    env = sorted(v for v in spec.env if os.environ.get(v))
    return {"files": files, "env_vars_set": env, "has_access": bool(files and any(f["size"] for f in files)) or bool(env)}


def mcp_servers(spec: Spec, home: Path) -> list[str]:
    names: set[str] = set()
    for rel in spec.mcp_files:
        try:
            d = json.loads((home / rel).read_text("utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(d, dict) and isinstance(d.get("mcpServers"), dict):
            names |= set(d["mcpServers"])
    return sorted(names)


def scan_projects(roots: list[Path], depth: int, homes: list[Path]) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for root in roots:
        base_depth = len(root.parts)
        for cur, dirs, names in os.walk(root):
            at_limit = len(Path(cur).parts) - base_depth >= depth
            entries = (*dirs, *names)
            if at_limit:
                dirs[:] = []
            else:
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not (d.startswith(".") and d not in PROJECT_MARKERS)]
            for n in entries:
                if (agent := PROJECT_MARKERS.get(n)) and Path(cur) not in homes:
                    found.setdefault(agent, []).append(cur)
    return {k: sorted(set(v)) for k, v in found.items()}


def user_homes() -> list[Path]:
    """Home directories to inventory: all users' when root (state lives under each user's home), else the caller's."""
    me = Path.home()
    if not hasattr(os, "geteuid") or os.geteuid() != 0:
        return [me]
    found = {me}
    for base in ("/home", "/Users"):
        found |= {p for p in Path(base).glob("*") if p.is_dir() and p.name != "Shared"}
    try:
        import pwd
        found |= {Path(u.pw_dir) for u in pwd.getpwall() if u.pw_uid >= 1000 and Path(u.pw_dir).is_dir()}
    except ImportError:
        pass
    return sorted(found)


def _merge(a: Result, b: Result) -> None:
    seen = {i["path"] for i in a.installs}
    a.installs += [i for i in b.installs if i["path"] not in seen]
    if b.usage:
        u = a.usage
        a.usage = {"first_used": min(u["first_used"], b.usage["first_used"]),
                   "last_used": max(u["last_used"], b.usage["last_used"]),
                   "files_examined": u["files_examined"] + b.usage["files_examined"],
                   "most_recent_file": (b if b.usage["last_used"] > u["last_used"] else a).usage["most_recent_file"]} if u else b.usage
    a.credentials["files"] += b.credentials["files"]
    a.credentials["env_vars_set"] = sorted(set(a.credentials["env_vars_set"]) | set(b.credentials["env_vars_set"]))
    a.credentials["has_access"] |= b.credentials["has_access"]
    a.mcp_servers = sorted(set(a.mcp_servers) | set(b.mcp_servers))
    a.projects = sorted(set(a.projects) | set(b.projects))


def scan(probe: bool = True, project_roots: list[Path] | None = None, depth: int = 4,
         homes: list[Path] | None = None) -> list[Result]:
    homes = homes if homes is not None else user_homes()
    projects = scan_projects(project_roots if project_roots is not None else homes, depth, homes)
    merged: dict[str, Result] = {}
    for home in homes:
        for spec in CATALOG:
            r = Result(spec.name, spec.kind, find_installs(spec, probe, home), usage_stats(spec, home),
                       credential_info(spec, home), mcp_servers(spec, home), projects.get(spec.name, []))
            if not (r.installs or r.usage or r.projects or r.credentials["files"]):
                continue
            if spec.name in merged:
                _merge(merged[spec.name], r)
            else:
                merged[spec.name] = r
    return list(merged.values())


def timeline(results: list[Result]) -> list[dict]:
    ev = []
    for r in results:
        if r.usage:
            ev.append({"time": r.usage["first_used"], "agent": r.name, "event": "first activity observed"})
            ev.append({"time": r.usage["last_used"], "agent": r.name, "event": "last activity observed"})
        for f in r.credentials["files"]:
            ev.append({"time": f["created"], "agent": r.name, "event": f"credential file created: {f['path']}"})
            ev.append({"time": f["modified"], "agent": r.name, "event": f"credential file modified: {f['path']}"})
    return sorted(ev, key=lambda e: e["time"] or "")


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="aiinv", description="Inventory AI agent tooling on this machine.")
    ap.add_argument("--json", action="store_true", help="emit JSON")
    ap.add_argument("--no-exec", action="store_true", help="never run binaries to read versions")
    ap.add_argument("--root", action="append", type=Path, help="project scan root (default: home); repeatable")
    ap.add_argument("--home", action="append", type=Path, help="user home to inventory (default: yours; all users when root); repeatable")
    ap.add_argument("--depth", type=int, default=4, help="project scan depth")
    a = ap.parse_args(argv)
    res = scan(not a.no_exec, a.root, a.depth, a.home)
    tl = timeline(res)
    if a.json:
        json.dump({"platform": sys.platform, "scanned_at": iso(datetime.now().timestamp()),
                   "agents": [r.__dict__ for r in res], "timeline": tl}, sys.stdout, indent=2)
        print()
        return 0
    for r in res:
        print(f"\n== {r.name} [{r.kind}]")
        for i in r.installs:
            print(f"  install: {i['type']:<10} {i['version'] or '?':<12} {i['path']}")
        if r.usage:
            print(f"  usage:   first {r.usage['first_used']}  last {r.usage['last_used']}  ({r.usage['files_examined']} files)")
        c = r.credentials
        print(f"  creds:   {'ACCESS LIKELY' if c['has_access'] else 'none found'}"
              + (f"  env={','.join(c['env_vars_set'])}" if c["env_vars_set"] else ""))
        for f in c["files"]:
            print(f"           file {f['path']} mode={f['mode']} modified={f['modified']}")
        if r.mcp_servers:
            print(f"  mcp:     {', '.join(r.mcp_servers)}")
        if r.projects:
            print(f"  projects ({len(r.projects)}): " + ", ".join(r.projects[:5]) + (" ..." if len(r.projects) > 5 else ""))
    print("\n== Timeline")
    for e in tl:
        print(f"  {e['time']}  {e['agent']}: {e['event']}")
    return 0

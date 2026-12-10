#!/usr/bin/env python3
"""Install the muppet-show agents into Claude Code.

Reads agents/*.agent-spec.json and writes:
  ~/.claude/agents/<name>.md      one subagent per spec
  ~/.claude/skills/<skill>        a symlink to each skill in this repo

Context files and skills are referenced by absolute path into this repo, so
edits to context/ and skills/ take effect without reinstalling. Edits to an
agent spec need a re-run. Keep this clone where it is; if you move it, re-run.

Each installed agent is stamped with the last commit that changed its spec or
this script, and knows how to check itself ("are you current?").

Usage:
  ./install.py                     install every agent
  ./install.py statler waldorf     install only these agents
  ./install.py --dry-run           show what would change
  ./install.py --uninstall         remove everything this script installed
  ./install.py --force             overwrite files this script did not create
"""
import argparse
import json
import os
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parent
MANIFEST = REPO / ".installed.json"


def load_specs(names):
    specs = {}
    for p in sorted((REPO / "agents").glob("*.agent-spec.json")):
        spec = json.loads(p.read_text())
        specs[spec["name"]] = spec
    unknown = set(names) - specs.keys()
    if unknown:
        sys.exit(f"Unknown agent(s): {', '.join(sorted(unknown))}. Known: {', '.join(specs)}")
    return {n: s for n, s in specs.items() if not names or n in names}


def files_to_read(spec):
    paths = [REPO / "context" / c for c in spec.get("context", [])]
    paths += [REPO / "skills" / s / "SKILL.md" for s in spec.get("skills", [])]
    for p in paths:
        if not p.exists():
            sys.exit(f"{spec['name']}: missing file {p}")
    return paths


def build_stamp(spec):
    """Last commit that changed this agent's installed text (its spec or this script), plus -dirty if either has uncommitted edits."""
    paths = [f"agents/{spec['name']}.agent-spec.json", "install.py"]
    try:
        git = ["git", "-C", str(REPO)]
        commit = subprocess.run(git + ["log", "-1", "--format=%h", "--", *paths],
                                capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(git + ["status", "--porcelain", "--", *paths],
                               capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    return (commit or "uncommitted") + ("-dirty" if dirty else "")


def agent_file(spec):
    front = ["---", f"name: {spec['name']}", f"description: {json.dumps(spec['description'], ensure_ascii=False)}"]
    if spec.get("tools") is not None:  # null means: inherit every tool the session has
        front.append(f"tools: {', '.join(spec['tools'])}")
    front.append("---")
    stamp = build_stamp(spec)
    preamble = [
        f"Paths such as context/..., skills/... and agents/... are relative to the muppet-show repo at {REPO}.",
        f"Installed build: {stamp} (last commit that changed agents/{spec['name']}.agent-spec.json or install.py).",
        "If asked whether you are current or up to date: if you can run commands, run "
        f"`git -C {REPO} fetch -q && git -C {REPO} status -sb` (is the clone behind GitHub?) and "
        f"`{REPO}/install.py --dry-run {spec['name']}` (\"update\" means this installed copy is stale, \"same\" means current). "
        "Report your build, both results, and the fix if needed: `git pull && ./install.py` in the repo. "
        "If you cannot run commands, report your build and give those commands to the user to run.",
    ]
    reads = files_to_read(spec)
    if reads:
        preamble.append("Before responding, read these files:")
        preamble += [f"- {p}" for p in reads]
    return "\n".join(front) + "\n\n" + "\n".join(preamble) + "\n\n" + spec["prompt"] + "\n"


def plan(specs, home):
    """Return [(kind, path, payload)]: kind is 'file' (payload=text) or 'link' (payload=target)."""
    items, seen = [], set()
    for spec in specs.values():
        candidates = [("file", home / ".claude/agents" / f"{spec['name']}.md", agent_file(spec))]
        candidates += [("link", home / ".claude/skills" / s, REPO / "skills" / s) for s in spec.get("skills", [])]
        for it in candidates:
            if it[1] not in seen:  # a skill shared by two agents shows up twice
                seen.add(it[1])
                items.append(it)
    return items


def read_manifest():
    try:
        return set(json.loads(MANIFEST.read_text()))
    except (FileNotFoundError, ValueError):
        return set()


def is_link_to(path, target):
    return path.is_symlink() and pathlib.Path(os.readlink(path)) == target


def install(specs, home, dry, force):
    manifest = read_manifest()
    skipped = 0
    for kind, path, payload in plan(specs, home):
        exists = path.exists() or path.is_symlink()
        ours = str(path) in manifest or (kind == "link" and is_link_to(path, payload))
        if exists and not force and not ours:
            print(f"skip    {path} (exists and was not installed by this script; use --force)")
            skipped += 1
            continue
        unchanged = exists and (
            (kind == "file" and not path.is_symlink() and path.is_file() and path.read_text() == payload)
            or (kind == "link" and is_link_to(path, payload))
        )
        if unchanged:
            print(f"same    {path}")
        else:
            print(f"{'update ' if exists else 'create '} {path}")
            if not dry:
                path.parent.mkdir(parents=True, exist_ok=True)
                if exists:
                    if path.is_dir() and not path.is_symlink():
                        sys.exit(f"{path} is a real directory; remove it yourself first")
                    path.unlink()
                if kind == "file":
                    path.write_text(payload)
                else:
                    path.symlink_to(payload, target_is_directory=True)
        manifest.add(str(path))
    if not dry:
        MANIFEST.write_text(json.dumps(sorted(manifest), indent=2) + "\n")
    if skipped:
        print(f"\n{skipped} item(s) skipped.")
    if dry:
        print("\nDry run: nothing written.")


def uninstall(dry):
    manifest = read_manifest()
    if not manifest:
        print("Nothing recorded as installed.")
        return
    for p in sorted(manifest):
        path = pathlib.Path(p)
        if path.exists() or path.is_symlink():
            print(f"remove  {path}")
            if not dry:
                path.unlink()
    if dry:
        print("\nDry run: nothing removed.")
    else:
        MANIFEST.unlink()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("agents", nargs="*", help="agent names (default: all)")
    ap.add_argument("--uninstall", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--home", type=pathlib.Path, default=pathlib.Path.home(), help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.uninstall:
        return uninstall(a.dry_run)
    install(load_specs(a.agents), a.home.expanduser(), a.dry_run, a.force)


if __name__ == "__main__":
    main()

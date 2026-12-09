#!/usr/bin/env python3
"""Install the muppet-show agents into Claude Code and/or Kiro.

Reads agents/*.agent-spec.json and writes:
  Claude Code: ~/.claude/agents/<name>.md, plus a symlink per skill in ~/.claude/skills/
  Kiro:        ~/.kiro/agents/<name>.json

Context files and skills are referenced by absolute path into this repo, so
edits to context/ and skills/ take effect without reinstalling. Edits to an
agent spec need a re-run. Keep this clone where it is; if you move it, re-run.

Usage:
  ./install.py                     install every agent for Claude Code and Kiro
  ./install.py statler waldorf     install only these agents
  ./install.py --only claude       one tool only (claude or kiro)
  ./install.py --dry-run           show what would change
  ./install.py --uninstall         remove everything this script installed
  ./install.py --force             overwrite files this script did not create
"""
import argparse
import json
import os
import pathlib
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


def resource_paths(spec):
    paths = [REPO / "context" / c for c in spec.get("context", [])]
    paths += [REPO / "skills" / s / "SKILL.md" for s in spec.get("skills", [])]
    for p in paths:
        if not p.exists():
            sys.exit(f"{spec['name']}: missing file {p}")
    return paths


def full_prompt(spec, read_files):
    lines = [
        f"Paths such as context/..., skills/... and agents/... are relative to the "
        f"muppet-show repo at {REPO}."
    ]
    if read_files:
        lines.append("Before responding, read these files:")
        lines += [f"- {p}" for p in resource_paths(spec)]
    return "\n".join(lines) + "\n\n" + spec["prompt"]


def claude_agent(spec):
    front = ["---", f"name: {spec['name']}", f"description: {json.dumps(spec['description'], ensure_ascii=False)}"]
    tools = spec.get("claude", {}).get("tools")
    if tools is not None:  # None means: inherit every tool the session has
        front.append(f"tools: {', '.join(tools)}")
    front.append("---")
    return "\n".join(front) + "\n\n" + full_prompt(spec, read_files=True) + "\n"


def kiro_agent(spec):
    kiro = spec.get("kiro", {})
    out = {
        "name": spec["name"],
        "description": spec["description"],
        # Kiro loads `resources` into context itself, so no read-these-files list.
        "prompt": full_prompt(spec, read_files=False),
        "mcpServers": kiro.get("mcpServers", {}),
        "tools": kiro.get("tools", []),
        "allowedTools": kiro.get("allowedTools", []),
        "resources": [f"file://{p}" for p in resource_paths(spec)],
    }
    if spec.get("requiresMcp"):
        out["includeMcpJson"] = True  # pick up servers from ~/.kiro/settings/mcp.json
    return json.dumps(out, indent=2, ensure_ascii=False) + "\n"


def plan(specs, tools, home):
    """Return [(kind, path, payload)]: kind is 'file' (payload=text) or 'link' (payload=target)."""
    items = []
    for spec in specs.values():
        if "claude" in tools:
            items.append(("file", home / ".claude/agents" / f"{spec['name']}.md", claude_agent(spec)))
            for s in spec.get("skills", []):
                items.append(("link", home / ".claude/skills" / s, REPO / "skills" / s))
        if "kiro" in tools:
            items.append(("file", home / ".kiro/agents" / f"{spec['name']}.json", kiro_agent(spec)))
    # A skill shared by two agents shows up twice.
    seen, unique = set(), []
    for it in items:
        if it[1] not in seen:
            seen.add(it[1])
            unique.append(it)
    return unique


def read_manifest():
    try:
        return set(json.loads(MANIFEST.read_text()))
    except (FileNotFoundError, ValueError):
        return set()


def write_manifest(paths, dry):
    if not dry:
        MANIFEST.write_text(json.dumps(sorted(paths), indent=2) + "\n")


def ours(path, kind, payload, manifest):
    if str(path) in manifest:
        return True
    if kind == "link" and path.is_symlink():
        return pathlib.Path(os.readlink(path)) == payload
    return False


def install(specs, tools, home, dry, force):
    manifest = read_manifest()
    skipped = 0
    for kind, path, payload in plan(specs, tools, home):
        exists = path.exists() or path.is_symlink()
        if exists and not force and not ours(path, kind, payload, manifest):
            print(f"skip    {path} (exists and was not installed by this script; use --force)")
            skipped += 1
            continue
        unchanged = exists and (
            (kind == "file" and not path.is_symlink() and path.read_text() == payload)
            or (kind == "link" and path.is_symlink() and pathlib.Path(os.readlink(path)) == payload)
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
    write_manifest(manifest, dry)

    needs = sorted({m for s in specs.values() for m in s.get("requiresMcp", [])})
    if needs:
        print("\nSome agents need MCP servers you configure yourself: " + ", ".join(needs))
        print("  Claude Code: claude mcp add --scope user <name> -- <command>")
        print("  Kiro:        add them to ~/.kiro/settings/mcp.json")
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
    if not dry:
        MANIFEST.unlink()
    else:
        print("\nDry run: nothing removed.")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("agents", nargs="*", help="agent names (default: all)")
    ap.add_argument("--only", choices=["claude", "kiro"], help="install for one tool only")
    ap.add_argument("--uninstall", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--home", type=pathlib.Path, default=pathlib.Path.home(), help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.uninstall:
        return uninstall(a.dry_run)
    tools = [a.only] if a.only else ["claude", "kiro"]
    install(load_specs(a.agents), tools, a.home.expanduser(), a.dry_run, a.force)


if __name__ == "__main__":
    main()

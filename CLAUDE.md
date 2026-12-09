# muppet-show

Personal Claude Code agents. Specs live in `agents/*.agent-spec.json`; `install.py` turns them into `~/.claude/agents/<name>.md` and symlinks skills into `~/.claude/skills/`.

## Keep README.md current

Any change that affects what README.md describes must update README.md in the same commit. That includes:

- adding, removing, or renaming an agent (the cast table)
- changing an agent's role enough that its table row is wrong
- adding or removing a skill or a context file (the Skills/Context line)
- changing `install.py` options or behavior, or the spec format (the Install and Spec format sections)

Before committing, re-read README.md against the repo and fix anything stale.

## Content rules

This repo is public. Keep employer-internal names, tools, URLs, and colleague names out of it, except the Dave and Joe references in `context/daves-day-1-culture-kb.md`, which are intentional.

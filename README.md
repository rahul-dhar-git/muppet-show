# muppet-show

rdhar's personal Claude Code agents, Muppet-named. Each agent is defined once in `agents/<name>.agent-spec.json`, and `install.py` turns it into a Claude Code subagent.

## The cast

| Agent | Role | Why the name |
|-------|------|--------------|
| **fozzie** | Digital twin — drafts replies, messages, and docs in rdhar's voice, then sends on his behalf after he approves; every send carries an AI disclosure line | Fozzie works hard to land it for the audience — earnest, warm, careful under the corny exterior; the name is the mascot, the voice stays rdhar's |
| **statler** | Writing reviewer — feedback only, never rewrites; runs the `doc-review-checklist` skill | Statler is the balcony critic whose whole job is to critique the show, never perform in it |
| **waldorf** | Code reviewer — iterative review → fix → build → loop → create/update PR | Waldorf is Statler's balcony partner; Statler reviews writing, Waldorf reviews code |
| **swedish-chef** | Agent builder — scopes and writes new agent specs in this repo | The Swedish Chef is the Muppet who makes things |

Skills: `doc-review-checklist` (used by statler). Context: `personality.txt`, `me-directives.md`, `ai-writing-tropes.md`, `daves-day-1-culture-kb.md`.

## Install

Needs Python 3 (no other dependencies).

```bash
git clone https://github.com/rahul-dhar-git/muppet-show.git ~/Code/muppet-show
cd ~/Code/muppet-show
./install.py --dry-run   # preview
./install.py             # install every agent
```

This writes `~/.claude/agents/<name>.md` for each agent, plus a symlink for each skill in `~/.claude/skills/`. Then run one with `claude --agent statler`, or ask for one by name in a session ("have statler review this doc").

Other options:

```bash
./install.py statler waldorf   # only these agents
./install.py --uninstall       # remove everything the script installed
./install.py --force           # overwrite same-named agents the script did not create
```

The installed agents point at `context/` and `skills/` in your clone by absolute path, so keep the clone where it is (re-run the script if you move it).

## Updating

```bash
git pull && ./install.py
```

Edits to `context/` and `skills/` take effect without reinstalling. Edits to an agent spec need `./install.py` again.

To check whether an installed agent is current, ask it ("are you current?"). Each agent is stamped at install with the last commit that changed its spec or `install.py`, and it checks itself against the repo and GitHub. Agents that can't run commands (statler) report their stamp and give you the commands. Or check yourself:

```bash
git fetch && git status -sb   # is the clone behind GitHub?
./install.py --dry-run        # "update" = installed copy is stale, "same" = current
```

## Spec format

```json
{
  "name": "statler",
  "description": "One line on what it does",
  "prompt": "System prompt",
  "context": ["personality.txt"],
  "skills": ["doc-review-checklist"],
  "tools": ["Read"]
}
```

- `context`: files in `context/` the agent reads before responding.
- `skills`: skills in `skills/`, installed into `~/.claude/skills/`.
- `tools`: the Claude Code tools the agent may use. `null` means it inherits every tool in the session (Claude Code still asks before tools that need approval).

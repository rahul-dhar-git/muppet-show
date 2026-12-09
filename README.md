# muppet-show

rdhar's personal AI agents, Muppet/Sesame-Street named. Each agent is defined once in `agents/<name>.agent-spec.json`, and `install.py` turns it into a Claude Code subagent and a Kiro agent.

## The cast

| Agent | Role | Why the name |
|-------|------|--------------|
| **fozzie** | Digital twin — drafts replies, messages, and docs in rdhar's voice, then sends on his behalf after he approves; every send carries an AI disclosure line | Fozzie works hard to land it for the audience — earnest, warm, careful under the corny exterior; the name is the mascot, the voice stays rdhar's |
| **statler** | Writing reviewer — feedback only, never rewrites; runs the `doc-review-checklist` skill | Statler is the balcony critic whose whole job is to critique the show, never perform in it |
| **waldorf** | Code reviewer — iterative review → fix → build → loop → create/update PR | Waldorf is Statler's balcony partner; Statler reviews writing, Waldorf reviews code |
| **beaker** | Program review engine — runs the same status-report procedure every cycle; program specifics come from a `cpr-<program>` skill | Beaker is the lab assistant who runs the same experiment every time |
| **swedish-chef** | Agent builder — scopes and writes new agent specs in this repo | The Swedish Chef is the Muppet who makes things |

Skills: `doc-review-checklist` (used by statler). Context: `personality.txt`, `me-directives.md`, `ai-writing-tropes.md`, `daves-day-1-culture-kb.md`.

## Install

Needs Python 3 (no other dependencies).

```bash
git clone https://github.com/rahul-dhar-git/muppet-show.git ~/Code/muppet-show-agents
cd ~/Code/muppet-show-agents
./install.py --dry-run   # preview
./install.py             # install every agent for Claude Code and Kiro
```

This writes:

- **Claude Code:** `~/.claude/agents/<name>.md`, plus a symlink for each skill in `~/.claude/skills/`
- **Kiro:** `~/.kiro/agents/<name>.json`

Then use them:

- Claude Code: `claude --agent statler`, or ask for one by name in a session ("have statler review this doc")
- Kiro: `kiro-cli chat --agent statler`

Other options:

```bash
./install.py statler waldorf   # only these agents
./install.py --only claude     # only Claude Code (or: --only kiro)
./install.py --uninstall       # remove everything the script installed
./install.py --force           # overwrite same-named agents the script did not create
```

The installed agents point at `context/` and `skills/` in your clone by absolute path, so keep the clone where it is (re-run the script if you move it).

## Updating

```bash
git pull && ./install.py
```

Edits to `context/` and `skills/` take effect without reinstalling. Edits to an agent spec need `./install.py` again.

## MCP servers

fozzie and beaker use Slack, Outlook, and Asana through MCP servers named `slack-mcp`, `outlook-mcp`, and `asana-mcp`. The specs don't ship those servers; configure them yourself under those names:

- Claude Code: `claude mcp add --scope user slack-mcp -- <command>`
- Kiro: add them to `~/.kiro/settings/mcp.json`

statler, waldorf, and swedish-chef need no MCP servers.

## Spec format

```json
{
  "name": "statler",
  "description": "One line on what it does",
  "prompt": "System prompt",
  "context": ["personality.txt"],
  "skills": ["doc-review-checklist"],
  "requiresMcp": [],
  "kiro": { "mcpServers": {}, "tools": ["read"], "allowedTools": ["read"] },
  "claude": { "tools": ["Read"] }
}
```

- `context`: files in `context/`. Kiro loads them as resources; Claude Code agents are told to read them first.
- `kiro.tools` / `kiro.allowedTools`: tools available / auto-approved in Kiro.
- `claude.tools`: the tools the Claude Code subagent may use. `null` means it inherits every tool in the session (Claude Code still asks before tools that need approval).

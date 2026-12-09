# muppet-show

## Overview

A package of AI agents, skills, and context files for extending Kiro and Claude Code. Each agent ships with both Kiro (`kiroCli`) and Claude Code (`claudeCli`) client config in one `agent-spec.json`.

## The cast

rdhar's personal agents, Muppet/Sesame-Street named.

| Agent | Role | Why the name |
|-------|------|--------------|
| **fozzie** | Digital twin — drafts replies, messages, and docs in rdhar's voice, then sends on his behalf after he approves; every send carries an AI disclosure line | Fozzie works hard to land it for the audience — earnest, warm, careful under the corny exterior; the name is the mascot, the voice stays rdhar's |
| **statler** | Writing reviewer — feedback only, never rewrites; runs the `doc-review-checklist` skill | Statler is the balcony critic whose whole job is to critique the show, never perform in it |
| **waldorf** | Code reviewer — iterative review → fix → build → loop → create/update PR | Waldorf is Statler's balcony partner; Statler reviews writing, Waldorf reviews code |
| **beaker** | Program review engine — runs the same status-report procedure every cycle; program specifics come from a `cpr-<program>` skill | Beaker is the lab assistant who runs the same experiment every time |
| **swedish-chef** | Agent builder — scopes and generates new `agent-spec.json` files with dual clients | The Swedish Chef is the Muppet who makes things |

Skills: `doc-review-checklist` (used by statler). Context: `personality.txt`, `me-directives.md` (used by fozzie; personality also by swedish-chef), `ai-writing-tropes.md`, `daves-day-1-culture-kb.md` (used by the doc-review checklist).

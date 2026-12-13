# Contributing

Thanks for your interest in improving these skills. Issues and pull requests are welcome.

## Ground rules

- **Executable over prose.** If a check can be deterministic, it belongs in a script (Python 3.9+, standard library only), not in instructions the model has to remember.
- **Evals are part of the skill.** Any behavior change needs a fixture proving it — including a clean case that must stay clean. Run the skill's evals before opening a PR:
  ```bash
  python3 <skill-name>/evals/run_evals.py
  ```
- **Honest limits.** If a check is partial, estimated, or lab-only, the skill and its report must say so. No traffic, safety, or conformance guarantees.
- **Defensive use only.** `agent-red-team` and `agent-ready` are for systems you own or are authorized to test. Contributions that turn them into attack tooling against third parties will be declined.
- **Lean SKILL.md.** Keep the body focused; push detail into `references/` so it loads on demand. Frontmatter `name` must match the folder name; `description` states triggering conditions.

## Reporting bugs

Open an issue with the skill name, your harness (Claude Code / Cursor / Codex / other), what you asked, what happened, and — if a script is involved — the exact command and output (redact secrets first).

## Proposing a new skill

Open an issue first describing the gap it fills, the deterministic checks it would ship, and the eval fixtures that would prove it. Skills without scripts or evals are unlikely to be merged.

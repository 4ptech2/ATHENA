# AGENTS.md: retired (D147)

This project no longer uses OpenAI Codex. Since D147 (Boss, 6 Dec 2026) **Claude Code** does all the work: it writes
ATHENA's recipes (ATHENA.exe runs the Claude Code CLI, `claude -p`), and it builds, checks, commits and merges every
change through branches and pull requests. Codex's helper role (D83: advice, VCL practice, code proposed through a
`codex_changes/` folder) has ended, and that folder is no longer used.

Any AI that reads this file: read **`CLAUDE.md`**, the standing brief for this project. It wins over anything else.
If you are not Claude Code, change nothing; only advise, and only when Boss asks.

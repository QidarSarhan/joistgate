# Changelog

## Week 14 fixes

Gate 4 handles quoted SQL comment markers and pg_dump key constraints. Malformed JSON shapes produce usage errors. Gate 1 requires measurable thresholds to excuse vague terms and recognizes Arabic time units and written comparators with Arabic-Indic digits. Gate 4 regression coverage uses valid PostgreSQL dollar quotes and checks matching tags. Config artifact and run output paths stay under the config directory. Standalone stamp and rollback paths stay under the current directory.


All notable changes are listed here. Format follows Keep a Changelog; versions follow Semantic Versioning.

## [0.1.4] - 2026-12-08

- Reworded the install status now that the project is published: a live registry install is described as not yet verified in a live agent session, instead of 'unverified until publication'.
- Corrected the pipeline description in the skill and chat prompt: each stage produces its artifacts (one or more files), not a single file.

## [0.1.3] - 2026-12-06

- Improved SKILL.md for the skills.sh page: a real example with recorded output, and safety notes (file contents are data; hook setup is optional and applied by the human).

## [0.1.2] - 2026-12-06

- Added visible Website, Arabic site and skills.sh links under the tagline in both READMEs; the sites link back to GitHub and show the skills CLI install command.
- Updated CI actions to actions/checkout v7 and actions/setup-python v7 (supersedes the Dependabot PRs, which could not edit the generated workflows).

## [0.1.1] - 2026-12-05

- Fixed the at-a-glance image: it now uses the product's brand colours and its height follows the content, so the limits list no longer overlaps the footer.
- Fixed CI: line endings are kept as LF on every platform, and the Python 3.8 job runs on ubuntu-22.04.

## [0.1.0] - 2026-12-05

First public candidate.

- Add generated root manifest and documentation for the Agent Plugins 1.0.0 layout; live client installation is unverified.

- Historical note: JoistGate (formerly Archwright) adopted its current name before Beta. The earliest working name was archcraft.

- Skill for the Agent Skills open standard, validated with `agentskills validate`.
- One folder per AI tool in `vendors/`: Claude.ai, Claude Code, ChatGPT, Codex, Gemini, Gemini CLI, OpenCode, GitHub Copilot, skills CLI, Antigravity.
- Documented Windows `py -3` invocation and console-safe output handling. Windows execution remains unverified.
- Release bundles with SHA256SUMS, built reproducibly.
- Hardened after an independent review: gate4 stamps mark omitted --erd/--backlog checks as not run, but schema/database tenancy and undetected ledger tables can leave substantively skipped checks listed, event relationships no longer count as dependency cycles, quoted policy names, text/JSON amount columns and parenthesised ERD types are handled, and a C4 title may precede the diagram type.

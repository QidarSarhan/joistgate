<!-- Paste into your project's AGENTS.md. For tools that read AGENTS.md but not agent skills. -->
## JoistGate

When the task matches the following, read `.agents/skills/joistgate/SKILL.md` first and follow it:
Turn a product brief into a reviewed architecture spec (requirements, DDD context map, ADRs with C4 diagrams, SQL schema with tenant isolation and ledger rules, ordered backlog) and check every stage with deterministic gate scripts. Use when designing or reviewing a system architecture, or before generating migrations or application code. ساعدني أحول فكرة المنتج إلى مواصفات معمارية قبل كتابة الكود، وأحدد المتطلبات وحدود DDD وأراجع قرارات ADR ورسومات C4 وتصميم قاعدة البيانات. Not for migration lock reviews, local secret masking, MENA gateway flows, schema equivalence proofs or spreadsheet conversion.

Copy the `joistgate` skill folder to `.agents/skills/joistgate/` so the paths above resolve. Run its scripts with `python3 -I` (on Windows: `py -3 -I`); never report a check as passed without the script output.

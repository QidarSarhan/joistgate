# JoistGate

This extension bundles the `joistgate` agent skill in `skills/joistgate/`.

Activate the skill when: Turn a product brief into a reviewed architecture spec (requirements, DDD context map, ADRs with C4 diagrams, SQL schema with tenant isolation and ledger rules, ordered backlog) and check every stage with deterministic gate scripts. Use when designing or reviewing a system architecture, or before generating migrations or application code. ساعدني أحول فكرة المنتج إلى مواصفات معمارية قبل كتابة الكود، وأحدد المتطلبات وحدود DDD وأراجع قرارات ADR ورسومات C4 وتصميم قاعدة البيانات. Not for migration lock reviews, local secret masking, MENA gateway flows, schema equivalence proofs or spreadsheet conversion.

Its scripts live in `skills/joistgate/scripts/` inside this extension's directory. Run them with `python3 -I` from the skill directory (on Windows: `py -3 -I`). They need Python 3.8+ and the standard library only, and make no network calls.

Never report a check as passed unless the script printed that result for the current files.

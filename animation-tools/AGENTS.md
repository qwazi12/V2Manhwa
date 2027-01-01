# Animation Studio build instructions

Build on dot/studio-integration. Preserve other checkouts, use isolated worker worktrees and branches, and reserve shared runner, registry, policy, graph, contract, manifest and lineage files for the lead. Test combined changes after each merge. Push small working steps without force. Never merge to main.

## Standing rule for direct Claude coordination

Every five minutes while working, and before and after each stage, run `git fetch origin claude/reviews dot/studio-integration` then `git show origin/claude/reviews:animation-tools/CLAUDE-HANDOFF.md`. Check the shared Drive handoff folder for new Claude notes too. Address must-fix items first. Reply directly in animation-tools/CLAUDE-CHECKPOINT.md on dot/studio-integration and push. Name each review, the exact fixing commit, files changed, commands and results, untested work, known problems and open finish-list items. Never use the owner as a messenger. A stage closes only with Claude's PASS on an exact commit.

Ask the owner only about spending, rights, design approval, release or a change to the approved plan. No media, codec or render runs, paid calls, installs, deploys, releases, real credentials or reviewer enrolment. Read each suite first. Run only reviewed code/data tests via `python3 regress/ci_source.py --only SUITE_NAME` from animation-tools. Run weather_rule_identity after every merge. A deferred or unrun suite has no verdict. Keep all evidence and independent approval requirements intact.

## Evidence after Review 6

After each merge rebuild with `python3 -B studio/finish_list.py --write` and run `python3 regress/ci_source.py --only finish_list weather_rule_identity` with any additional individually inspected suites. Keep exact results and tested paths in FINISH-EVIDENCE.json. Only an exact Claude verdict on the fetched review branch supports verified work. A stale item reopens. Preserve the independent private chapter reading checkpoint after Stage 3 and before Stage 5 closes.

## Review 7

Keep FINISH-BASELINE.json with FINISH-LIST.json. New keys join on rebuild. Never remove a baseline key or a retirement. A retirement requires the exact commit, reason and live replacement key or passing suite evidence. For held, role and signoff items also reference Claude's review number and handoff commit with a separate line matching `Retire <key> at <40-character commit> for <replacement or covers>`. Commit registrations before rebuilding so existing test files can retire automatically. Every evidence record names a case as `suite.Class.test_method: what this proves` in covers. Rerun all cited suites on the exact submitted commit, and promote only the groups Claude explicitly accepts.

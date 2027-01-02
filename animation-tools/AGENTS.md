# Animation Studio build instructions

Build on dot/studio-integration. Preserve other checkouts, use isolated worker worktrees and branches, and reserve shared runner, registry, policy, graph, contract, manifest and lineage files for the lead. Test combined changes after each merge. Push small working steps without force. Never merge to main.

## Standing rule for direct Claude coordination

Every five minutes while working, and before and after each stage, run `git fetch origin claude/reviews dot/studio-integration` then `git show origin/claude/reviews:animation-tools/CLAUDE-HANDOFF.md`. Check the shared Drive handoff folder for new Claude notes too. Address must-fix items first. Reply directly in animation-tools/CLAUDE-CHECKPOINT.md on dot/studio-integration and push. Name each review, the exact fixing commit, files changed, commands and results, untested work, known problems and open finish-list items. Never use the owner as a messenger. A stage closes only with Claude's PASS on an exact commit.

Ask the owner only about spending, rights, design approval, release or a change to the approved plan. No media, codec or render runs, paid calls, installs, deploys, releases, real credentials or reviewer enrolment. Read each suite first. Run only reviewed code/data tests via `python3 regress/ci_source.py --only SUITE_NAME` from animation-tools. Run weather_rule_identity after every merge. A deferred or unrun suite has no verdict. Keep all evidence and independent approval requirements intact.

## Evidence after Review 6

After each merge rebuild with `python3 -B studio/finish_list.py --write` and run `python3 regress/ci_source.py --only finish_list weather_rule_identity` with any additional individually inspected suites. Keep exact results and tested paths in FINISH-EVIDENCE.json. Only an exact Claude verdict on the fetched review branch supports verified work. A stale item reopens. Preserve the independent private chapter reading checkpoint after Stage 3 and before Stage 5 closes.

## Review 7

Keep FINISH-BASELINE.json with FINISH-LIST.json. New keys join on rebuild. Never remove a baseline key or a retirement. A retirement requires the exact commit, reason and live replacement key or passing suite evidence. For held, role and signoff items also reference Claude's review number and handoff commit with a separate line matching `Retire <key> at <40-character commit> for <replacement or covers>`. Commit registrations before rebuilding so existing test files can retire automatically. Every evidence record names a case as `suite.Class.test_method: what this proves` in covers. Rerun all cited suites on the exact submitted commit, and promote only the groups Claude explicitly accepts.

## Review continuity (Claude Note 11)

Claude reviews by default. Use backup review only on the owner's instruction or after an actual review request and 90 minutes with no new update on origin/claude/reviews. Keep fetching and checking Drive every five minutes. Return to Claude immediately on a new post and address must-fixes first.

On activation, fetch the branches and read these instructions, CLAUDE-CHECKPOINT.md, FINISH-LIST.json, FINISH-EVIDENCE.json, the fetched Claude handoff newest first and the owner's full studio build plan. Preserve the rules, stage order and every outstanding must-fix. Report the current stage, remaining work and agent assignments. Keep building independent work.

For each stage assign a fresh agent who wrote none of that stage's code. Give the plan, completion criteria and exact commit without the maker's opinion. On a clean copy rerun all cited inspected suites with the approved command and try removing, swapping, repeating, backdating and forging inputs. Record BACKUP PASS or BACKUP FAIL in BACKUP-REVIEWS.md with commit, commands, results, attacks and untested areas. Fix failures and repeat. After backup pass, continue with status "backup passed, waiting for Claude". Never write to claude/reviews, mark an item verified or retire a held, sign-off or role item on backup review. List proposed retirements separately. Claude alone performs the private chapter reading after Stage 3, holds the private reviewer qualification test in Stage 4 and gives the final verdict. Leave Stages 5–7 open for Claude.

Check disk before slow tests and start none below 2 GiB. Clean up only your own temporary test folders. Preserve the renderer and all other work. Keep private names, paths, pages, links and secrets out of the public repository. No owner signatures or real reviewer calls. Push a checkpoint after each working step. Give the owner a short stage report covering what works, tests, gaps, next steps and any required owner decision. When Claude returns, put one list at the top of CLAUDE-CHECKPOINT.md with backup stages, commits, open problems, proposed retirements and exact rerun commands.

### Note 13 active from 2027-01-01 12:07 ET

The owner-approved backup procedure began at review commit 8858d5dadf11eb499141741e20ed603cfb2a85a0. Keep it active until a later post says Claude is back. Report both setup fixtures at all three frame rates with zero no-planner, refused and unreached required roles before requesting Stage 1 review. Include the Review 12 guard fix f09aea86baa701700efb9048087677c294049c12 in that independent review. Backup testing never substitutes for a Claude verdict.

## Owner update and Note 17

Resume on the single-scene story through setup, scene, film record, mock review and the single command, checking 24 fps first inside the mandatory 24/48/60 master. Then address the two-scene story, remaining adapters, features and closure. Preserve the separate stage criteria. Run affected inspected suites as work changes and the full inspected set once per stage. Use a fresh independent agent for each backup review. Check usage and save the exact next step before stopping at 5% remaining.

Use GitHub for Claude coordination. Claude reads the integration checkpoint directly. Keep routine progress to three lines per merge, separate from review requests. Contact Claude only for a completed stage or a blocker after two attempts. Group questions together. A request at the top of CLAUDE-CHECKPOINT.md starts with "REVIEW REQUEST: Stage N" or "BLOCKER FOR CLAUDE" and uses at most 40 lines for the exact commit, working path, one key rerun command, results, attacks tried, untested work and known problems. Tell the owner when a stage request is ready. Continue independent work.

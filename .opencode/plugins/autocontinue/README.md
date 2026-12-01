# BAG2JP bounded continuation

Uses OpenCode V2 `ctx.event.subscribe` (`session.execution.succeeded`) and
`ctx.session.prompt`, not a context reminder alone. Session state is durable in
plugin storage. `continuation_state arm` requires a concrete authorized task;
`done` and `blocked` stop admission. Three automatic prompts maximum per task;
an active or capped budget cannot be reset with another `arm`.

The project `_work/autocontinue.flag` remains the global kill switch. Failed
executions do not auto-retry. Unloading cancels the event subscription. No
permissions are granted by this plugin. Before asking the owner or stopping on
their request, the agent must mark `blocked`. This mechanism does not guarantee
task completion or correct agent judgment.

Tests: `node --test .opencode/plugins/autocontinue/controller.test.ts`.
Live evidence: `_work/autocontinue/log.jsonl`; isolated session
`ses_e00a5eb3affepoHJ85lBZSQ9Kt`. Initial Anthropic attempt failed on quota before
arming; subsequent trial explicitly uses `openai/gpt-6.1-sol`.

Live trial passed at 2026-11-21 18:24 UTC: `arm` at 18:24:50.462,
`FIRST_STEP_OK` followed by a completed idle boundary, automatic prompt admission
(`resumed:true,count:1`) at 18:24:52.583, `done` at 18:24:54.559, then
`SECOND_STEP_OK` and successful idle with no further continuation. Transcript:
`_work/autocontinue/isolated-test-context.json`. Controller tests: 2 passed.

API references: https://opencode.ai/docs/build/plugins/server

## Parent/child validation — failed (2026-11-21 18:27 UTC)

Real isolated parent `ses_e00a37c74ffelGMMbbVd2bEIE6`, child
`ses_e00a315c7ffeim2BQEVKW7rtg7`, both GPT. Parent reported
`EARLY_PARENT_RESUME` twice before the child completion report. Native child
report delivered `CHILD_FIRST` as completed while plugin continuation was still
running toward `CHILD_DONE`. Parent consumed all three resumes and became capped.
Thus session-scoped storage is NOT sufficient for parent/child orchestration.
This failure led to a conservative guard: child sessions never receive automatic
continuation (native child report lifecycle owns their completion); roots with
children that have no outcome or a newer busy than idle timestamp do not resume
or consume budget. Child listing is paginated. Read failures fail closed via the
controller error path. Children must complete their task within their native
execution, not deliberately end a partial turn expecting this plugin to wake them.
Evidence: `_work/autocontinue/parent-child-context.json`, `child-context.json`,
and `log.jsonl`. No production game, source, or owner session was altered by test.

Corrected live trial passed at 18:31 UTC with GPT parent
`ses_e009fbef1ffe7uYKtNjPOV8jgt`: `PARENT_WAITING`, log
`skipped:pending-children`, native final child report, `done`, `PARENT_DONE`.
Transcript assertions verify no `EARLY_PARENT_RESUME` and no plugin prompt.
Separate negative test child `ses_e009f0794ffeu2osfwRh6kCS0i` intentionally ended
while armed: log `skipped:native-child-lifecycle` at 18:31:57.829; no reactivation.
Evidence `parent-child-corrected-context.json`, `child-exclusion-context.json`
under `_work/autocontinue/`. Controller regression failed with 2 admissions before
guard, then all 3 tests passed. Scope: one-level background children, not arbitrary
multi-level trees, forks, concurrent child creation, or provider failure recovery.
# Nested/error validation — 2026-11-21

- `node --test .opencode/plugins/autocontinue/controller.test.ts`: 6 tests pass, including simulated storage failure, child-inventory failure and prompt-admission failure. Read failures consume no budget; failed admissions are bounded at three. This does not prove recovery from a real provider outage.
- Native delegation attempt: root `ses_e009d8814ffeawRURaofeQoykW`, child `ses_e009d339cffeXDe7q4ZXTajAiL`. The general child lacks a subagent tool, marked itself blocked and created no grandchild. Nested delegation is not verified.
- API-created tree: IDs in `_work/autocontinue/nested-api-ids.json`, transcripts in `nested-api-{root,child,grandchild}-context.json`. The grandchild observed intentional shell exit 7 and handled it. Merely setting `parentID` did not deliver native task-completion reports to its ancestors. Root resumed three times and exhausted its budget while child waited. **This API-created tree is not supported as a native background-task substitute; nested coordination has not passed.** No claim of recursive-tree safety or provider recovery is justified.
- The plugin's conservative exclusion of child sessions remains unchanged. These tests added regression coverage, not a nested-lifecycle implementation.

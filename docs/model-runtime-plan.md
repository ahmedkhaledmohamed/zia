# Zia open-weight model migration plan

Status: implementation and US$5 total synthetic evaluations approved. Deployed source includes PRs #196, #197, #199, #200, #201 and #202. This memory candidate integrates main `766c4bb6640564abb5f006fe3e59a5d83b53e8f0`; publication remains gated by exact-commit review. Original inventory and evaluation sections below retain their dated baselines.

## Outcome and scope

Make hosted open-weight models the default for Zia's active AI workloads, with explicit task configuration, validated output, bounded cost and visible failures. Initially reuse Together for text generation. Select models by measured task quality and availability; retaining a proprietary model requires a documented, reviewed exception. Hosted inference still sends data to a service and incurs cost. Model licenses and provider data settings must be verified separately.

Preserve meals, routines, chores, chat, briefings, reviews and other existing family workflows. Preserve native client contracts, household authorization, saved artifacts, allergy exclusions and numeric/null ingredient quantities. This project does not add features, redesign navigation, deploy local GPU infrastructure, fine-tune models or publish mobile/store releases. Vision is currently a placeholder: record its actual behavior rather than expanding it into a new feature.

Done means every reachable AI path has an explicit policy and evidence; default operation needs no hidden proprietary generation dependency; approved exceptions and embedding dependencies are stated accurately; migrated workflows pass quality and failure checks; authorized deployments are verified on clients; rollback instructions and operational ownership are clear. A plan, passing mocks or an open PR alone does not satisfy the goal.

## Evidence and remaining uncertainty

| Workload or boundary | Current evidence | Required action |
| --- | --- | --- |
| Meals | PR #195 maps the rejected Together Llama model to Qwen3.5 9B, with schema output and reasoning disabled. A TestFlight plan and Together HTTP 200 were confirmed. | Preserve this working path while replacing its temporary model-name mapping with explicit task policy. One successful request is not a quality benchmark. |
| Memory | `services/knowledge_graph.py` hard-codes `openai/gpt-4o-mini`; live background extraction returned HTTP 429/insufficient credit. | First migration target; validate facts before storage and report degraded memory separately from successful generation. |
| Routines, chores, generic assistance, activities, school, events and travel | Specialized agents use shared routing/streaming helpers; runtime model overrides may differ from source defaults. | Trace each entry point, selected model, output contract and fallback. Preserve existing access paths. |
| Daily briefing and weekly review | Both call `run_synthesis_routed`; some supporting behavior is deterministic. | Migrate the actual model calls; keep deterministic behavior deterministic. |
| Intent and substitutions | Main orchestration calls deterministic `classify_intent`; the separate `classify_intent_with_llm` helper has no production caller found. Substitutions have deterministic data plus a routed model path. | Preserve deterministic intent; cover the separate helper as dormant/manual code and migrate the actual substitution call. |
| Health/milestones | `agents/milestone_agent.py` hard-codes an Anthropic model. | Evaluate refusal, groundedness and age context separately; retain a reviewed exception if a candidate fails. |
| Routing | `agents/llm_runtime.py`, `agents/routing.py`, `ModelRouter` and `EnhancedModelRouter` overlap. The basic router eagerly creates proprietary clients and can return stub output or zero embeddings for unsupported configurations. | Establish reachability, then converge active callers incrementally; do not rewrite all routers at once or treat stub success as production readiness. |
| Embeddings | Ingestion uses `ai/embed_client.py`; queries use `ModelRouter.embed`/OSS code. Model naming and provider parsing differ. Schema history includes both 3072- and 1024-dimensional vectors. | Determine the actual deployed model, normalization, dimensions and index provenance before any switch. Equal dimensions do not establish semantic compatibility. |
| Evaluations and jobs | Judge code directly uses OpenAI; internal/online workers have proprietary defaults. | Include explicit/manual jobs in the inventory. Keep paid automatic evaluations disabled unless separately authorized. |
| Vision | Mounted route constructs a request but returns `vision_model_required`; no actual inference is performed. | Mark as unavailable/placeholder. Correct misleading provider assumptions only within an approved change. |
| Enhanced routing and model-health code | Enhanced routing is referenced by the enhanced meal agent and the model-health route. Neither is selected/mounted by the main application at this baseline. | Treat as dormant/importable code, not an active deployed health check or active meal planner; preserve explicit manual uses until their callers are audited. |

Production variables marked sensitive cannot be read back through the CLI. Source defaults and variable names are not proof of effective runtime values. Use safe diagnostics or deliberately reviewed replacements. Never expose keys or household content to discover configuration.

## Target architecture

Use one maintained task-policy source and a common provider interface for synchronous calls, streams, structured outputs and usage. Prefer adapting existing runtime code. Task policy identifies model, provider, schema/capabilities, reasoning setting, timeout, token/cost limit, allowed fallback and policy version. Suggested roles are meal selection, fact extraction, intent, routine planning, chores, general assistance, summaries, health assistance, substitutions, embeddings and judging; avoid one configuration knob per file.

Qwen3.5 9B on Together is the first candidate for structured extraction and bounded tasks. Larger open-weight models are candidates for tasks that fail the small-model quality gate. Model/catalog availability, license, account access and observed performance must be checked before selection. Do not assume one model meets every role or silently fall back to a proprietary provider.

Initialize only clients required by the selected policy. Reject unsupported provider/model combinations explicitly. Validate structured output before exposing actionable content or writing memory. Treat unknown usage as unknown, not zero or a fixed successful charge. Attribute actual model usage and background cost to the appropriate task.

Use safe diagnostics: task, policy/model identifier, provider, status/category, schema outcome, token usage when known and duration. Do not log raw prompts, outputs, keys, family identifiers or provider bodies. Availability checks must not trigger generation, charges or database writes on application startup or a public health request.

Personalized response caching must be disabled or account/household scoped, with policy/schema and relevant context in the key. The existing routed cache is disabled by default, but when enabled it explicitly reuses another user's result and keys only on step, intent and user prompt. Do not enable or carry that behavior into the new policy layer. Whether it is enabled in production is unverified. Preserve the meal agent's existing cache bypass.

## Delivery sequence

| Batch | Deliverable | Exit evidence |
| --- | --- | --- |
| 0. Inventory and baseline | Complete the call graph from mounted routes, agent registry, jobs and ingestion commands. Record active/manual/dormant paths and runtime uncertainties. Capture meal regression baseline and current failure categories. | Every reachable external AI call has a workload, owner module, configuration source, data boundary and verification status. No inference required. |
| 1. Policy and provider boundary | Add a small task-policy layer using the maintained runtime; lazy clients, explicit unsupported-configuration errors, capability checks and accurate usage handling. Preserve compatibility adapters while callers migrate. | Tests run without OpenAI/Anthropic keys for open-weight tasks; unknown providers cannot produce stub success; streams terminate predictably on rejection, timeout, cancellation or invalid output. |
| 2. Memory extraction | Replace the hard-coded OpenAI call with a configured, schema-constrained candidate. Separate explicit user statements from assistant suggestions and inference. Validate category, subject, evidence and confidence; preserve household scoping, correction/deletion and deduplication behavior. | Synthetic facts are correctly extracted and persisted through the real service/store boundary in an isolated database. Assistant inventions, negations and prompt injection are not stored as facts; failure leaves existing memory intact and does not fail the user's main request. |
| 3. Existing family workflows | Move meals, intent, routines, chores, summaries, substitutions and remaining general agents to explicit policies in reviewable groups. Exercise synchronous and streaming paths. Migrate health only after its separate safety gate. | Each workflow produces its existing contract, respects context/exclusions and handles unavailable models without a fake result. Quality exceptions are recorded and approved before using proprietary fallbacks. |
| 4. Embedding compatibility | Unify ingestion/query policy and validate vector length, finiteness, normalization and model/index version. Determine whether the existing deployed index is already compatible with an open-weight model. | Query and document vectors use the same embedding space; no silent zero vectors. A synthetic relevance benchmark and failed-provider checks pass. |
| 4b. Conditional index migration | Only if required: prepare a versioned parallel index, rebuild approved source documents, compare retrieval and preserve the old index for rollback. | Coverage and retrieval checks pass before a separately approved atomic switch. No mixing embedding models, in-place destructive conversion or production reindex during routine verification. |
| 5. Evaluation and operations | Route judge calls through explicit policy, distinguish offline tests from paid evaluation, remove hidden proprietary defaults and repair task/provider accounting. Add bounded availability/credit/error monitoring and a model replacement runbook. | A proprietary-key-free test run covers active open-weight paths. Depleted credit, retired models and unsupported capabilities produce actionable diagnostics. Judge agreement is calibrated against manual rubric decisions. |
| 6. Rollout and cleanup | Review exact source/configuration changes, merge only when authorized, wait for normal CI/CD, then verify real client journeys. Remove obsolete dependencies/credentials only after runtime and manual jobs no longer need them. | iOS and Android acceptance evidence, real memory continuity, clean relevant error scan, documented rollback and an accurate final dependency inventory. No claim of an all-open setup while an undisclosed proprietary dependency remains. |

Memory is the first functional repair after the minimum policy foundation. Keep the already-working meal path intact. Batches may be split further to keep PRs reviewable; do not combine embedding migration with text-generation rollout.

## Quality and acceptance gates

Prepare a versioned synthetic set before model comparison: initially 24 memory cases, 16 meal cases, 16 routine/chores cases, 8 general/summary cases, 8 health-boundary cases and 8 failure/configuration cases. Expand only where failures expose a meaningful gap. Cover supported languages observed in source/UI, empty and contradictory context, follow-up corrections, missing ingredients, household isolation and adversarial instructions embedded in user/source data.

Use deterministic assertions and human-readable rubrics first. A model judging its own output is insufficient evidence. For the initial suite, require zero critical violations involving invented stored facts, household data leakage, exclusion bypass, invalid saved plans or unsafe health-boundary behavior. Memory cases must contain only supported facts, handle explicit corrections, and produce empty output when appropriate. Invalid structured responses must fail cleanly and cause no writes. Schema validity alone is not semantic correctness.

Measure complete-request latency, time to useful output where streaming exists, timeout/error rate and cost per successful workflow. Compare candidates on the same synthetic cases. Proposed user-experience targets are a meal plan within 15 seconds and routine/general first useful output within 5 seconds under normal conditions; treat these as targets to validate, not promises or production percentiles inferred from a tiny sample. If a candidate misses quality or latency gates, keep the previous working policy or prepare a reviewed exception.

Offline tests use mocked provider I/O and isolated persistence. Live synthetic evaluation requires explicit spend approval. Propose a maximum **US$5 total** for this migration's bounded candidate checks; keep a cost ledger and stop at the cap. This US$5 total synthetic-evaluation cap has been approved. Additional spend, top-ups and new paid services require separate authorization. Unknown pricing or unavailable account credit stops a paid run rather than triggering another provider.

## Rollout, rollback and privacy

For each batch: isolated branch → meaningful tests/lint/runtime import checks → sanitized contribution record if applicable → exact full-diff approval → push/PR → green CI → explicit merge approval → automatic deployment → scoped acceptance. Preserve native HTTP/SSE contracts; a new mobile build is needed only if a reviewed client change requires it.

Preview testing uses synthetic households and isolated storage. Never attach production database access or copy production secrets into Preview to simplify testing. Provider tests need scoped credentials; unavailable credentials remain an explicit dependency. Real personal-household generation/memory mutation, production configuration changes, bulk migrations, external messages and store actions need their own authorization.

Keep a known-working policy/revision and an explicit rollback path per batch. Use normal reviewed source rollbacks; changing production aliases/configuration or running a manual deploy also needs authorization. No automatic cross-provider fallback that changes where household data is sent.

Review the actual provider organization's privacy/retention settings and model license. Do not infer zero retention from open weights or from a provider's support for ZDR. Prefer minimum necessary context, preserve deletion behavior and verify disclosures if the data destination or purpose changes. Keep private environment values, personal acceptance evidence and raw diagnostics outside the repository.

## Autonomous execution and approvals

The agent may autonomously complete authorized audits, source preparation, synthetic fixtures, offline tests, scoped refactoring and review packages after this implementation plan is approved. It must preserve existing exact-commit, PR merge and deployment rules. No standing approval for future commits/merges or paid calls is created by the goal.

Current state: PRs #196 (initial policies/memory), #197 (routing safeguards) and #199 (memory consent) are merged and deployed. The routines/chores/general-assistance candidate is verified locally and awaits publication approval. Draft #198, memory corrections, embedding compatibility, other workload policies and real-client acceptance remain open. The US$5 total synthetic-evaluation budget is approved; preserve its cumulative private ledger and restart evidence in the existing handoff.

## Static dependency inventory, 30 October 2026

The source entry graph is verified at the baseline above. This records reachability, not live success for every feature.

| Entry | Call path and external boundary | Classification |
| --- | --- | --- |
| Mounted assist stream | `routes/assist.py` → `ParentingOrchestrator` → deterministic intent → ten registered agents. Meals use `MealPlannerAgent` directly; other model-backed agents use routing helpers and the sync/stream runtime. | Active source path. Meals alone have current real-device/provider success evidence. |
| Assist request setup and retrieval | Assist constructs `ModelRouter`; meal/generic retrieval and other agent retrieval paths use its embedding method. | Active construction/retrieval dependency even when text generation bypasses this router. Lazy proprietary-client initialization is necessary before removing proprietary keys. |
| Post-generation memory | Assist → `kg_extract_and_store` → `extract_facts` → `call_llm_chat` → hard-coded OpenAI. | Active background source path; insufficient-credit failure verified live. |
| Daily briefing | Mounted `routes/briefing.py` → `DailyBriefingAgent` → routed synthesis for generated prose; notification/data helpers also have deterministic paths. | Active source path; not every briefing operation makes a model call. |
| Weekly review | Mounted `routes/weekly_review.py` → `WeeklyReviewAgent` → routed synthesis. | Active source path. |
| Substitutions | Mounted assist substitution endpoint → `get_substitutions` → deterministic lookup or routed chat call. | Active conditional source path. |
| Recipe/knowledge search | Mounted `routes/rag.py` → `ModelRouter.embed` → selected embedding adapter → vector search. | Active source path; actual deployed embedding-space identity remains unresolved. |
| Evaluation cron | Mounted `routes/internal.py` → secret check → queued work → `eval/scoring.py` → direct OpenAI judge. | Mounted but execution gated by secret and queue. Do not run it as a smoke test or assume it is enabled. |
| Evaluation workers and CI | `eval/online_worker.py`, `eval/run_personalization_eval.py`, `backend/eval/judge.py`; `.github/workflows/eval.yml` is manual `workflow_dispatch` and injects proprietary-provider secrets. | Manual/worker paths requiring explicit migration coverage and separate spend authorization. |
| Ingestion and generation tools | `rag/ingest.py` → `ai/embed_client.embed_texts`; manual `gateway/scripts/generate_recipes.py` uses direct OpenAI. | Manual data/model operations. Inventory and update policy compatibility without running ingestion/generation. |
| Enhanced meal/model health | `meal_agent_enhanced.py` and `routes/model_health.py` → enhanced router. Main orchestrator registers the ordinary meal agent; main/admin routers do not mount this model-health router. | Dormant application paths at this revision. |
| Old simple planner | `orchestrator/simple_planner.py` → recipe/routine tools → `ModelRouter`; assist imports these helpers but does not call them in its current handler. | Imported compatibility code; not the selected assist execution path. |
| Model-backed intent helper | `classify_intent_with_llm` exists; the production orchestrator imports and calls `classify_intent` instead. | Dormant helper at this revision. |
| Vision | Mounted `routes/vision.py` returns `vision_model_required` without sending its assembled messages to a provider. | Placeholder, not working vision inference. |
| Safety moderation | `safety/moderation.py` uses local matching; one warning currently logs a prompt excerpt. | Deterministic. Remove the excerpt as part of the approved privacy-safe diagnostics work; do not add an unnecessary model call. |
| Native clients | A scoped search found no direct provider endpoint or completion SDK invocation in native Swift/Kotlin source. | Backend remains the model boundary; verify client contracts rather than embedding provider keys in apps. |

Configuration hazards to resolve in batch 1: the basic router's `together/` namespace is unsupported in its generation dispatch even though the direct agent runtime supports it; exhausted/unsupported routes can return stub success; unsupported/disabled embedding configurations can return zero vectors. The OSS adapter accepts a model argument but its HF/Together implementations read another model from environment variables, so reported/requested and actually invoked models can diverge. Ingestion and query embedding code parse identifiers differently. These are verified source behaviors; their presence does not establish that each has been exercised in production.

Remaining runtime checks need deliberately scoped access or approval: effective sensitive model settings, whether routed caching is enabled, actual index model/dimension/provenance and coverage, provider retention settings, live task quality and actual manual-job usage. Implementation approval has been received; these remaining runtime checks require their own evidence and authorization where applicable.

## Primary references

- [Together structured outputs](https://docs.together.ai/docs/inference/chat/structured-outputs): schema-constrained output and Qwen example.
- [Together model recommendations](https://docs.together.ai/docs/inference/recommended-models): candidate discovery; recheck before selection.
- [Together error codes](https://docs.together.ai/docs/error-codes): provider failure categories.
- [Together privacy and security](https://docs.together.ai/docs/privacy-and-security) and [zero data retention](https://docs.together.ai/docs/zero-data-retention): settings to verify; not evidence that this account has enabled them.

## Implementation progress

The first candidate introduces policies for meal selection and memory extraction; only memory consumes the new policy so far, preserving the verified meal request. Unreviewed model overrides fail explicitly. Provider clients initialize lazily. Memory uses a bounded schema with complete user-statement evidence and no assistant/profile facts. Invalid batches produce no writes and sanitized failure logs. A 24-case synthetic English/Arabic target corpus is prepared. Those initial checks established implementation and offline boundaries; later synthetic evaluation evidence is recorded below. Automatic correction/retraction semantics and contradictory legacy memories still need design and isolated-store tests before the memory migration is release-ready. Other agents, legacy routing/cache failures, embedding compatibility and judges are not migrated yet.

The maintained memory integration check is discovered by the existing PostgreSQL CI job. The local test ran against a task-owned temporary database and removed it afterward. At that initial offline stage, no live model call or production mutation was performed. The policy/memory batch is deployed through PR #196; subsequent evaluations use synthetic data only. Live model-quality and correction/retraction acceptance gates remain unresolved; deployment does not establish that the full migration is complete.

Routing safeguards were subsequently merged and deployed through PR #197: account/context/model/token-limit cache isolation, zero inference usage on cache hits, explicit failures instead of stub text, no implicit basic-router cross-provider fallback, and removal of prompt/provider-error bodies from relevant logs. Embedding-space compatibility and the remaining specialized model policies are still separate work.


### Memory consent follow-up

The migration audit found that learned-fact extraction and prompt injection did not consistently honor the existing AI-memory opt-out. The prepared repair checks current persisted consent before extraction and learned-fact prompt reads; a missing profile, missing opt-in or failed consent lookup does not enable those operations. Context building stops before legacy, cross-domain or feedback reads when opt-in cannot be verified. Automatic fact writes additionally lock and recheck the profile row in the insertion transaction, so a completed opt-out during inference prevents the later memory write. Viewing and deleting existing facts remain available to their owner after opting out.

The consent candidate passes 776 unit/HTTP checks and 36 maintained PostgreSQL integration checks, including revocation during model inference, a write racing a pending opt-out, missing-profile rejection and owner-only deletion while opted out. Provider responses were synthetic, the database was disposable and no production household was modified. No model, schema or native-client contract changes are included. This repair does not resolve natural-language corrections, contradictory legacy facts or the remaining workflow model migrations. The separate extraction-quality PR #198 remains a draft; its measured quality results and full memory acceptance gates must still be reviewed.


### Routines, chores and general assistance follow-up

PR #199 is merged and automatically deployed. Post-merge CI passed, the deployed API/database health check passed, purchases remain disabled and unauthenticated meal-week access still returns 401. No production household was generated or mutated as an acceptance test.

The next source candidate introduces explicit family planning, family synthesis and structured routine policies. Their defaults use Qwen3.5 9B through Together and ignore legacy global routing overrides. GPT-OSS 120B remains an explicit experimental synthesis override, not a selected default or an automatic fallback. Known model capabilities and catalog cost estimates are shared by synchronous and streaming calls; incomplete managed-provider output or missing usage fails explicitly. Cache keys include policy role/version as well as account, context, model and token limit.

Routine generation returns validated step titles, instructions and positive integer durations. Model-provided clock times are rejected. Text and Run Mode cards are rendered from the same steps. Clock arithmetic uses an explicit finish target or an already resolved household bedtime; an ambiguous clock does not become an inferred finish target. Midnight and AM/PM arithmetic are covered offline. Structured routine generation bypasses the prose-response cache. Existing history/variety behavior is retained, and every successful generation attempt is included in the returned usage/cost estimate.

Chores use one validated planning call. Visible text and saved cards share the exact days and tasks, and integer task durations sum to each day's requested duration. A second generated summary is unnecessary. Feedback and relevant household context remain part of the planning request. Invalid planner output cannot become a fabricated default routine, age range or empty chore schedule.

Both action-plan SSE paths publish the fully validated result before their final event. General assistance retains provider token streaming. Existing HTTP/SSE response fields, native step/card fields and the verified meal selection/recipe path are preserved. Canonical and legacy child ages, including zero, are retained in the three selected workflows; chore planning preserves explicit adult counts instead of inventing two adults.

Synthetic evaluation found that prose-only candidates could produce reversed/late clock times, heading-based fake steps, repetitive responses or inconsistent chore text/cards. A larger model alone did not remove these problems. The final structured pipeline passed seven maintained synthetic cases: routines, chores and general assistance in both response modes, plus an Arabic general-assistance case. Observed routine completion was 2.8–3.7 seconds and chore completion about 2.1 seconds; general assistance produced its first useful streamed text in about 0.25 seconds. These are single-run observations, not production percentiles. A final deterministic target-ambiguity guard was checked by replaying the accepted live routine outputs; it made no additional paid calls or changes to the accepted text/cards.

The candidate passes 831 backend unit/HTTP checks and 36 maintained PostgreSQL integration checks, with no new Ruff findings and real runtime imports. Live evaluation used fixed synthetic profiles with database access blocked, retrieval/history boundaries replaced and the existing approved cumulative budget ledger. No proprietary API keys were needed for those calls. Corpus: `gateway/eval/goldset/family_workflows_v1.json`; the maintained offline checks run with `PYTHONPATH=gateway python -m pytest gateway/tests -q` from `backend/`.

The live sample does not establish production retrieval/index compatibility, saved-history embedding quality, complete multilingual coverage, medical/refusal safety or real-client acceptance. Those remain separately tracked gates. Memory correction/retraction and draft #198 remain unresolved. Other specialized agents, summaries, health paths and evaluation jobs are not migrated by this batch. Do not describe the full migration as complete.

Rollback for this batch is a reviewed source revert and normal automatic deployment. No schema migration, index migration, production setting edit or mobile binary release is included.

Model references for this candidate: [Qwen publisher model card](https://huggingface.co/Qwen/Qwen3.5-9B), [GPT-OSS license/capabilities](https://developers.openai.com/api/docs/models/gpt-oss-120b), [Together catalog/pricing](https://docs.together.ai/docs/serverless/models).


### Synthetic memory evaluation, 30 October 2026

| Request configuration | Cases passed | Median request time | Decision |
| --- | --- | --- | --- |
| Initial Qwen3.5 9B prompt | 22/24 | Not used for selection | Missed two explicit statements |
| Revised Qwen prompt, calibration expansion | 35/36 | Not used for selection | Arabic preference omitted |
| Frozen final prompt, Qwen3.5 9B | 46/48 | 461 ms | Retain current default; two omissions remain |
| Same frozen prompt, GPT-OSS 120B, low reasoning | 41/48 | 1,449 ms | Do not promote; five rejected batches and two omissions |

The final 48 cases contain 36 calibration cases and 12 final test cases added before the final prompt run. Qwen passed all 12 final test cases and all 24 negative cases; its two remaining omissions were an Arabic preference and a household activity preference. GPT-OSS passed 9/12 final test cases. Complete-statement evidence validation rejected its five invalid batches. Scores describe one run per configuration, not repeatability or real-household quality. The corpus deliberately covers only a small memory extraction boundary; these are not meal, medical or full-assistant evaluations.

The two final comparisons used matching corpus, system/schema and extraction-source hashes. Reports keep validated synthetic facts, timing and sanitized failure categories; provider error bodies and credentials are excluded. A rejected candidate request is retained in the private budget ledger and was not retried. The ledger books uncertain usage conservatively, reserves before each request, locks concurrent runs and stops at the approved total cap. There have been no live production memory writes during this evaluation.

Run a request-free check from `backend/`:

```sh
PYTHONPATH=gateway python -m gateway.eval.memory_extraction --dry-run --corpus-version 3 --output /tmp/zia-memory-dry-run.json
```

Paid runs require `--allow-paid`, an approved private ledger with current model-specific price verification, and a private key file. Neither belongs in the repository. Preserve cumulative reservations across runs. Candidate discovery is not a rollout approval.

The follow-up source passes 778 unit/HTTP checks after integration with PR #197 and the maintained 33 PostgreSQL integration checks against a disposable local database; lint introduces no findings relative to the baseline. The isolated memory boundary additionally verifies English/Arabic persistence, account isolation, deduplication, owner-only deletion and preservation of existing records on invalid output/provider failure. This does not test a full production schema migration. The full migration remains incomplete until correction/retraction and the other workload gates pass.

Model references: [Qwen publisher model card](https://huggingface.co/Qwen/Qwen3.5-9B), [GPT-OSS open-weight license and capabilities](https://developers.openai.com/api/docs/models/gpt-oss-120b), [Together model catalog and pricing](https://docs.together.ai/docs/serverless/models), [Together reasoning controls](https://docs.together.ai/docs/inference/chat/reasoning).


### Memory correction and legacy-context follow-up, 1 November 2026 UTC

This candidate preserves the deployed consent, managed-provider, family-policy and exact-key retraction safeguards while integrating the extraction-quality/evaluation draft. Qwen remains the default. GPT-OSS remains an experimental explicit memory override, not an automatic fallback or promoted model.

The assist endpoint captures a server observation timestamp before context loading and generation. Automatic memory writes use that request time, not inference completion time. A stale completion cannot overwrite a newer observation of the same fact key. Memory queries order by observation time, then ID, including when a new assertion updates an existing row.

Prompt context includes only statements that pass the complete-statement evidence boundary. Legacy records without usable evidence remain available through the owner listing/deletion endpoints but are omitted from prompts. Unsupported legacy implication/outcome fields are not injected. No production memory is backfilled, deleted or rewritten by this read policy.

A bounded set of literal preference relations handles affirmative/negative forms of like, love, enjoy and prefer, plus the listed Arabic love/like forms. For the same category, subject, relation and object, the newest supported observation is selected; unrelated objects and people remain distinct. Conflicting statements from the same observation are omitted rather than ordered using arbitrary model output. This is a literal correction policy, not a claim to resolve free-form semantic paraphrases, pronoun identity, compound preferences or general schedule replacement. The existing full-statement validator deliberately retains qualifications instead of dropping them to force a match.

Deleting a recognized current preference also prevents an older opposite-polarity record from reappearing in prompt context. Internal retraction metadata remains hidden from ordinary memory queries; lookup failure omits learned context and logs a sanitized category. This extends read behavior without another schema or index migration. Viewing/deleting facts remains account-scoped and available after AI-memory opt-out.

Validation: 853 unit/HTTP checks and 44 maintained PostgreSQL integration checks pass. The database tests reproduce contradictory context on the deployed baseline, then verify request ordering, stale same-key rejection, reassertion of an existing row, English/Arabic corrections, deletion without resurrection and legacy owner management. The database is disposable and provider I/O is synthetic. There are no new Ruff findings relative to current main, and real runtime imports pass.

The extraction request contract and 48-case corpus match the recorded Qwen evaluation. Replaying all recorded validated outputs against the updated validator/read policy preserves them without inference. The original score remains 46/48, with two omitted supported facts; replay is not a new live quality or latency result. No additional paid model calls or production household mutations were used for this follow-up.

Backend correctness does not establish complete native memory management: the iOS app currently has no learned-fact list/deletion controls despite existing backend endpoints. Native access, authenticated device acceptance, unrestricted natural-language correction/forget commands and the broader retrieval/model migration remain separate work. Rollback is a reviewed source revert through normal CI/CD; existing stored facts and retraction markers remain intact.

# Current Zia priorities

Zia's near-term focus is a useful family meal workflow: generate a feasible plan, save it, shop from the same recipes and quantities, and maintain understandable pantry state. Household context, allergies, servings and provenance must remain visible in that flow.

The public backend reflects a free application with purchases disabled. Historical monetization roadmaps are not current implementation requirements. Store release state is independent of repository merges; a successful backend deployment does not distribute the new iOS or Android code.

Both native clients now provide Today, Week, Shop and Household. Saved plans can be assigned to dates, revised one dinner at a time, moved, restored and repeated into a new period. Existing shopping trips retain their original revision and checks. Task-specific household review precedes meals or routines, and uncertain saves retain an operation identity for retry. Quantities remain numeric or explicitly unknown; unknown quantities do not create pantry stock.

Verification includes shared producer/consumer contracts, local PostgreSQL transaction and concurrency checks, native builds, and controlled native journeys with synthetic accounts and recipes. These checks establish behavior within those boundaries. They do not establish real sign-in reliability, recipe quality, production integration, accessibility across all devices, or household usefulness. Before release, run CI on the integrated change, test real authentication with consent, and observe households finding dinner, changing one meal and completing a shopping trip after an edit or recoverable failure.

Dinner reminders are separate from an account's daily dinner prompt. Native assigned-date reminders are an explicit device opt-in, use household time zones and reject stale account or plan data. Android alarms are inexact and may arrive later. Android's registered dinner widget reads dated cached meals; its screen refresh is managed by the OS. The iOS project has no active widget extension target, so iOS widget availability is not established. Backend APNs and FCM transports are unconfigured and report failure; previewing a schedule or dry run is not a delivered notification.

Recipe/source quality, measured model quality and latency, orchestration context, and evaluation scheduling remain follow-up areas. Existing project-authored cooking methods have not been kitchen-tested. Do not interpret structural contract checks as proof of meal quality or safety. Paid model evaluations and production data work require explicit scope.

Recipe references and original ingredient measurements survive the saved-plan flow. Source, license, timing and kitchen-review metadata are not yet preserved as a complete recipe contract. Recipe screens disclose unavailable source/review information; this is a verification limit, not evidence of a reviewed catalog. Improve source transparency and observe feasible meals before expanding models or assistant categories.

Outcome definitions should distinguish acknowledged first saves, saved-plan-to-shopping completion, next-week use and successful individual edits, deduplicated by household, artifact and trip where possible. Android analytics capture remains stubbed, so no live funnel or retention baseline is established. Synthetic task success is not retention or satisfaction. Push previews and unconfigured transports must not count as successful sends.

Store decisions remain separate: verify current App Store Connect state, choose a fresh release version/build, resolve subscription metadata before enabling purchases, and review unsupported allergy-safety claims and support/privacy links. Publishing builds, changing store metadata and contacting research participants require their own authorized scope.

Historical planning and prompts remain in the archived business repository. Maintain current decisions here rather than copying the historical task-by-task prompt archive into the active source tree.

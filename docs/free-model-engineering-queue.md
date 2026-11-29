# Engineering queue (review-only pilot)

The existing free-model gateway remains available to analyst workflows. This separate opt-in queue is for public, explicitly reviewed repository source, not private records, customer documents, secrets or restricted source.

- A committed manifest pins a 40-character baseline SHA, up to eight distinct tasks, each with a goal, source paths and non-overlapping proposed file ownership. Inputs are read from Git blobs at the pinned commit, never from a dirty working tree. The workflow verifies the baseline is an ancestor of checked-out main.
- Two workers maximum, up to 12,000 source bytes per task, 16,000 prompt bytes, and 4,096 requested output tokens per task. Oversized context is deferred rather than silently truncated.
- Explicit hosted authorization is required for every manual dispatch. Each assignment may declare a reviewed model family (DeepSeek by default, Qwen, Mistral, OpenAI, Google, Meta, Moonshot, Z.ai or NVIDIA) and optionally an exact :free model ID within that family. Only a currently discovered zero-advertised-price text model in the declared family is eligible. An unavailable exact model is not substituted. Free-tier availability is not a capability benchmark; Codex retains final engineering. No generic router, Cloudflare, paid provider, local download or automatic fallback in this engineering mode. OpenRouter account spending controls and the included Actions-minute budget still need independent confirmation before dispatch.
- Output is untrusted JSON proposing complete file replacements or new files within declared ownership. Proposals are never applied or executed by the queue. No credentials are included in receipts. Codex independently inspects code, executes actual tests, integrates changes, and owns final release.
- A proposal-ready result means the JSON passed structural checks, not that the implementation is correct. Unavailable routes, invalid output and incomplete context are deferred or needs-context. A successful run is not production acceptance.
- Source allowlists are not a secret scanner. A reviewer must verify all selected source and prompt contents are public and non-sensitive before enabling hosted dispatch.
- The starter manifest contains two narrow test-authoring assignments, not the full DS-005 recovery program.

After review and merge, open Actions > Eastern Axis engineering queue > Run workflow on main. Supply governance/eastern-axis/engineering-queue/starter.json and enable hosted only after reviewing source, confirming a free-only OpenRouter account and available runner capacity. An existing OPENROUTER_API_KEY Actions secret is necessary for hosted execution. Missing credentials or models result in deferred tasks; do not create paid accounts.

Download the engineering-handoff artifact, then give it to Codex for final engineering. Each receipt includes the task ID, exact baseline, source SHA-256 values, prompt hash, actual returned model when available, usage when reported, proposed file contents, and limitations. No model output is considered executed test evidence.

The initial pilot does not automate Codex invocation, enforce a cross-run quota ledger, verify provider billing or integrate progress with the Development Control Center. Those are subsequent independently reviewed increments.

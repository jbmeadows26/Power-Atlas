# Free Model Gateway — independent fact-check workspace

Initial browser-based candidate, under site/fact-check/. No additional database, service account, or hosting subscription. Does not change existing intelligence or engineering automation. Link it from the existing platform only after Codex review and live browser verification.

## Workflow
1. Enter a question and select Ask models to obtain an initial response (up to four models).
2. Select Fact check, choose two to four free models, choose a comparison model from those selected, and supply concise evidence search terms. Confirm non-sensitive hosted processing and free-only account status.
3. Search submits the exact same user prompt separately to each selected model. Each initial call contains no other model output or prior answer; two concurrent requests maximum. No substitution or automatic retry. The independent evidence query retrieves up to four dated English Wikipedia introductory excerpts.
4. After independent calls complete, the chosen comparison model receives the usable answers, prior response if applicable, and retrieved excerpts, separately from the blind round.
5. Show all model answers (including failures and truncated outputs), model identities, provider generation IDs, usage if returned, source citations if returned, retrieved evidence excerpts and revision references, provisional claim assessments, raw review output and limitations. Export the complete current report as JSON. No secrets included in export. No unsupported accuracy percentages.

## Evidence integrity
Model agreement is not proof. A provisional supported, contradicted or mixed assessment requires a verbatim quote found in a retrieved excerpt. Matching a quote only establishes its presence, not entailment, factual correctness, source authority, completeness, or genuine model agreement. No source evidence means unverified. A source's revision timestamp is not its underlying observation date. The current evidence connector is intentionally limited to Wikipedia; add authoritative general search and primary-source retrieval before claiming comprehensive fact-checking.

## Cost/privacy
Uses a user's own session OpenRouter API key typed into the workspace, cleared after each request batch; never stored in browser storage, source, logs, GitHub artifacts or export. Explicit consent required for third-party processing. Do not enter private prompts or secrets. OpenRouter and model providers may retain submitted data according to their policies. Only explicitly listed :free text models with advertised zero prices are allowed, refreshed before each dispatch, with max_price constraints and no fallback to alternative models. Account free-only status must be independently confirmed by the user. Unknown cost is not measured zero. Free routes can be unavailable, rate-limited or changed. No public shared API key or secret administration is required. Browser CORS, real free-model access, provider response identity format, pricing contract and live evidence retrieval require production verification.

## Verification
Run node --test tests/fact-check.test.mjs. Tests use controlled mock responses solely for contract testing; no simulated answers are shown to users. Validate desktop/mobile flows, actual hosted calls with authorized user credentials, full export, provider failure, no leakage, and cross-origin API compatibility before deployment. No acceptance or production promotion from this candidate alone.

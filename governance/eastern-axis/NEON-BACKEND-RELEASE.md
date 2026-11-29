# Eastern Axis Neon backend release

The public API is the Neon Function `eapublicapi` in project
`long-moon-55587048`, branch `br-icy-recipe-bbq0sogp`. GitHub Pages does not
deploy this runtime. The repository previously produced a bundle for a manual
connected deployment; it did not retain a reusable authenticated release
workflow.

## Release contract

`.github/workflows/eastern-axis-neon-backend-release.yml` is manual-only. Its
default `package` mode has no cloud credentials and cannot deploy. `inspect`
and `deploy` use the `neon-production` GitHub environment and its
`NEON_API_KEY` secret. The environment should require an authorized reviewer.
Use a **project-scoped organization API key** for project
`long-moon-55587048`, not a personal or organization-wide key. Neon documents
that project-scoped keys have Editor access only to the selected project and
cannot delete the project or manage access. The workflow further limits its
calls to reading that project/function and creating one function deployment.
The key does not belong in repository variables, artifacts, logs, or chat.
See <https://neon.com/docs/manage/api-keys>.

A deploy must name a full commit already contained in `origin/main` and the
currently active Neon deployment ID. The latter is a compare-and-swap guard:
if another release changed the function after inspection, deployment stops.
The workflow then:

1. installs dependencies from the committed lockfiles;
2. compiles `server/neon-function.ts` with the exact source SHA embedded;
3. records the uncompressed bundle SHA-256 and byte length;
4. verifies authenticated project identity and transfer headroom;
5. records the existing active deployment without environment values;
6. deploys the prebuilt bundle with the pinned Neon CLI;
7. checks the provider deployment status and public runtime source identity;
8. runs the complete endpoint, CORS, negative-security, provenance and
   completeness audit;
9. records the before/after project transfer counters as a project-wide
   observation, not per-query attribution.

The deployment receipt, release manifest, sanitized quota measurements and API
audit are retained as Actions artifacts. A completed provider deployment is not
by itself production acceptance; Pages release and browser gates remain
separate.

## Rollback

Rollback is a new deployment of a previously approved main commit, not a force
push or database restoration. Dispatch the workflow with that commit as
`source_sha` and the presently active deployment ID as
`expected_active_deployment_id`. The same build, quota, runtime-identity and API
gates apply. Neon retains the prior active deployment if a new deployment fails
to build. If a completed deployment fails the API audit, preserve its failed
receipt and run the guarded rollback; do not hide the unsuccessful release.

The migration-era deployment-3 bundle is preserved in Git history at commit
`c2f3a46b272378a22aa108e7f42028219878fa0f`. Its staged ZIP SHA-256 is
`329d5805fffa1e8341863207959c9b81dacd9c70aa44d3884ecfcf463611ce72` and
its `index.mjs` SHA-256 is
`995161a21fe8c6ee3245c4a3639a988dca817626917ad2862ee617ceb8147cdd`.
That historical bundle predates runtime identity and is emergency evidence,
not a normal forward release target.

## Acceptance boundary

Do not deploy while quota capacity is unavailable, while the expected project
or active deployment cannot be established, or from a commit outside main.
After backend recovery, the existing fully gated Pages workflow must still pass
and `pages_release_identity.py verify` must establish static asset identity.
Only then may current-release acceptance evidence be reassessed.

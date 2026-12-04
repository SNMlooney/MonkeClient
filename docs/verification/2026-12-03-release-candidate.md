# Desktop candidate and chat fixes — December 3, 2026

The user's recipient uses Windows; the maintainer uses Linux. Native Windows x64, Linux x64, Intel Mac and Apple Silicon Mac artifact builds are prepared in `.github/workflows/desktop-candidates.yml`. This is a manual artifact workflow with read-only repository permissions, not a public publisher. Windows/Mac jobs have not run from this restricted environment. The GitHub plugin was offered but no connection has been confirmed; direct GitHub CLI access failed at DNS resolution, which does not establish whether its saved credentials are valid.

## Implemented

- A Polyfrost username-directory miss falls back to the existing official Minecraft Java profile resolver, then submits the normal UUID-based service friend request. Unknown Minecraft names, lookup failures and service-side rejection of known Minecraft profiles have separate messages. Inputs explicitly ask for a current Java profile name. Self-adds and overlapping submissions are rejected, and stale results after an account switch are discarded.
- Successful friend-request responses can contain a JSON request, JSON null or an empty body. Invalid nonempty replies still fail without echoing response contents.
- The social worker stays idle without requests while consent/social access is off, resumes on explicit valid consent, and retains reconnect/backoff behavior. Acceptance clears the process's previously declined flag; zero document versions are rejected. No acceptance, account/family restriction bypass or server-side registration is automated.
- Failed message delivery surfaces a visible service error and retains the existing retry state/idempotency key. Original community messages and the third-party Polyfrost attribution are preserved. No actual friend request or message was sent as a test.
- Added portable archive generation and verification. Each package includes native executable/app bundle, GPL credits, setup instructions, build/source hashes and exact corresponding project source. Source locations are allowlisted; copied credential/runtime files and symlinks are refused. The verifier reads archives without extracting or running their contents.

## Completed checks

- Targeted Rust library suite: **492 passed** — 416 launcher/UI, 33 common and 43 Polyfrost service tests. The four existing WebSocket tests were explicitly filtered because local sockets are denied here. Added regressions cover directory fallback, avoiding unnecessary lookups, preserving consent/network errors, Java-name validation, empty/null/invalid service responses and idle-worker consent resume/shutdown.
- Workspace Clippy with all targets passed, with inherited warnings. Formatting and whitespace checks passed. Dependencies and Cargo.lock were not changed.
- Six packaging tests passed: excluding outside runtime data, refusing in-tree credentials, refusing external symlinks, detecting archive corruption, rejecting secret .env files and rejecting mislabeled native executables.
- Workflow YAML parsed with four native target rows and manual/artifact-only permissions. Native workflow execution remains unverified.
- A source archive was generated and its checksum, path safety and required build/license files verified.
- Updated debug executable compiled successfully in 3m18s. Optimized Linux compilation is tracked separately below.

The earlier full workspace run's 41 network/socket failures are recorded in the previous dated report; they were not rerun and relabeled as successes. Live third-party API availability, successful two-account friend acceptance/message delivery, Minecraft API eligibility, entitlement/refresh/gameplay and native Windows/Mac startup still require real validation. A test archive is not a claim that every inherited feature or platform is verified.

See [desktop release steps](../DESKTOP_RELEASE.md) for build/download instructions and the two-computer verification sequence. Raw logs are under `target/verification/release-candidate/`.

## Installed test copy

The updated debug launcher was installed successfully with its KDE menu entry/icon refreshed. The installed executable's ELF build ID matches the new build. Existing development-profile account and instance data was not copied, exported or migrated. The owner was asked to reopen the app and try the previously failing Java username; live results remain pending.

## Optimized Linux build

The optimized Linux x86_64 executable compiled successfully with the workspace's release profile in 15m17s. This is a genuine ELF build, not a Windows executable or Mac app. The portable package generator includes this executable and matching source; final archive/hash verification logs are retained under `target/verification/release-candidate/`. Windows/Mac binaries remain pending native CI and are not claimed to exist.

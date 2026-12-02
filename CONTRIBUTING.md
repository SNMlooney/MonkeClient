# Contributing to MonkeClient

MonkeClient is an independently maintained GPL-3.0-only fork of Polyfrost OneLauncher / OneClient. Preserve LICENSE, ATTRIBUTION.md, source notices and dependency licensing. Contributions remain under GPL-3.0-only.

Read README.md, docs/UPSTREAM_AUDIT.md and DEVELOPMENT_PLAN.md first. This is a native Rust/Freya workspace; reuse the working core, instance, authentication, Java and provider implementations. Do not rewrite them solely to change branding. Internal crate names remain `oneclient_*`.

Use Rust >=1.97. Follow docs/BUILDING.md and run `./scripts/check.sh` before submitting changes. Add regression tests for behavior changes and record actual verification results. Use disposable XDG directories for runtime tests. Never test deletion or migration against a personal Minecraft installation.

Keep pull requests focused and explain the problem, final behavior, checks and remaining limits. Preserve accessible keyboard navigation, visible focus and honest error states. Do not introduce fake activity, synthetic performance gains, token logging, cracked authentication, ownership bypasses, TLS workarounds or automatic diagnostic uploads. Do not install or redistribute mods without checking compatibility and permissions.

No public alpha should claim tested Microsoft login until independent application registration and end-to-end ownership/refresh tests are complete. Publishing, upstream services, signing and telemetry all need their own authorization; existing upstream integrations do not confer that authorization.

Report security problems privately as described in SECURITY.md. No repository push or release publication is part of local development scripts.

# Independent service configuration

## Microsoft authentication configuration and release blocker

The upstream Microsoft client ID is not shipped in MonkeClient. The code preserves browser PKCE, CSRF checking, loopback callback, device authorization, token refresh, Xbox/XSTS, Minecraft ownership/entitlements and profile checks. The owner supplied public client ID `a79857d1-874e-4788-990a-c5c484f896b0`, now set as an overridable default in `.cargo/config.toml`. This enables sign-in controls when rebuilding, but registration ownership, redirect configuration, Minecraft API approval and live authentication have not been verified. Override the public application ID through `MONKECLIENT_MICROSOFT_CLIENT_ID` when compiling. This is a public ID, not a secret; a desktop launcher must never ship an application secret.

Registration, redirect/device-flow configuration, Minecraft API eligibility and terms must be independently reviewed with the service owners. No conclusion that upstream registration is legally transferable has been made. Real sign-in, ownership rejection, expiration/refresh, cancellation and launch tests remain required. No tokens, passwords or private account files should be supplied to a coding agent or committed. No cracked-account support was added.

### Current sign-in behavior

MonkeClient opens Microsoft's device verification page automatically when a device code is available. Enter the code shown in the launcher; the **Open in browser** button reopens the same page. This uses Microsoft's supported device authorization flow without a loopback redirect. The owner reported successful manual device sign-in on December 3, 2026, while the previous automatic browser flow showed an `invalid_request` / unregistered `redirect_uri` error. This is user-reported sign-in evidence, not an independently verified Minecraft launch.

If device authorization is unavailable or takes longer than eight seconds, the launcher offers browser PKCE sign-in. That fallback still requires a matching registered loopback redirect. A failed device-code request no longer prevents browser sign-in from starting. Registration rejection errors retain known OAuth codes and show setup guidance without displaying provider descriptions or tokens. Failed sign-in dialogs can be closed and retried.

### Owner setup steps

1. In the [Microsoft Entra admin center](https://entra.microsoft.com/), use **App registrations → New registration**, name the application MonkeClient and select an audience that includes personal Microsoft accounts. Follow [Microsoft's registration guide](https://learn.microsoft.com/en-us/graph/auth-register-app-v2).
2. Configure **Mobile and desktop applications** and **Allow public client flows** for device authorization, following [Microsoft's desktop application guidance](https://learn.microsoft.com/en-us/entra/identity-platform/scenario-desktop-app-registration). Copy the public **Application (client) ID**; no client secret is required or accepted by this launcher.
3. The existing browser flow binds a random local port on `127.0.0.1` and uses `http://127.0.0.1:<port>` as its callback. Its registration must be validated against [Microsoft's loopback redirect restrictions](https://learn.microsoft.com/en-us/entra/identity-platform/reply-url). Do not substitute an arbitrary web callback or disable PKCE/state checks. Device authorization does not require a redirect URI.
4. Minecraft API access is a separate approval/eligibility gate. The historically documented review address is [aka.ms/mce-reviewappid](https://aka.ms/mce-reviewappid). Its availability and current approval requirements could not be confirmed during this session; if unavailable, ask Minecraft developer support for the current process. Creating an Entra application alone is not proof of Minecraft access.
5. After authorized configuration, rebuild locally:

   ```sh
   MONKECLIENT_MICROSOFT_CLIENT_ID='YOUR-PUBLIC-APPLICATION-ID' cargo run --locked -p oneclient_app
   ```

The ID is read at compile time. Setting it after building an archive does not enable that binary. A configured build still needs real browser/device sign-in, ownership, refresh, cancellation and launch testing before distribution. Neither a Minecraft username/password nor another launcher's client ID replaces independent registration.

## Providers and retained services

- Modrinth: existing legitimate API/CDN integration retained; compatibility/dependency filtering remains upstream code.
- CurseForge: inherited embedded key removed. Supply an authorized key through Settings → APIs. Public downloads must still honor provider restrictions. No bypass or scraping is implemented.
- Polyfrost metadata and bundles: original protocol URLs retained for compatibility; they have not been redirected to invented fork services. Metadata can be overridden in Settings → APIs. Bundle support and availability depend on upstream service responses.
- Polyfrost Plus/chat/social/wardrobe/cloud integrations: inherited optional implementations, not independent MonkeClient services. At the owner's request, chat remains available as **Polyfrost community**, with a persistent third-party service notice in the chat panel and an explicit navigation tooltip. Original messages are not rewritten; Polyfrost community/support messages refer to the upstream OneClient service. MonkeClient is independently maintained by WOWStudio. Their terms and branding must remain clear. Public alpha distribution needs a decision on disabling or independently supporting each integration. Upstream legal documents apply to those services, not a fabricated MonkeClient legal policy.
- Translation distribution: upstream optional language downloads remain; new pages currently use English. Local translation keys are retained for compatibility. Remote translations can retain upstream product wording.
- Crash reporting: default off; `MONKECLIENT_SENTRY_DSN` has no fallback. An explicit destination plus user opt-in is required. Reports still require a payload-redaction audit before production enablement.
- Discord rich presence: default off and inert unless an independent `MONKECLIENT_DISCORD_CLIENT_ID` is compiled in. Retained asset names/links need independent service configuration before enabling.
- Application updater: Windows release builds check the owner-controlled `SNMlooney/MonkeClient` GitHub update channel and require the fork’s embedded public-key signature before running an NSIS installer. New Windows settings enable automatic installation; saved preferences remain respected. Linux/Mac have no automatic update endpoint. A missing/offline channel leaves the current app usable. Publication and a real Windows update still require successful native CI and runtime verification. See [desktop releases](DESKTOP_RELEASE.md).

Diagnostics redact account/token-bearing Debug representations. Account credentials and settings are private atomic JSON, not encrypted OS-keyring storage. User-local filesystem access remains sensitive. Logs, custom endpoints, JVM arguments and imported mod output require review before sharing; never automatically upload them.

## Future secure releases

The owner has requested public GitHub releases and automatic Windows updates; the repository, embedded public key, signing helper and native publication workflow are now prepared. Keep the private signing key outside the source tree and protect the GitHub release secret. Build each target in CI from reviewed, pinned source and dependencies. Run tests, archive traversal checks, platform launch tests and ownership verification. Sign update metadata and packages with separate protected release credentials; verify integrity before install. Provide matching GPL source and notices. Verify a real signed channel and a Windows version increase before claiming the update flow is tested. A versioned SHA256 sidecar alone is not an authenticated update protocol.

## Friend lookup and session recovery follow-up

Friend lookup now uses the existing official Minecraft Java resolver when Polyfrost's directory has no matching player, then sends the normal UUID-based service request. A service-side registration/eligibility refusal remains an error; the launcher does not claim to enroll that player or bypass service restrictions. A known Minecraft profile rejected by the community service gets a separate explanation from an unknown Java name. Both testers should sign in to Polyfrost community before verifying friend requests and chat.

The connection worker now remains idle while declined/disabled and resumes when the user explicitly accepts valid third-party document versions. Accepting clears the process's previous declined state; declining continues to block service traffic. No consent is accepted automatically. See [desktop release testing](DESKTOP_RELEASE.md).

# Desktop test packages

MonkeClient's current delivery target is a private test candidate for Windows, Linux and macOS. It is not a verified stable release. Each binary package includes its exact corresponding project source, GPL license/credits, a build manifest and SHA256 checksums. Accounts, worlds, launcher settings and private tool directories are excluded.

## Native builds on GitHub

Push the prepared `monkeclient/game-branding-installer` branch from GitHub Desktop to the owner-controlled `SNMlooney/MonkeClient` repository. That branch push starts **Build desktop test packages** automatically. The workflow also supports **Run workflow** after it is registered on the default branch. It has read-only repository permissions and uploads downloadable artifacts. It does not create a public release, publish a tag or enable automatic application updates.

The native matrix produces:

| Artifact | Computer | Contents |
| --- | --- | --- |
| `MonkeClient-windows-x86_64` | Windows x64 | ZIP with `MonkeClient.exe`, plus an NSIS `-setup.exe` installer, documents and source |
| `MonkeClient-linux-x86_64` | Linux x64 | tar.gz with `MonkeClient`, documents and source |
| `MonkeClient-macos-x86_64` | Intel Mac | ZIP containing `MonkeClient.app`, documents and source |
| `MonkeClient-macos-aarch64` | Apple Silicon Mac | ZIP containing `MonkeClient.app`, documents and source |

The workflow uses native GitHub runners, optimized ThinLTO builds, a static Microsoft CRT target setting for Windows, and local ad-hoc signing/verification for Mac app bundles. Mac packages do not have a Developer ID signature or notarization. The Linux runner is Ubuntu 24.04; a package made locally on CachyOS can require newer system libraries. The Windows setup executable installs for the current user, creates shortcuts and an uninstaller, and registers `monkeclient:` links. Its uninstaller deletes only shipped files and keeps game/account data. Windows installer compilation must pass on its native job. Linux/Mac outputs are portable test archives, not universal Linux AppImages or notarized Mac installers.

References for the native runner labels and artifact workflow: [GitHub-hosted runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners), [artifact upload](https://github.com/actions/upload-artifact).

A Linux-only Rust toolchain cannot establish that a Windows or Mac build succeeds. Those artifact rows become available only after their actual native jobs pass. A workflow file in the local workspace is not a completed remote build.

## Local package commands

On the matching native computer, build the launcher, then package the actual executable:

```sh
cargo build --locked --release -p oneclient_app

# Linux example; the script verifies the executable's actual OS/architecture.
python3 scripts/package-desktop.py \
  --binary target/release/oneclient_app \
  --platform linux --arch x86_64 \
  --output target/desktop-candidates

python3 scripts/verify-desktop-package.py target/desktop-candidates
python3 scripts/test-desktop-packaging.py
```

For a target-specific Cargo build, use the corresponding `target/<triple>/release/` executable. Windows uses `.exe`; Mac packaging needs the native `codesign` tool. Python 3.11 or later is required. `--profile debug` explicitly labels a debug package and retains its development data identity. A source-only archive can be generated with `--source-only`.

The packager allowlists source locations, refuses symlinks and credential/runtime filenames, and bundles source into each binary archive. The verifier reads archives without extracting or executing them, checks hashes and native architecture, and inspects the bundled source. SHA256 is corruption detection, not publisher authentication.

## Friend lookup and chat changes

A missing result in Polyfrost's directory now falls back to the launcher's existing official Minecraft Java profile resolver. A real Minecraft UUID can then be submitted through the normal Polyfrost friend-request API. This does not add an account to Polyfrost's service or bypass its eligibility, account restrictions, authentication or terms. If the service still rejects a known Minecraft profile, the launcher explains that the friend should sign in to Polyfrost community first. Use the current Java profile name, not an Xbox gamertag or email.

Friend requests accept successful empty/null server replies as well as returned request objects. Network/authentication errors are not described as missing players. Adding yourself is rejected, overlapping submissions are held while a request is pending, and a request's result is discarded if the signed-in account changed. Message-delivery failures now show a visible error as well as the retry state.

The social connection worker waits without making requests while consent/social access is off and can resume after explicit acceptance. Accepting valid third-party document versions clears the process's declined state. Declining continues to block the service. Original Polyfrost messages and the third-party community attribution are preserved.

## Test on two actual computers before sharing more widely

1. Extract the correct OS package and sign in with a legitimately owned Minecraft Java account on each computer. Confirm each launcher shows the intended account and real instances can install/launch.
2. Explicitly accept Polyfrost's optional documents if using community features. Both people sign in to that community with their own profiles.
3. Add the other player's current Java profile name, accept the request on the other computer, and confirm both friend lists update.
4. Open a direct message. The two testers each send a short message themselves and confirm delivery in both directions. Reopen the launcher and confirm the real conversation reloads.
5. Check decline/accept reconnection, an unknown name, a temporary network failure and message retry. Account/family restrictions must remain enforced by Microsoft/Xbox and Polyfrost.
6. Install and launch one Minecraft instance; close the game normally and verify the process exits and playtime updates. Verify on the actual Windows, Linux and Mac versions you intend to support.

Passing local/unit/package checks does not substitute for these live steps. Do not advertise all platforms, live chat or gameplay as verified until the respective native jobs and real flows succeed.

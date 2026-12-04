# Desktop release and Windows updater preparation

Version: `0.2.0-alpha`. This report records local verification, not a completed native release.

Implemented a four-platform native artifact workflow, Linux AppImage dependency bundling, complete-release publication, and an independent signed Windows update channel. Release publication is tag-driven and waits for every native job. Corresponding project source, notices and SHA256 sidecars accompany the downloads. Windows updates use the existing cargo-packager updater, a pinned fork public key and Minisign-compatible prehashed Ed25519 signatures produced with OpenSSL. The private key is outside the checkout with mode 0600 and has not been committed or uploaded from this environment.

Local checks passed:

- Three launcher updater tests, including actual signing-helper interoperability with minisign-verify, valid payload verification, altered payload/comment rejection, wrong-key rejection, and independent channel configuration.
- One settings defaults/privacy test, including preservation of an explicit update opt-out.
- Six release publication tests: complete asset upload before channel advancement; missing Mac artifact, corrupt checksum, wrong secret and wrong owner/tag rejection; no channel advancement after failed upload. GitHub calls are mocked; these tests do not publish remotely.
- Six desktop packaging/privacy tests; standalone source archive creation and verifier.
- Formatting, Python compilation, shell syntax, four-platform workflow YAML structure, and whitespace checks.
- Linux runtime-loaded windowing library discovery on the local host.

The shell cannot resolve `github.com`/`api.github.com` in this environment. Consequently no native workflow run, public release upload, GitHub signing-secret setup or generated Windows/Mac/AppImage binary was confirmed here. The Linux AppImage helper's tool download and real bundling/extraction remain CI checks. NSIS compilation, installation, passive upgrade, custom paths, launcher restart and real version-to-version updating remain Windows runtime checks. The GitHub CLI's authentication status is inconclusive while DNS is unavailable.

The owner can run `bash ~/MonkeClient/scripts/publish-windows-release.sh` from their normal terminal after this commit. The script checks the key, configures the GitHub signing secret without printing it, pushes the prepared branch and matching version tag, and starts the native release workflow. Successful builds publish a GitHub prerelease with Windows setup/ZIP, Linux AppImage/tar.gz, both Mac app ZIPs and exact corresponding project source. It does not claim that live login, social messaging or gameplay has been verified on those native computers. Earlier builds without the new update endpoint need the new installer installed manually once.

# Performance-mod investigation

Reviewed public, author-maintained Modrinth project metadata on **2026-12-02**. This is a candidate inventory, not an installation manifest or a benchmark. No mod JARs were bundled, downloaded into a game instance, or installed by this development session.

Project-level `loaders` and `game_versions` describe the union of published releases. **Their Cartesian product is not a compatibility guarantee.** The exact instance game version, loader, selected release, dependencies and conflicts must be checked together before offering installation. The filtered per-version records were not successfully retrieved through the research browser, so no exact new installation recommendation has been enabled.

| Candidate | Relevant purpose | Evidence and implementation gate |
|---|---|---|
| Sodium | Client rendering optimization | Metadata lists Fabric, NeoForge and Quilt across releases. Its current reported license is `LicenseRef-Polyform-Shield-1.0.0`; do not assume unrestricted redistribution. Use an exact compatible provider release only after license review. [Author project metadata](https://api.modrinth.com/v2/project/sodium). |
| Lithium | Game-logic optimization on client/server | Metadata lists Fabric, NeoForge and Quilt across releases and LGPL-3.0-only. Treat client and server installation independently and retain the selected release's compatibility checks. [Author project metadata](https://api.modrinth.com/v2/project/lithium). |
| FerriteCore | Memory-use optimization | Metadata includes Fabric, Forge, NeoForge and Quilt across releases and reports MIT. It does not justify lowering heap for every modpack without testing. [Author project metadata](https://api.modrinth.com/v2/project/ferrite-core). |
| ImmediatelyFast | Client immediate-mode rendering | Author page lists Fabric, Forge, NeoForge and Quilt and LGPL-3.0-or-later; it also documents compatibility exceptions. Select a matching release rather than installing by project title. [Author project page](https://modrinth.com/mod/immediatelyfast). |
| Entity Culling | Skip rendering hidden entities/block entities | Metadata includes several loaders, including historical Babric releases. Current custom protective licensing and author redistribution restrictions require review; no local JAR redistribution is planned. [Author project metadata](https://api.modrinth.com/v2/project/entityculling). |
| ModernFix | Launch, memory and bug-fix patches | Author description covers several optimization areas and links its own patch documentation. Verify exact loader/version and patch interactions for the selected modpack; do not equate all patches with FPS improvements. [Author project metadata](https://api.modrinth.com/v2/project/modernfix). |
| Iris | Client shader-pack loading | Metadata lists Fabric, NeoForge and Quilt across releases and LGPL-3.0-only. Shader support is a visual-quality option, not a guaranteed performance improvement. Resolve required dependencies from the selected release. [Author project metadata](https://api.modrinth.com/v2/project/iris). |

The license identifiers above are provider metadata observations, not a legal conclusion that every release can be redistributed in a launcher. Review the actual selected release's source/license and distribution terms. The launcher remains GPL-3.0-only and adds none of these projects as a code or binary dependency.

## Safe path to an optional recommendation feature

1. Read the selected instance's real version and loader using existing cluster metadata.
2. Query the existing Modrinth provider for versions matching both, then inspect dependencies and conflict declarations. Empty results mean unavailable for that instance; never substitute a nearby version silently.
3. Check already installed packages and the modpack's managed content. Present proposed additions/changes and use the current dependency/install workflow.
4. Download only through legitimate provider URLs and use the existing size/hash verification. Preserve project and license links.
5. Verify an owned disposable Minecraft instance actually starts with the combination. The user currently has no independent Microsoft registration configured, so this gameplay verification remains blocked.
6. Keep recommendations separate from measured results. No vendor benchmark, download count or percentage is a MonkeClient measurement.

The current Performance page therefore changes real memory/launcher settings and provides manual graphics guidance. The existing compatible-mod browser remains the path for user-directed browsing; no indiscriminate optimization-mod installer was added.

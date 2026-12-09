# Project Health Checklist

Use this as a menu, not a mandate. Skip items that don't apply to the stack. Add items you spot that aren't listed.

The goal of a health report is not to be exhaustive — it's to surface the **top handful of things the user should know** and the **highest-value next moves**. If a whole section turns up nothing interesting, say so in one line and move on.

## 1. Build & tests

Every stack has these in some form. Find them and run them.

- Does the project build? Capture the command and result.
- Are there tests? How many, when were they last passing, what's the coverage (if measurable)?
- Is there a CI config? What does it run? Is it passing?
- Are there flaky or skipped tests? (`@Ignore`, `it.skip`, `#[ignore]`, etc.)

**Mobile / multiplatform specifics:**
- Android: `./gradlew :app:assembleDebug` (or equivalent module), `./gradlew test`, `./gradlew lint`
- iOS: `xcodebuild -scheme <name> -destination 'generic/platform=iOS' build`
- KMP: verify common + each target compiles: `./gradlew :composeApp:allTests`, `:composeApp:compileKotlinIosSimulatorArm64`
- React Native / Flutter: `metro` / `flutter analyze` / `flutter test`

**Web / backend specifics:**
- `npm run build` / `pnpm build` / `yarn build`
- `npm test` / `pytest` / `go test ./...` / `cargo test`
- Typecheck: `tsc --noEmit`, `mypy`, `cargo check`

## 2. Dependencies

- Outdated packages. Tools: `npm outdated`, `./gradlew dependencyUpdates` (with Ben Manes plugin), `pip list --outdated`, `cargo outdated`, `go list -u -m all`.
- Known vulnerabilities. Tools: `npm audit`, `pip-audit`, `cargo audit`, GitHub Dependabot alerts if available.
- Unused dependencies. Tools: `depcheck` (JS), `knip` (JS/TS), manual grep for smaller projects.
- Duplicate / conflicting versions. (`npm ls <pkg>`, `./gradlew :module:dependencies`)
- Lockfile freshness. Is `package-lock.json` / `yarn.lock` / `Gemfile.lock` / `Cargo.lock` up to date with the manifest?
- License risk — any GPL/AGPL/SSPL creeping into a proprietary project?

## 3. Code quality

- Linter output. How many warnings? Are rules disabled globally?
- Formatter. Is one configured? Are files consistently formatted?
- Typechecker errors / `any` / `unknown` sprinkled around.
- `TODO` / `FIXME` / `XXX` / `HACK` counts. A few are fine; hundreds signal systemic debt.
- Dead code. Unused exports, unreferenced files, commented-out blocks.
- Cyclomatic hotspots. Long functions, deeply nested conditionals, megafiles (>500 LOC). Tools: `scc`, `tokei`, `radon`.
- Duplication. `jscpd`, SonarQube, or manual spot-check of copy-pasted blocks.

## 4. Structure & architecture

- Is there a clear module/layer boundary, or is everything in one folder?
- Circular dependencies between modules.
- Consistent naming conventions? (File casing, symbol casing per language norms.)
- Public API surface — is it intentional or accidental? Exports that should be internal?
- Config/secrets hygiene: any committed secrets, `.env` in repo, hardcoded URLs, dev creds in source?

## 5. Performance & resource shape

Only where relevant; don't speculate.

- Build time. Is it painful? Tools: Gradle build scans, `esbuild --analyze`, `cargo build --timings`.
- Bundle / artifact size. `webpack-bundle-analyzer`, APK size, binary size.
- Startup time (mobile, backend). Obvious hotspots.
- DB query patterns, N+1s, missing indexes (if you can see them without running the app).

## 6. Docs & DX

- `README`: exists, accurate, covers setup + run + test?
- `CLAUDE.md` / `AGENTS.md` / contributor docs present and current?
- Can a fresh dev (or Claude in a fresh session) get the project running from the README alone? What would break?
- API docs — generated? out of date?
- Architecture diagrams — present, current, or stale?

## 7. Repo hygiene

- Branches: how many, how stale? (`git branch -a --sort=committerdate`)
- Uncommitted changes, WIP commits, merge conflict markers left in files.
- Large binaries / generated files checked in that shouldn't be.
- `.gitignore` completeness.
- Commit message quality — consistent style? Signal of recent activity?
- Release process: tags, changelogs, versioning scheme.

## 8. Security

Light touch, not a full pentest:
- Secrets committed? (`git log -p -S 'API_KEY'` sanity check)
- Obvious injection-prone patterns (raw SQL concatenation, `eval`, `innerHTML`, shell=True with user input).
- Auth/authorization present where it should be on endpoints.
- Input validation at boundaries (API handlers, form posts).
- Outdated deps with known CVEs (see section 2).

## 9. Stack-specific extras

**KMP / Compose Multiplatform**
- iOS build status. KMP projects often ship with a broken or stale iOS target. Verify `iosApp` builds.
- `expect`/`actual` coverage — any `expect` without matching `actual` on a target?
- `composeResources/` localization gaps — same keys across every locale?
- Kotlin version alignment across `commonMain` and platform modules.

**Android**
- `targetSdk` vs latest (Google requires recent targetSdk for Play Store).
- Gradle + AGP + Kotlin version alignment.
- R8/ProGuard rules — correctly set up for release builds?

**iOS**
- Deployment target vs. Apple's current minimum.
- Swift version, SPM vs CocoaPods mix.

**Web (React/Vue/etc.)**
- Router + SSR/CSR story coherent?
- State management discipline (Redux/Zustand/Context overuse).

**Backend (Node/Python/Go/etc.)**
- Logging and observability present?
- Error handling uniform, or scattered `catch {}` swallowing?
- Graceful shutdown, timeouts on outbound calls.

## Output discipline

When you write the report:
- **Lead with the summary.** 2–3 sentences, a human-readable verdict.
- **Name top 3 suggested moves explicitly.** These become the starter roadmap items.
- **Cite evidence.** Don't say "build is slow" — say "`./gradlew assembleDebug` took 2m14s after `clean`."
- **Be honest about what you didn't check.** "Skipped iOS build — no Xcode available in this environment" is better than pretending.
- **Skip sections that have nothing interesting.** One line saying "no issues" is fine; a wall of empty subsections is worse than silence.

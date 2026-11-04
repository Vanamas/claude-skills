# Stack addendum: Kotlin Multiplatform

Read with your agent file; apply only the part for your role.

**bug-hunter**
- Sync/CRDT, when the codebase has sync: per-row stat counters added instead of `max()`-merged, timestamps captured at the wrong end of a sync window, deletes that do not survive a round-trip. A documented merge strategy is an invariant, not a bug.
- `commonMain` code that behaves differently per target: JVM-only APIs, `String.format`, platform-specific regex flags.

**convention-keeper**
- Strings through `stringResource(Res.string.xxx)`; where snackbar text gets resolved.
- Test libraries the project picked for `commonTest` (for example mokkery rather than MockK).

**architecture-reviewer**
- Source-set placement: `android.*` or `platform.UIKit.*` in `commonMain` (move it or shim it); `androidMain` code using only common APIs (could move up). Name the target source set and the dependencies that justify it.
- `expect`/`actual`: an `expect` missing an `actual` on a target, an `actual` exceeding its contract, or a pair where an injected interface would be cleaner.
- Boundary-violation severity: `high` when it breaks the multiplatform contract.
- Layout: `presentation/screen/<feature>/` plus `presentation/component|navigation|theme/`, `data/repository|source|remote/`, `domain/model|usecase|repository/`.

**compose-and-coverage**
- Test dirs: `src/commonTest/`, then `src/test/` and `src/androidTest/`. UI tests follow the project's `runComposeUiTest` pattern in `commonTest`.

**feature-ideator**
- Affordances present on one target and missing on another: iOS context menus, desktop hotkeys, web URL routing, Android share intents.
- With sync: can the user see status, resolve conflicts, trigger a sync, share?

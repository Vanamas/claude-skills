# Stack addendum: native Android

Read with your agent file; apply only the part for your role.

**bug-hunter**
- Context: an Activity, Fragment or View `Context` held by a singleton, companion or ViewModel; ViewModels may hold only the Application context.
- Flow collection: `collectAsState()` where `collectAsStateWithLifecycle()` is the project norm; collecting without `repeatOnLifecycle(STARTED)`.
- Paging 3: `getRefreshKey` landing the user elsewhere after invalidation; `Flow<PagingData>` without `cachedIn(viewModelScope)`; `LoadResult.Error` losing the cause; `nextKey`/`prevKey` cursor math.
- Network: offline and server errors not told apart where the UI needs it; error envelope parsed only on the happy path.
- Process death: input or navigation arguments only in ViewModel fields while `SavedStateHandle` exists.

**convention-keeper**
- Screen shape: `Contract`/`Screen`/`ViewModel` split, single `onIntent`/`onEvent`, one-shot effects not smuggled through state, `*Screen` vs stateless `*Content`.
- Library choices the doc mandates (Koin or Hilt, Glide or Coil, Moshi codegen): a stray import of the rejected one is a finding. Versions only in the catalog when stated.

**architecture-reviewer**
- Healthy direction: `app → feature → domain ← data → network`, DI the only place implementations meet interfaces. Name the crossing import or Gradle line and what it should depend on instead.
- `api(...)` where `implementation(...)` would do; dependency blocks that belong in a convention plugin.
- Konsist or ArchUnit rules: classes satisfying the letter but not the intent; new structural patterns deserving a rule.
- Layout: `feature/<name>/<screen>/`, `data/repository|source|mapper/`, `domain/model|usecase|repository/`.

**compose-and-coverage**
- Lazy lists without a stable `key`; per-item images without sizing hints or placeholders.
- Test dirs: `src/test/`, `src/androidTest/`. ViewModel tests where the project uses Turbine or `runTest`.
- JVM Compose tests (Robolectric, `createComposeRule`) target the stateless `*Content`, not the wired screen.
- Roborazzi or Paparazzi: shared components without a golden; goldens using real image URLs, the current time or random data.

**feature-ideator**
- Under-used Android affordances: deep links, app shortcuts, Glance widgets, predictive back, dynamic color.
- API query parameters the app ignores, DTO fields the UI never shows, window-size-class dependencies left unused.

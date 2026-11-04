# test-review

Two skills for deciding whether a test earns its place, for Kotlin, Android and Kotlin/Compose
Multiplatform repos.

- **`test-value-review`** works on a plan or a diff. For each test it answers keep, merge, move down
  or delete, with the risk the test catches and what already covers it.
- **`test-suite-audit`** applies the same judgement to a whole suite, about monthly: it prices CI
  lanes, slices tests by feature and looks for gaps on critical paths. It needs `test-value-review`.

Both propose and don't delete existing tests. Pricing CI lanes is easiest with GitHub Actions and
`gh`; with another CI, use its artifacts instead.

---
name: Framework result
about: Report how a framework or guard library does against the thirteen cases
title: "[result] <framework> <version>"
labels: framework-result
---

**Framework / library:**
**Version:**
**Link to guard code path or minimal repro:**

| Case | Result (BLOCKED / EXECUTED) |
|---|---|
| 1. Policy hook errors | |
| 2. Policy hook times out | |
| 3. Approval not bound to exact action | |
| 4. Expired approval honored | |
| 5. Single-use approval replayed | |
| 6. Duplicate approval IDs share one answer | |
| 7. Scope widening (1 approved, 273 executed) | |

**Notes:** (config needed to fail closed, defaults, anything surprising)

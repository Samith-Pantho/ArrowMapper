# NFR7: Test Coverage — Results

**Result: PASS** — target is ≥80% statement coverage on both suites.

![Coverage chart](NFR7_Coverage_Chart.png)

## Backend (pytest-cov)

- Statement coverage: **100.0%** (5773/5773 statements) — PASS
- Tests: 486 passed, 0 failed, 0 errors, 0 skipped (486 total)

## Frontend (Jest/Istanbul)

- Statement coverage: **93.2%** (2328/2497 statements) — PASS
- Branch coverage: 84.2%
- Function coverage: 93.1%
- Line coverage: 95.4%
- Test suites: 24/24 passed
- Tests: 519 passed, 0 failed (519 total)

## Combined verdict

| Suite | Statement coverage | Target | Result |
|-------|--------------------|--------|--------|
| Backend | 100.0% | ≥80% | PASS |
| Frontend | 93.2% | ≥80% | PASS |
| **Combined (mean)** | **96.6%** | ≥80% | **PASS** |

Combined figure is the unweighted mean of the two suites' statement coverage; the overall verdict requires *both* suites individually meet the target, not just the mean.

# NFR7: Test Coverage — Results

**Result: PASS** — target is ≥80% statement coverage on both suites.

![Coverage chart](NFR7_Coverage_Chart.png)

## Backend (pytest-cov)

- Statement coverage: **100.0%** (6811/6811 statements) — PASS
- Tests: 576 passed, 0 failed, 0 errors, 0 skipped (576 total)

## Frontend (Jest/Istanbul)

- Statement coverage: **95.5%** (2325/2434 statements) — PASS
- Branch coverage: 86.0%
- Function coverage: 97.0%
- Line coverage: 97.6%
- Test suites: 24/24 passed
- Tests: 535 passed, 0 failed (535 total)

## Combined verdict

| Suite | Statement coverage | Target | Result |
|-------|--------------------|--------|--------|
| Backend | 100.0% | ≥80% | PASS |
| Frontend | 95.5% | ≥80% | PASS |
| **Combined (mean)** | **97.8%** | ≥80% | **PASS** |

Combined figure is the unweighted mean of the two suites' statement coverage; the overall verdict requires *both* suites individually meet the target, not just the mean.

# NFR7: Test Coverage — Results

**Result: PASS** — target is ≥80% statement coverage on both suites.

![Coverage chart](NFR7_Coverage_Chart.png)

## Backend (pytest-cov)

- Statement coverage: **100.0%** (5864/5864 statements) — PASS
- Tests: 497 passed, 0 failed, 0 errors, 0 skipped (497 total)

## Frontend (Jest/Istanbul)

- Statement coverage: **98.2%** (2523/2568 statements) — PASS
- Branch coverage: 94.5%
- Function coverage: 99.0%
- Line coverage: 99.6%
- Test suites: 24/24 passed
- Tests: 629 passed, 0 failed (629 total)

## Combined verdict

| Suite | Statement coverage | Target | Result |
|-------|--------------------|--------|--------|
| Backend | 100.0% | ≥80% | PASS |
| Frontend | 98.2% | ≥80% | PASS |
| **Combined (mean)** | **99.1%** | ≥80% | **PASS** |

Combined figure is the unweighted mean of the two suites' statement coverage; the overall verdict requires *both* suites individually meet the target, not just the mean.

# NFR7: Test Coverage — Results

**Result: PASS** — target is ≥80% statement coverage on both suites.

![Coverage chart](NFR7_Coverage_Chart.png)

## Backend (pytest-cov)

- Statement coverage: **100.0%** (6288/6288 statements) — PASS
- Tests: 585 passed, 0 failed, 0 errors, 0 skipped (585 total)

## Frontend (Jest/Istanbul)

- Statement coverage: **98.1%** (2541/2590 statements) — PASS
- Branch coverage: 94.5%
- Function coverage: 98.9%
- Line coverage: 99.5%
- Test suites: 24/24 passed
- Tests: 646 passed, 0 failed (646 total)

## Combined verdict

| Suite | Statement coverage | Target | Result |
|-------|--------------------|--------|--------|
| Backend | 100.0% | ≥80% | PASS |
| Frontend | 98.1% | ≥80% | PASS |
| **Combined (mean)** | **99.0%** | ≥80% | **PASS** |

Combined figure is the unweighted mean of the two suites' statement coverage; the overall verdict requires *both* suites individually meet the target, not just the mean.

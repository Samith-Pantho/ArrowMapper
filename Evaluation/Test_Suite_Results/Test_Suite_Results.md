# Test Suite Results — Per-Module Coverage

Granular companion to NFR7's combined verdict: modules are re-aggregated from the same per-file coverage data used there, so a weak module can't hide behind a healthy suite-wide average.

## Backend

![Backend module coverage](Backend_Module_Coverage.png)

| Module | Coverage | Statements | Files | Result |
|--------|---------:|-----------:|------:|--------|
| app root | 100.0% | 59/59 | 2 | PASS |
| api | 100.0% | 47/47 | 2 | PASS |
| routes | 100.0% | 623/623 | 9 | PASS |
| infra | 100.0% | 410/410 | 4 | PASS |
| models | 100.0% | 152/152 | 2 | PASS |
| schemas | 100.0% | 53/53 | 1 | PASS |
| services | 100.0% | 971/971 | 8 | PASS |
| shared | 100.0% | 56/56 | 2 | PASS |
| tests | 100.0% | 3626/3626 | 29 | PASS |
| tests/integration | 100.0% | 291/291 | 2 | PASS |

## Frontend

![Frontend module coverage](Frontend_Module_Coverage.png)

| Module | Coverage | Statements | Files | Result |
|--------|---------:|-----------:|------:|--------|
| pages | 97.6% | 958/982 | 6 | PASS |
| components/editor | 98.1% | 514/524 | 7 | PASS |
| pages/admin | 98.2% | 659/671 | 6 | PASS |
| store | 98.5% | 193/196 | 2 | PASS |
| app root | 100.0% | 6/6 | 2 | PASS |
| api | 100.0% | 97/97 | 1 | PASS |
| components | 100.0% | 98/98 | 2 | PASS |
| utils | 100.0% | 16/16 | 2 | PASS |

## Modules below the 80% target

None — every module meets the ≥80% target.

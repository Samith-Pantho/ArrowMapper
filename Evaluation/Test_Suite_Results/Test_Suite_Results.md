# Test Suite Results — Per-Module Coverage

Granular companion to NFR7's combined verdict: modules are re-aggregated from the same per-file coverage data used there, so a weak module can't hide behind a healthy suite-wide average.

## Backend

![Backend module coverage](Backend_Module_Coverage.png)

| Module | Coverage | Statements | Files | Result |
|--------|---------:|-----------:|------:|--------|
| app root | 100.0% | 63/63 | 2 | PASS |
| api | 100.0% | 48/48 | 2 | PASS |
| routes | 100.0% | 794/794 | 13 | PASS |
| infra | 100.0% | 400/400 | 4 | PASS |
| models | 100.0% | 161/161 | 2 | PASS |
| schemas | 100.0% | 58/58 | 1 | PASS |
| services | 100.0% | 1185/1185 | 14 | PASS |
| shared | 100.0% | 45/45 | 2 | PASS |
| tests | 100.0% | 3685/3685 | 37 | PASS |
| tests/integration | 100.0% | 372/372 | 2 | PASS |

## Frontend

![Frontend module coverage](Frontend_Module_Coverage.png)

| Module | Coverage | Statements | Files | Result |
|--------|---------:|-----------:|------:|--------|
| pages | 93.4% | 877/939 | 6 | PASS |
| pages/admin | 95.8% | 619/646 | 6 | PASS |
| components/editor | 96.7% | 470/486 | 7 | PASS |
| store | 96.9% | 127/131 | 1 | PASS |
| app root | 100.0% | 6/6 | 2 | PASS |
| api | 100.0% | 119/119 | 1 | PASS |
| components | 100.0% | 98/98 | 2 | PASS |
| utils | 100.0% | 9/9 | 1 | PASS |

## Modules below the 80% target

None — every module meets the ≥80% target.

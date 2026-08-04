# Test Suite Results — Per-Module Coverage

Granular companion to NFR7's combined verdict: modules are re-aggregated from the same per-file coverage data used there, so a weak module can't hide behind a healthy suite-wide average.

## Backend

![Backend module coverage](Backend_Module_Coverage.png)

| Module | Coverage | Statements | Files | Result |
|--------|---------:|-----------:|------:|--------|
| app root | 100.0% | 59/59 | 2 | PASS |
| api | 100.0% | 43/43 | 2 | PASS |
| routes | 100.0% | 632/632 | 9 | PASS |
| infra | 100.0% | 373/373 | 4 | PASS |
| models | 100.0% | 161/161 | 2 | PASS |
| schemas | 100.0% | 52/52 | 1 | PASS |
| services | 100.0% | 1021/1021 | 10 | PASS |
| shared | 100.0% | 45/45 | 2 | PASS |
| tests | 100.0% | 3103/3103 | 29 | PASS |
| tests/integration | 100.0% | 284/284 | 2 | PASS |

## Frontend

![Frontend module coverage](Frontend_Module_Coverage.png)

| Module | Coverage | Statements | Files | Result |
|--------|---------:|-----------:|------:|--------|
| components/editor | 91.5% | 482/527 | 7 | PASS |
| pages | 91.8% | 881/960 | 6 | PASS |
| pages/admin | 93.9% | 628/669 | 6 | PASS |
| store | 96.9% | 127/131 | 1 | PASS |
| app root | 100.0% | 6/6 | 2 | PASS |
| api | 100.0% | 97/97 | 1 | PASS |
| components | 100.0% | 98/98 | 2 | PASS |
| utils | 100.0% | 9/9 | 1 | PASS |

## Modules below the 80% target

None — every module meets the ≥80% target.

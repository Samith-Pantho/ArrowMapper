# Persistence & Version-History Evaluation — Results (Claim 2)

**Overall result: PASS**

| Assertion | Result |
|---|---|
| Immutable match — v1 (b696881f-6731-45ac-9284-d66d8e0d5473) | True |
| Immutable match — v2 (1474e07f-8d5f-40b5-adea-2501eb9e228d) | True |
| Immutable match — v3 (55b6c3ec-bd6d-44ed-bca0-2977bd6d8a29) | True |
| Chain reconstruction (['55b6c3ec-bd6d-44ed-bca0-2977bd6d8a29', '1474e07f-8d5f-40b5-adea-2501eb9e228d', 'b696881f-6731-45ac-9284-d66d8e0d5473']) | PASS |
| Diff — angular speed (expected unchanged) | unchanged / match=True |
| Diff — mass flow (expected unchanged) | unchanged / match=True |
| Diff — pressure (expected unchanged) | unchanged / match=True |
| Diff — volumetric flow rate (expected added) | added / match=True |
| Diff — thermodynamic temperature (expected removed) | removed / match=True |
| Audit rows for 3 saves (3/3) | True |
| Audit rows carry required fields | True |
| Malformed save rejected + not persisted (atomic) | True |

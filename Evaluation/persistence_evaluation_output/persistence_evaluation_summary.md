# Persistence & Version-History Evaluation — Results (Claim 2)

**Overall result: PASS**

| Assertion | Result |
|---|---|
| Immutable match — v1 (b22f81e9-d5b2-47a7-b1fd-3cd69ec10d04) | True |
| Immutable match — v2 (dcd7b607-773d-442c-921b-24e8e33932d2) | True |
| Immutable match — v3 (e9a57888-a58c-4ddf-bfbc-0182aa21275b) | True |
| Chain reconstruction (['e9a57888-a58c-4ddf-bfbc-0182aa21275b', 'dcd7b607-773d-442c-921b-24e8e33932d2', 'b22f81e9-d5b2-47a7-b1fd-3cd69ec10d04']) | PASS |
| Diff — angular speed (expected unchanged) | unchanged / match=True |
| Diff — mass flow (expected unchanged) | unchanged / match=True |
| Diff — pressure (expected unchanged) | unchanged / match=True |
| Diff — volumetric flow rate (expected added) | added / match=True |
| Diff — thermodynamic temperature (expected removed) | removed / match=True |
| Audit rows for 3 saves (3/3) | True |
| Audit rows carry required fields | True |
| Malformed save rejected + not persisted (atomic) | True |

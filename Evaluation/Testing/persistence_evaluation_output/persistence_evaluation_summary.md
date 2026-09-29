# Persistence & Version-History Evaluation — Results (Claim 2)

**Overall result: PASS**

| Assertion | Result |
|---|---|
| Immutable match — v1 (b94ea55f-c596-4472-8920-2e4d8fe8a939) | True |
| Immutable match — v2 (cb03d5d2-5a09-4f89-bc08-f3e62c7ea4e8) | True |
| Immutable match — v3 (76955886-94bf-4d2b-b9f8-2f040819e93e) | True |
| Chain reconstruction (['76955886-94bf-4d2b-b9f8-2f040819e93e', 'cb03d5d2-5a09-4f89-bc08-f3e62c7ea4e8', 'b94ea55f-c596-4472-8920-2e4d8fe8a939']) | PASS |
| Diff — angular speed (expected unchanged) | unchanged / match=True |
| Diff — mass flow (expected unchanged) | unchanged / match=True |
| Diff — pressure (expected unchanged) | unchanged / match=True |
| Diff — volumetric flow rate (expected added) | added / match=True |
| Diff — thermodynamic temperature (expected removed) | removed / match=True |
| Audit rows for 3 saves (3/3) | True |
| Audit rows carry required fields | True |
| Malformed save rejected + not persisted (atomic) | True |

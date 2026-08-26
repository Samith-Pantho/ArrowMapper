# Persistence & Version-History Evaluation — Results (Claim 2)

**Overall result: PASS**

| Assertion | Result |
|---|---|
| Immutable match — v1 (95145dbe-4cea-41e4-bc0c-3fc3113afd37) | True |
| Immutable match — v2 (3417f247-283d-4bbb-b6da-c98076a19aee) | True |
| Immutable match — v3 (e20a1b81-fb67-4482-8167-ad827dddcef2) | True |
| Chain reconstruction (['e20a1b81-fb67-4482-8167-ad827dddcef2', '3417f247-283d-4bbb-b6da-c98076a19aee', '95145dbe-4cea-41e4-bc0c-3fc3113afd37']) | PASS |
| Diff — acceleration (expected unchanged) | unchanged / match=True |
| Diff — acidity (expected unchanged) | unchanged / match=True |
| Diff — angular acceleration (expected unchanged) | unchanged / match=True |
| Diff — angular velocity (expected added) | added / match=True |
| Diff — angular speed (expected removed) | removed / match=True |
| Audit rows for 3 saves (3/3) | True |
| Audit rows carry required fields | True |
| Malformed save rejected + not persisted (atomic) | True |

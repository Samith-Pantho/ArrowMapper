# Cross-Company Comparison Evaluation — Results (Claim 4)

**Overall result: PASS**

| Assertion | Result |
|---|---|
| Step 1 — Centrifugal Pump in my-classes | True |
| Step 2 — hA/hB visible via class-versions | True/True |
| Step 3 — version-class-data found (A/B) | True |
| Outer join — acceleration | A=rpm_shaft, B=speedRPM, match=True |
| Outer join — angular speed | A=temp_out, B=N/A, match=True |
| Outer join — angular acceleration | A=pressure_out, B=N/A, match=True |
| Outer join — acidity | A=mass_flow_kgs, B=flowMass, match=True |
| Outer join — angular velocity | A=N/A, B=vibrationAmp, match=True |
| CSV quality data rows (5 expected) | 5 |
| CSV N/A sentinel occurrences | 12 |
| CSV N/A never rendered blank | True |
| CSV matches expected | True |

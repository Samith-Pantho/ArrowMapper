# Validation Pipeline Evaluation — Results

**Class:** Centrifugal Pump (`http://rds.posccaesar.org/ontology/plm/rdl/PCA_100004064`)
**Data source:** `Centrifugal_pump_20260721_125134.ttl`

**Detection rate: 23/23 planted errors correctly detected (100%)**
**False positives on clean rows:** 0
**Overall validation status:** error

## Layer statuses

| Layer | Status |
|-------|--------|
| completeness | warning |
| iri_syntax | error |
| term_existence | error |
| applicability | warning |

## Per-row results

| Row ID | Planted Error | Expected Layer(s) | Detected By | Severity | Correct? | Message |
|--------|----------------|--------------------|--------------|----------|----------|---------|
| q-invalid-iri | Invalid internalUri (quality) | iri_syntax | iri_syntax | error | ✓ | Invalid IRI for 'pressure': Invalid IRI format |
| q-missing-name | Missing internal name | completeness | completeness | warning | ✓ | Quality 'thermodynamic temperature' has no internal name map |
| q-missing-unit | Missing internal unit | completeness | completeness | warning | ✓ | Quality 'volumetric flow rate' has no internal unit mapped |
| q-missing-dtype | Missing data type | completeness | completeness | warning | ✓ | Quality 'power' has no data type mapped |
| q-fake-uri | Non-existent PCA URI | applicability, term_existence | applicability, term_existence | error, warning | ✓ | URI not found in knowledge graph: http://example.org/fake/no; 'FakeProperty' is not defined as applicable to 'Centrifugal  |
| q-wrong-domain | Wrong domain (angular momentum) | applicability | applicability | warning | ✓ | 'angular momentum' is not defined as applicable to 'Centrifu |
| q-unmapped | Completely unmapped (quality) | completeness | completeness | warning | ✓ | Quality 'mass' has no internal mapping |
| q-invalid-pca-iri | Malformed pcaUri (quality) | iri_syntax | iri_syntax | error | ✓ | Invalid IRI for 'InvalidPcaProperty': Invalid IRI format |
| q-invalid-uom | Malformed uom | iri_syntax | iri_syntax | error | ✓ | Invalid IRI for 'pressure': Invalid IRI format |
| q-fake-uom | Non-existent uom | term_existence | term_existence | error | ✓ | URI not found in knowledge graph: http://example.org/fake/uo |
| q-L1-L2-combo | Missing unit + invalid internalUri | completeness, iri_syntax | completeness, iri_syntax | error, warning | ✓ | Quality 'thermodynamic temperature' has no internal unit map; Invalid IRI for 'thermodynamic temperature': Invalid IRI for |
| q-L1-L4-combo | Missing name + wrong domain | applicability, completeness | applicability, completeness | warning | ✓ | Quality 'Kelvin–Joule effect' has no internal name mapped; 'Kelvin–Joule effect' is not defined as applicable to 'Centr |
| q-L2-L4-combo | Invalid internalUri + wrong domain | applicability, iri_syntax | applicability, iri_syntax | error, warning | ✓ | Invalid IRI for 'Kelvin–Joule effect': Invalid IRI format; 'Kelvin–Joule effect' is not defined as applicable to 'Centr |
| q-L1-L2-L3 | Missing dataType + invalid internalUri + fake pcaUri | applicability, completeness, iri_syntax, term_existence | applicability, completeness, iri_syntax, term_existence | error, warning | ✓ | Quality 'FakeProperty2' has no data type mapped; Invalid IRI for 'FakeProperty2': Invalid IRI format; URI not found in knowledge graph: http://example.org/fake/pr; 'FakeProperty2' is not defined as applicable to 'Centrifugal |
| q-fake-internal-uri | Non-existent internalUri (quality) | applicability, term_existence | applicability, term_existence | error, warning | ✓ | URI not found in knowledge graph: http://example.org/fake/in; Internal URI http://example.org/fake/internal/flow of 'volum |
| q-wrong-domain-internal | Non-applicable internalUri (angular momentum) | applicability | applicability | warning | ✓ | Internal URI http://rds.posccaesar.org/ontology/plm/rdl/PCA_ |
| q-clean-pressure | Clean quality: pressure | None | None | — | ✓ | — |
| q-clean-mass | Clean quality: mass | None | None | — | ✓ | — |
| a-missing-return | Missing return type | completeness | completeness | warning | ✓ | Activity 'Pumping' has no return type mapped |
| a-invalid-pca-iri | Malformed pcaUri (activity) | iri_syntax | iri_syntax | error | ✓ | Invalid IRI for 'InvalidPcaActivity': Invalid IRI format |
| a-fake-uri | Non-existent PCA URI (activity) | applicability, term_existence | applicability, term_existence | error, warning | ✓ | URI not found in knowledge graph: http://example.org/fake/ac; 'FakeActivity' is not defined as applicable to 'Centrifugal  |
| a-L1-L2-combo | Missing return type + invalid internalUri | completeness, iri_syntax | completeness, iri_syntax | error, warning | ✓ | Activity 'Transporting' has no return type mapped; Invalid IRI for 'Transporting': Invalid IRI format |
| a-unmapped | Completely unmapped (activity) | completeness | completeness | warning | ✓ | Activity 'Measuring' has no internal mapping |
| a-invalid-iri | Invalid internalUri (activity) | iri_syntax | iri_syntax | error | ✓ | Invalid IRI for 'Transporting': Invalid IRI format |
| a-fake-internal-uri | Non-existent internalUri (activity) | applicability, term_existence | applicability, term_existence | error, warning | ✓ | URI not found in knowledge graph: http://example.org/fake/in; Internal URI http://example.org/fake/internal/act of 'Transp |
| a-clean-pumping | Clean activity: Pumping | None | None | — | ✓ | — |
| a-clean-measuring | Clean activity: Measuring | None | None | — | ✓ | — |

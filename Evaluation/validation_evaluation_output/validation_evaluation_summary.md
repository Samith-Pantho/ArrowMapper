# Validation Pipeline Evaluation — Results

**Class:** Centrifugal Pump (`http://rds.posccaesar.org/ontology/plm/rdl/PCA_100004064`)
**Data source:** `Centrifugal_pump_20260721_125134.ttl`

**Detection rate: 20/20 planted errors correctly detected (100%)**
**False positives on clean rows:** 0
**Overall validation status:** error

## Layer statuses

| Layer | Status |
|-------|--------|
| shacl | warning |
| owl | error |
| uri | error |
| domain_range | warning |

## Per-row results

| Row ID | Planted Error | Expected Layer(s) | Detected By | Severity | Correct? | Message |
|--------|----------------|--------------------|--------------|----------|----------|---------|
| q-invalid-iri | Invalid internalUri (quality) | owl | owl | error | ✓ | Invalid IRI for 'pressure': Invalid IRI format |
| q-missing-name | Missing internal name | shacl | shacl | warning | ✓ | Quality 'thermodynamic temperature' has no internal name map |
| q-missing-unit | Missing internal unit | shacl | shacl | warning | ✓ | Quality 'volumetric flow rate' has no internal unit mapped |
| q-missing-dtype | Missing data type | shacl | shacl | warning | ✓ | Quality 'power' has no data type mapped |
| q-fake-uri | Non-existent PCA URI | domain_range, uri | domain_range, uri | error, warning | ✓ | URI not found in knowledge graph: http://example.org/fake/no; 'FakeProperty' is not defined as applicable to 'Centrifugal  |
| q-wrong-domain | Wrong domain (Kelvin–Joule effect) | domain_range | domain_range | warning | ✓ | 'Kelvin–Joule effect' is not defined as applicable to 'Centr |
| q-unmapped | Completely unmapped (quality) | shacl | shacl | warning | ✓ | Quality 'mass' has no internal mapping |
| q-invalid-pca-iri | Malformed pcaUri (quality) | owl | owl | error | ✓ | Invalid IRI for 'InvalidPcaProperty': Invalid IRI format |
| q-invalid-uom | Malformed uom | owl | owl | error | ✓ | Invalid IRI for 'pressure': Invalid IRI format |
| q-fake-uom | Non-existent uom | uri | uri | error | ✓ | URI not found in knowledge graph: http://example.org/fake/uo |
| q-L1-L2-combo | Missing unit + invalid internalUri | owl, shacl | owl, shacl | error, warning | ✓ | Quality 'thermodynamic temperature' has no internal unit map; Invalid IRI for 'thermodynamic temperature': Invalid IRI for |
| q-L1-L4-combo | Missing name + wrong domain | domain_range, shacl | domain_range, shacl | warning | ✓ | Quality 'Kelvin–Joule effect' has no internal name mapped; 'Kelvin–Joule effect' is not defined as applicable to 'Centr |
| q-L2-L4-combo | Invalid internalUri + wrong domain | domain_range, owl | domain_range, owl | error, warning | ✓ | Invalid IRI for 'Kelvin–Joule effect': Invalid IRI format; 'Kelvin–Joule effect' is not defined as applicable to 'Centr |
| q-L1-L2-L3 | Missing dataType + invalid internalUri + fake pcaUri | domain_range, owl, shacl, uri | domain_range, owl, shacl, uri | error, warning | ✓ | Quality 'FakeProperty2' has no data type mapped; Invalid IRI for 'FakeProperty2': Invalid IRI format; URI not found in knowledge graph: http://example.org/fake/pr; 'FakeProperty2' is not defined as applicable to 'Centrifugal |
| q-clean-pressure | Clean quality: pressure | None | None | — | ✓ | — |
| q-clean-mass | Clean quality: mass | None | None | — | ✓ | — |
| a-missing-return | Missing return type | shacl | shacl | warning | ✓ | Activity 'Pumping' has no return type mapped |
| a-invalid-pca-iri | Malformed pcaUri (activity) | owl | owl | error | ✓ | Invalid IRI for 'InvalidPcaActivity': Invalid IRI format |
| a-fake-uri | Non-existent PCA URI (activity) | domain_range, uri | domain_range, uri | error, warning | ✓ | URI not found in knowledge graph: http://example.org/fake/ac; 'FakeActivity' is not defined as applicable to 'Centrifugal  |
| a-L1-L2-combo | Missing return type + invalid internalUri | owl, shacl | owl, shacl | error, warning | ✓ | Activity 'Transporting' has no return type mapped; Invalid IRI for 'Transporting': Invalid IRI format |
| a-unmapped | Completely unmapped (activity) | shacl | shacl | warning | ✓ | Activity 'Measuring' has no internal mapping |
| a-invalid-iri | Invalid internalUri (activity) | owl | owl | error | ✓ | Invalid IRI for 'Transporting': Invalid IRI format |
| a-clean-pumping | Clean activity: Pumping | None | None | — | ✓ | — |
| a-clean-measuring | Clean activity: Measuring | None | None | — | ✓ | — |

# Ontology Builder Verification Suite — Results

**Class:** Centrifugal Pump (`http://rds.posccaesar.org/ontology/plm/rdl/PCA_100004064`)
**TTL file:** `Centrifugal_pump_20260721_125134.ttl`
**Custom named graph:** `http://arrowmapper/custom-mappings/centrifugal-pump`

**Result: 8/8 suite checks passed**
**Restrictions fully verified: 69/69 (100%)**

## Three-way counts (TTL vs GraphDB vs API)

| Metric | TTL (rdflib) | GraphDB (SPARQL) | Backend API |
|--------|--------------|-------------------|-------------|
| Qualities | 48 | 48 | 48 |
| Activities | 21 | 21 | 21 |

## Suite checks

| Check | Expected | Actual | Result |
|-------|----------|--------|--------|
| Restrictions stored in exactly one graph | 1 | 1 | PASS |
| All TTL restrictions stored in GraphDB | 69 | 69 | PASS |
| All URIs exist in PCA RDL core | 69 | 69 | PASS |
| Custom graph listed by API | True | True | PASS |
| API quality count matches TTL & SPARQL | 48/48 | 48 | PASS |
| API activity count matches TTL & SPARQL | 21/21 | 21 | PASS |
| No restriction leakage into core graphs | 0 | 0 | PASS |
| Custom graph triple count plausible | >=276 | 276 | PASS |

## Per-restriction cross-check

| Label | Type | OWL Predicate | TTL↔GraphDB | In PCA Core | PCA ID |
|-------|------|----------------|--------------|--------------|--------|
| acceleration | Quality | lis:hasQuality | OK | ✓ | PCA_100003561 |
| angular speed | Quality | lis:hasQuality | OK | ✓ | PCA_100003564 |
| angular velocity | Quality | lis:hasQuality | OK | ✓ | PCA_100003565 |
| area | Quality | lis:hasQuality | OK | ✓ | PCA_100003566 |
| density | Quality | lis:hasQuality | OK | ✓ | PCA_100003570 |
| dynamic viscosity | Quality | lis:hasQuality | OK | ✓ | PCA_100003572 |
| electric current | Quality | lis:hasQuality | OK | ✓ | PCA_100003574 |
| electric potential | Quality | lis:hasQuality | OK | ✓ | PCA_100003575 |
| electrical resistance | Quality | lis:hasQuality | OK | ✓ | PCA_100003576 |
| energy | Quality | lis:hasQuality | OK | ✓ | PCA_100003578 |
| force | Quality | lis:hasQuality | OK | ✓ | PCA_100003579 |
| frequency | Quality | lis:hasQuality | OK | ✓ | PCA_100003580 |
| heat capacity | Quality | lis:hasQuality | OK | ✓ | PCA_100003581 |
| kinematic viscosity | Quality | lis:hasQuality | OK | ✓ | PCA_100003584 |
| length | Quality | lis:hasQuality | OK | ✓ | PCA_100003585 |
| mass | Quality | lis:hasQuality | OK | ✓ | PCA_100003589 |
| mass flow | Quality | lis:hasQuality | OK | ✓ | PCA_100003590 |
| number | Quality | lis:hasQuality | OK | ✓ | PCA_100003593 |
| power | Quality | lis:hasQuality | OK | ✓ | PCA_100003595 |
| pressure | Quality | lis:hasQuality | OK | ✓ | PCA_100003596 |
| ratio | Quality | lis:hasQuality | OK | ✓ | PCA_100003597 |
| sound pressure level | Quality | lis:hasQuality | OK | ✓ | PCA_100003598 |
| speed | Quality | lis:hasQuality | OK | ✓ | PCA_100003599 |
| surface tension | Quality | lis:hasQuality | OK | ✓ | PCA_100003600 |
| thermodynamic temperature | Quality | lis:hasQuality | OK | ✓ | PCA_100003601 |
| thermal conductivity | Quality | lis:hasQuality | OK | ✓ | PCA_100003602 |
| time | Quality | lis:hasQuality | OK | ✓ | PCA_100003603 |
| velocity | Quality | lis:hasQuality | OK | ✓ | PCA_100003604 |
| volume | Quality | lis:hasQuality | OK | ✓ | PCA_100003605 |
| volumetric flow rate | Quality | lis:hasQuality | OK | ✓ | PCA_100003606 |
| dimensionless property | Quality | lis:hasQuality | OK | ✓ | PCA_100003641 |
| angular acceleration | Quality | lis:hasQuality | OK | ✓ | PCA_100003817 |
| apparent power | Quality | lis:hasQuality | OK | ✓ | PCA_100003821 |
| concentration | Quality | lis:hasQuality | OK | ✓ | PCA_100003827 |
| entropy | Quality | lis:hasQuality | OK | ✓ | PCA_100003840 |
| fouling resistance | Quality | lis:hasQuality | OK | ✓ | PCA_100003843 |
| mass moment of inertia | Quality | lis:hasQuality | OK | ✓ | PCA_100003854 |
| mass proportion | Quality | lis:hasQuality | OK | ✓ | PCA_100003855 |
| pressure rate change | Quality | lis:hasQuality | OK | ✓ | PCA_100003865 |
| reactive power | Quality | lis:hasQuality | OK | ✓ | PCA_100003870 |
| specific energy | Quality | lis:hasQuality | OK | ✓ | PCA_100003875 |
| specific heat capacity | Quality | lis:hasQuality | OK | ✓ | PCA_100003876 |
| specific volume | Quality | lis:hasQuality | OK | ✓ | PCA_100003878 |
| specific weight | Quality | lis:hasQuality | OK | ✓ | PCA_100003879 |
| hardness | Quality | lis:hasQuality | OK | ✓ | PCA_100005185 |
| acidity | Quality | lis:hasQuality | OK | ✓ | PCA_100005190 |
| torque | Quality | lis:hasQuality | OK | ✓ | PCA_100005198 |
| turbidity | Quality | lis:hasQuality | OK | ✓ | PCA_100005200 |
| Process Step | Activity | lis:participantIn | OK | ✓ | PCA_100000002 |
| Unit Operation | Activity | lis:participantIn | OK | ✓ | PCA_100000003 |
| Entropy Change | Activity | lis:participantIn | OK | ✓ | PCA_100000004 |
| Enthalpy Change | Activity | lis:participantIn | OK | ✓ | PCA_100000005 |
| Containing | Activity | lis:participantIn | OK | ✓ | PCA_100000008 |
| Transporting | Activity | lis:participantIn | OK | ✓ | PCA_100000009 |
| Compression | Activity | lis:participantIn | OK | ✓ | PCA_100000010 |
| Pumping | Activity | lis:participantIn | OK | ✓ | PCA_100000011 |
| Heating | Activity | lis:participantIn | OK | ✓ | PCA_100000012 |
| Sensing | Activity | lis:participantIn | OK | ✓ | PCA_100004133 |
| Measuring | Activity | lis:participantIn | OK | ✓ | PCA_100004135 |
| Connecting | Activity | lis:participantIn | OK | ✓ | PCA_100004136 |
| Controlling | Activity | lis:participantIn | OK | ✓ | PCA_100004140 |
| Closing | Activity | lis:participantIn | OK | ✓ | PCA_100004141 |
| Opening | Activity | lis:participantIn | OK | ✓ | PCA_100004142 |
| Guiding | Activity | lis:participantIn | OK | ✓ | PCA_100004149 |
| Sending | Activity | lis:participantIn | OK | ✓ | PCA_100004150 |
| Barring | Activity | lis:participantIn | OK | ✓ | PCA_100004153 |
| Receiving | Activity | lis:participantIn | OK | ✓ | PCA_100004154 |
| Conducting | Activity | lis:participantIn | OK | ✓ | PCA_100004155 |
| Deflecting | Activity | lis:participantIn | OK | ✓ | PCA_100004156 |

## Named graph triple counts

| Graph | Triples |
|-------|---------|
| http://rds.posccaesar.org/ontology/plm/ont/core | 24,285 |
| http://arrowmapper/custom-mappings/centrifugal-pump (custom) | 276 |

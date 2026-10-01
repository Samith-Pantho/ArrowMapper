"""Independent primitives for the RO2 guided-selection evaluation.

The expected values in this module come only from the pinned Turtle files.  It
does not import the production GraphDB queries or React code that it evaluates.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from rdflib import URIRef
from rdflib.namespace import OWL, RDF, RDFS

from validation.common.ro1 import (
    HAS_QUALITY,
    PARTICIPANT_IN,
    OntologyPopulation,
    TemplateCase,
    RdlOracle,
    inherited_source_restrictions,
    precision_recall,
)


PCA_DEFAULT_UNIT = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100000510"
PCA_APPLICABLE_UNIT = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003769"
OM2_SYMBOL = "http://www.ontology-of-units-of-measure.org/resource/om-2/symbol"


@dataclass(frozen=True, order=True)
class UnitValue:
    uri: str
    label: str
    symbol: str

    def as_dict(self) -> dict[str, str]:
        return {"uri": self.uri, "label": self.label, "symbol": self.symbol}


def licensed_properties(
    oracle: RdlOracle, population: OntologyPopulation, class_uri: str
) -> tuple[set[str], set[str]]:
    """Return the source-entailed quality and activity decision sets."""
    quality_uris = {term.uri for term in population.qualities}
    activity_uris = {term.uri for term in population.activities}
    restrictions = inherited_source_restrictions(oracle, class_uri)
    qualities = {
        filler
        for predicate, filler in restrictions
        if predicate == HAS_QUALITY and filler in quality_uris
    }
    activities = {
        filler
        for predicate, filler in restrictions
        if predicate == PARTICIPANT_IN and filler in activity_uris
    }
    return qualities, activities


def restriction_fillers(
    oracle: RdlOracle, cases_by_class: dict[str, TemplateCase]
) -> dict[str, set[str]]:
    """Return the fillers that carry a someValuesFrom restriction node.

    A filler only has a restriction node in the repository if something asserts
    one for it: either the pinned source ontology, or the registered template
    that the study installs.  This is what decides whether GraphDB can derive a
    broader decision for another class (see
    `licensed_properties_with_template`), so it is derived here from the pinned
    files and the registered selections alone.
    """
    fillers: dict[str, set[str]] = {HAS_QUALITY: set(), PARTICIPANT_IN: set()}
    for restriction in oracle.graph.subjects(RDF.type, OWL.Restriction):
        properties = {str(value) for value in oracle.graph.objects(restriction, OWL.onProperty)}
        targets = {str(value) for value in oracle.graph.objects(restriction, OWL.someValuesFrom)}
        for predicate in properties & set(fillers):
            fillers[predicate].update(targets)
    for case in cases_by_class.values():
        fillers[HAS_QUALITY].update(term.uri for term in case.qualities)
        fillers[PARTICIPANT_IN].update(term.uri for term in case.activities)
    return fillers


def _materialised_decisions(
    oracle: RdlOracle,
    selected: set[str],
    *,
    fillers_present: set[str],
    catalogue: set[str],
) -> set[str]:
    """Add the broader terms OWL 2 RL derives for an already-licensed filler."""
    decisions = set(selected)
    for filler in selected:
        decisions.update(
            ancestor
            for ancestor in oracle.transitive_superclasses(filler, include_child=False)
            if ancestor in fillers_present and ancestor in catalogue
        )
    return decisions


def licensed_properties_with_template(
    oracle: RdlOracle,
    population: OntologyPopulation,
    class_uri: str,
    cases_by_class: dict[str, TemplateCase],
    fillers_present: dict[str, set[str]] | None = None,
) -> tuple[set[str], set[str]]:
    """Return the OWL 2 RL decision set after adding one registered template.

    Three things widen the decision set for a selected class, and the live API
    returns the union of all three.

    First, restrictions attached to a named superclass are inherited by the
    class, because `get_mapped_qualities_for_class` matches `rdfs:subClassOf`
    over the reasoned repository.

    Second, the template's own selections for the class and for any of its named
    superclasses apply, because that is what the stored template asserts.

    Third -- and this is why a selected filler does widen the set -- OWL 2 RL
    orders the restriction classes themselves: where the repository holds both
    `participantIn some ProcessStep` and `participantIn some PlantProcess`, and
    `ProcessStep` is a subclass of `PlantProcess`, the first restriction class is
    entailed to be a subclass of the second.  A class licensed for the narrower
    filler therefore also reaches the broader restriction node through
    `rdfs:subClassOf`, and the API reports both terms.  The entailment needs the
    broader restriction node to exist, so only an ancestor that something else
    already asserts as a filler appears; an ancestor nothing selects anywhere has
    no restriction class to be ordered against and stays absent.  `restriction_fillers`
    supplies that condition from the pinned source and the registered template.

    Pass `fillers_present` to reuse one seed's filler sets across its classes;
    it is derived from `cases_by_class` when omitted.
    """
    qualities, activities = licensed_properties(oracle, population, class_uri)
    quality_uris = {term.uri for term in population.qualities}
    activity_uris = {term.uri for term in population.activities}
    applicable_classes = oracle.transitive_superclasses(class_uri, include_child=True)
    for applicable_class in applicable_classes:
        case = cases_by_class.get(applicable_class)
        if case is None:
            continue
        qualities.update(term.uri for term in case.qualities if term.uri in quality_uris)
        activities.update(term.uri for term in case.activities if term.uri in activity_uris)
    present = fillers_present if fillers_present is not None else restriction_fillers(
        oracle, cases_by_class
    )
    qualities = _materialised_decisions(
        oracle,
        qualities,
        fillers_present=present.get(HAS_QUALITY, set()),
        catalogue=quality_uris,
    )
    activities = _materialised_decisions(
        oracle,
        activities,
        fillers_present=present.get(PARTICIPANT_IN, set()),
        catalogue=activity_uris,
    )
    return qualities, activities


def api_property_sets(payload: dict[str, Any]) -> tuple[set[str], set[str]]:
    """Normalise the existing ``class-mappings`` response to URI sets."""
    qualities = {
        str(item["quality"])
        for item in payload.get("qualities", [])
        if isinstance(item, dict) and item.get("quality")
    }
    activities = {
        str(item["activity"])
        for item in payload.get("activities", [])
        if isinstance(item, dict) and item.get("activity")
    }
    return qualities, activities


def compare_selection(
    expected_qualities: set[str],
    expected_activities: set[str],
    payload: dict[str, Any],
) -> dict[str, Any]:
    actual_qualities, actual_activities = api_property_sets(payload)
    quality = precision_recall(expected_qualities, actual_qualities)
    activity = precision_recall(expected_activities, actual_activities)
    return {
        "quality": quality,
        "activity": activity,
        "missing_qualities": sorted(expected_qualities - actual_qualities),
        "unexpected_qualities": sorted(actual_qualities - expected_qualities),
        "missing_activities": sorted(expected_activities - actual_activities),
        "unexpected_activities": sorted(actual_activities - expected_activities),
        "pass": expected_qualities == actual_qualities
        and expected_activities == actual_activities,
    }


def offered_classes(cases_by_class: dict[str, TemplateCase]) -> dict[str, str]:
    """Return the class URIs and labels the guided editor should offer.

    The production query behind `mapped-classes-with-labels` returns every class
    carrying at least one restriction in a graph that is not a declared
    ontology, which is exactly the set of classes a stored template maps.
    `build_registered_cases` gives every case at least one quality and one
    activity, so a seed's complete template licenses all of its classes.
    """
    return {
        case.class_uri: case.class_label
        for case in cases_by_class.values()
        if case.qualities or case.activities
    }


def compare_offered_classes(
    expected: dict[str, str], payload: Iterable[dict[str, Any]]
) -> dict[str, Any]:
    """Compare the offered class list with the independently derived expectation.

    A missing class is an equipment class the engineer cannot select at all even
    though the template licenses it; an unexpected one is a class offered with
    no stored mapping behind it. Labels are compared separately, because a class
    offered under the wrong name is a different defect from a class missing.
    """
    actual = {
        str(item["classUri"]): str(item.get("classLabel", ""))
        for item in payload
        if isinstance(item, dict) and item.get("classUri")
    }
    uri_metrics = precision_recall(set(expected), set(actual))
    common = set(expected) & set(actual)
    label_matches = sum(expected[uri] == actual[uri] for uri in common)
    label_mismatches = [
        {"class_uri": uri, "expected_label": expected[uri], "actual_label": actual[uri]}
        for uri in sorted(common)
        if expected[uri] != actual[uri]
    ]
    return {
        **uri_metrics,
        "expected_count": len(expected),
        "actual_count": len(actual),
        "missing_classes": sorted(set(expected) - set(actual)),
        "unexpected_classes": sorted(set(actual) - set(expected)),
        "label_matches": label_matches,
        "label_total": len(common),
        "label_accuracy": label_matches / len(common) if common else 1.0,
        "label_mismatches": label_mismatches,
        "pass": set(expected) == set(actual) and not label_mismatches,
    }


def _first_text(oracle: RdlOracle, subject: str, predicate: str) -> str:
    values = sorted(str(value) for value in oracle.graph.objects(URIRef(subject), URIRef(predicate)))
    return values[0] if values else ""


def unit_value(oracle: RdlOracle, unit_uri: str) -> UnitValue:
    return UnitValue(
        uri=unit_uri,
        label=_first_text(oracle, unit_uri, str(RDFS.label)),
        symbol=_first_text(oracle, unit_uri, OM2_SYMBOL),
    )


def direct_pca_units(oracle: RdlOracle, quality_uri: str) -> set[UnitValue]:
    """Units asserted with PCA's default/applicable unit properties."""
    subject = URIRef(quality_uri)
    uris = {
        str(value)
        for predicate in (PCA_DEFAULT_UNIT, PCA_APPLICABLE_UNIT)
        for value in oracle.graph.objects(subject, URIRef(predicate))
    }
    return {unit_value(oracle, uri) for uri in uris}


def explicit_seealso_units(oracle: RdlOracle, quality_uri: str) -> set[UnitValue]:
    """Units visible to the production query when subproperty reasoning is off."""
    uris = {
        str(value)
        for value in oracle.graph.objects(URIRef(quality_uri), RDFS.seeAlso)
    }
    return {unit_value(oracle, uri) for uri in uris}


def entailed_units(oracle: RdlOracle, quality_uri: str) -> set[UnitValue]:
    uris = oracle.entailed_objects_via_subproperties(quality_uri, str(RDFS.seeAlso))
    return {unit_value(oracle, uri) for uri in uris}


def api_units(items: Iterable[dict[str, Any]]) -> set[UnitValue]:
    return {
        UnitValue(
            uri=str(item.get("uom", "")),
            label=str(item.get("uomLabel", "")),
            symbol=str(item.get("uomSymbol", "")),
        )
        for item in items
        if item.get("uom")
    }


def unit_comparison(expected: set[UnitValue], actual: set[UnitValue]) -> dict[str, Any]:
    expected_uris = {item.uri for item in expected}
    actual_uris = {item.uri for item in actual}
    uri_metrics = precision_recall(expected_uris, actual_uris)
    common = expected_uris & actual_uris
    expected_by_uri = {item.uri: item for item in expected}
    actual_by_uri = {item.uri: item for item in actual}
    label_matches = sum(
        expected_by_uri[uri].label == actual_by_uri[uri].label for uri in common
    )
    symbol_matches = sum(
        expected_by_uri[uri].symbol == actual_by_uri[uri].symbol for uri in common
    )
    return {
        **uri_metrics,
        "label_matches": label_matches,
        "label_total": len(common),
        "label_accuracy": label_matches / len(common) if common else 1.0,
        "symbol_matches": symbol_matches,
        "symbol_total": len(common),
        "symbol_accuracy": symbol_matches / len(common) if common else 1.0,
        "missing": [item.as_dict() for item in sorted(expected - actual)],
        "unexpected": [item.as_dict() for item in sorted(actual - expected)],
        "pass": expected == actual,
    }

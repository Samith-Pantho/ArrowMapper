"""Independent primitives for the RO2 guided-selection evaluation.

The expected values in this module come only from the pinned Turtle files.  It
does not import the production GraphDB queries or React code that it evaluates.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from rdflib import URIRef
from rdflib.namespace import RDFS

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


def licensed_properties_with_template(
    oracle: RdlOracle,
    population: OntologyPopulation,
    class_uri: str,
    cases_by_class: dict[str, TemplateCase],
) -> tuple[set[str], set[str]]:
    """Return the OWL 2 RL decision set after adding one registered template.

    Restrictions attached to named superclasses are inherited by the selected
    class. GraphDB also exposes named superclasses of a selected filler, so the
    independent expectation expands both axes without querying GraphDB.
    """
    qualities, activities = licensed_properties(oracle, population, class_uri)
    quality_uris = {term.uri for term in population.qualities}
    activity_uris = {term.uri for term in population.activities}
    applicable_classes = oracle.transitive_superclasses(class_uri, include_child=True)
    for applicable_class in applicable_classes:
        case = cases_by_class.get(applicable_class)
        if case is None:
            continue
        for term in case.qualities:
            qualities.update(
                oracle.transitive_superclasses(term.uri, include_child=True) & quality_uris
            )
        for term in case.activities:
            activities.update(
                oracle.transitive_superclasses(term.uri, include_child=True) & activity_uris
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

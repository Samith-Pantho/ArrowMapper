"""Independent, source-file-based oracle for PCA RDL and IDO inputs."""

from __future__ import annotations

import hashlib
from collections import deque
from pathlib import Path
from typing import Iterable

try:
    from rdflib import Graph, URIRef
    from rdflib.compare import to_isomorphic
    from rdflib.namespace import OWL, RDF, RDFS, SKOS
except ImportError as exc:  # Allow configuration-only foundation commands to run.
    Graph = None  # type: ignore[assignment]
    URIRef = None  # type: ignore[assignment]
    OWL = RDF = RDFS = SKOS = None  # type: ignore[assignment]
    _RDFLIB_IMPORT_ERROR = exc
else:
    _RDFLIB_IMPORT_ERROR = None


DEFAULT_SOURCE_PATHS = (
    "IDO-PCA RDL/IDO Core.ttl",
    "IDO-PCA RDL/PLM Core.ttl",
    "IDO-PCA RDL/PLM Equipment.ttl",
    "IDO-PCA RDL/PLM Process.ttl",
    "IDO-PCA RDL/PLM Uom.ttl",
)


def _require_rdflib() -> None:
    if _RDFLIB_IMPORT_ERROR is not None:
        raise RuntimeError(
            "rdflib is required for ontology-oracle operations; use the evaluation environment"
        ) from _RDFLIB_IMPORT_ERROR


def graph_digest(graph: "Graph") -> str:
    """Return a blank-node-insensitive digest for a comparison-sized RDF graph.

    Canonicalising the complete PCA RDL graph is unnecessarily expensive. Use
    the pinned file manifest for whole-input integrity and this function for
    generated templates and API round-trip graphs.
    """
    _require_rdflib()
    digest = str(to_isomorphic(graph).graph_digest()).encode("ascii")
    return hashlib.sha256(digest).hexdigest()


class RdlOracle:
    """Query pinned Turtle files without calling ArrowMapper or GraphDB."""

    def __init__(self, graph: "Graph", sources: Iterable[Path]):
        _require_rdflib()
        self.graph = graph
        self.sources = tuple(Path(path) for path in sources)

    @classmethod
    def from_files(cls, paths: Iterable[Path | str], *, rdf_format: str | None = None) -> "RdlOracle":
        _require_rdflib()
        graph = Graph()
        sources = [Path(path).resolve() for path in paths]
        for source in sources:
            if not source.is_file():
                raise FileNotFoundError(source)
            graph.parse(source, format=rdf_format)
        return cls(graph, sources)

    @classmethod
    def from_repository(cls, repo_root: Path | str) -> "RdlOracle":
        root = Path(repo_root)
        return cls.from_files(root / relative for relative in DEFAULT_SOURCE_PATHS)

    def transitive_subclasses(self, root: str, *, include_root: bool = False) -> set[str]:
        root_ref = URIRef(root)
        found: set = {root_ref} if include_root else set()
        queue = deque([root_ref])
        visited = {root_ref}
        while queue:
            parent = queue.popleft()
            for child in self.graph.subjects(RDFS.subClassOf, parent):
                if not isinstance(child, URIRef) or child in visited:
                    continue
                visited.add(child)
                found.add(child)
                queue.append(child)
        return {str(value) for value in found}

    def transitive_superclasses(self, child: str, *, include_child: bool = False) -> set[str]:
        """Return named RDFS superclasses from the pinned asserted source graph."""
        child_ref = URIRef(child)
        found: set = {child_ref} if include_child else set()
        queue = deque([child_ref])
        visited = {child_ref}
        while queue:
            current = queue.popleft()
            for parent in self.graph.objects(current, RDFS.subClassOf):
                if not isinstance(parent, URIRef) or parent in visited:
                    continue
                visited.add(parent)
                found.add(parent)
                queue.append(parent)
        return {str(value) for value in found}

    def subproperties(self, root: str, *, include_root: bool = True) -> set[str]:
        root_ref = URIRef(root)
        found: set = {root_ref} if include_root else set()
        queue = deque([root_ref])
        visited = {root_ref}
        while queue:
            parent = queue.popleft()
            for child in self.graph.subjects(RDFS.subPropertyOf, parent):
                if not isinstance(child, URIRef) or child in visited:
                    continue
                visited.add(child)
                found.add(child)
                queue.append(child)
        return {str(value) for value in found}

    def entailed_objects_via_subproperties(self, subject: str, predicate: str) -> set[str]:
        objects: set[str] = set()
        for property_uri in self.subproperties(predicate):
            objects.update(str(value) for value in self.graph.objects(URIRef(subject), URIRef(property_uri)))
        return objects

    def preferred_label(self, resource: str, languages: tuple[str, ...] = ("en", "")) -> str | None:
        resource_ref = URIRef(resource)
        candidates = list(self.graph.objects(resource_ref, SKOS.prefLabel))
        candidates.extend(self.graph.objects(resource_ref, RDFS.label))
        for language in languages:
            for label in candidates:
                if (getattr(label, "language", None) or "") == language:
                    return str(label)
        return str(candidates[0]) if candidates else None

    def restrictions(self, class_uri: str) -> set[tuple[str, str]]:
        """Return (onProperty, someValuesFrom) pairs directly attached to a class."""
        results: set[tuple[str, str]] = set()
        subject = URIRef(class_uri)
        for restriction in self.graph.objects(subject, RDFS.subClassOf):
            if (restriction, RDF.type, OWL.Restriction) not in self.graph:
                continue
            properties = list(self.graph.objects(restriction, OWL.onProperty))
            fillers = list(self.graph.objects(restriction, OWL.someValuesFrom))
            results.update((str(prop), str(filler)) for prop in properties for filler in fillers)
        return results

    def isomorphic_digest(self) -> str:
        """Digest this graph when it is small enough for RDF canonicalisation."""
        return graph_digest(self.graph)

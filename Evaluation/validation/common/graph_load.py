"""Install a condition graph into the validation GraphDB in blank-node-safe batches.

RO3 installs one combined template-plus-company graph per seed and condition, and
RO4 installs one per seed so its documents validate against a real store. Both
need the same two guarantees, so they share this module: a batch never splits a
blank-node closure, and a transient 5xx is retried because re-sending triples
that are already present changes nothing under RDF set semantics.
"""

from __future__ import annotations

import hashlib
import os
import time
from typing import Any

import requests
from rdflib import BNode, Graph, URIRef

RO3_GRAPHDB_OPERATION_TIMEOUT = 600.0
SKOLEM_NAMESPACE = "urn:arrowmapper:validation:skolem:"


def stable_blank_nodes(graph: "Graph") -> "Graph":
    """A copy of ``graph`` whose blank nodes are named by what they contain and where they hang.

    A blank node has no identity across requests: sending the same Turtle again makes the store
    create a second, unrelated node, so re-sending a restriction is not the no-op that RDF set
    semantics suggests, and the graph grows by one copy of every restriction per send. A node
    named by a hash of its parent, the predicate that reaches it and its own content is the same
    node every time, so the store holds one copy however often the graph is installed.
    """

    def content(node: BNode, seen: frozenset) -> str:
        parts = []
        for predicate, obj in graph.predicate_objects(node):
            if isinstance(obj, BNode):
                text = "[cycle]" if obj in seen else "[" + content(obj, seen | {obj}) + "]"
            else:
                text = obj.n3()
            parts.append(f"{predicate.n3()} {text}")
        return ";".join(sorted(parts))

    assigned: dict[BNode, URIRef] = {}

    def assign(parent: str, node: BNode) -> None:
        if node in assigned:
            return
        digest = hashlib.sha256(f"{parent}\0{content(node, frozenset({node}))}".encode("utf-8")).hexdigest()[:32]
        assigned[node] = URIRef(SKOLEM_NAMESPACE + digest)
        for predicate, obj in graph.predicate_objects(node):
            if isinstance(obj, BNode):
                assign(f"{assigned[node].n3()} {predicate.n3()}", obj)

    for subject, predicate, obj in sorted(graph, key=lambda t: (t[0].n3(), t[1].n3(), t[2].n3())):
        if isinstance(obj, BNode) and not isinstance(subject, BNode):
            assign(f"{subject.n3()} {predicate.n3()}", obj)
    for node in sorted({t for triple in graph for t in triple if isinstance(t, BNode)}, key=str):
        assign("", node)

    result = Graph()
    for prefix, namespace in graph.namespaces():
        result.bind(prefix, namespace)
    for subject, predicate, obj in graph:
        result.add((assigned.get(subject, subject), predicate, assigned.get(obj, obj)))
    return result


def condition_graph_batches(graph: "Graph", max_triples: int) -> list["Graph"]:
    """Split a condition graph for loading without splitting a blank-node closure.

    Each batch is sent as its own Turtle document, so blank node labels are not
    shared between batches. A restriction whose four triples landed either side
    of a boundary would arrive as two unrelated blank nodes, and the condition
    graph would be silently wrong rather than visibly broken -- the load would
    succeed and the validation results would be measured against a graph nobody
    intended. Batching therefore works in whole closures: a named subject plus
    every blank node reachable from it. A closure larger than `max_triples` is
    kept intact rather than split, so the bound is a target, not a guarantee.
    """
    if max_triples <= 0:
        raise ValueError("RO3 condition batch size must be greater than zero")

    def closure(node) -> tuple[list, set]:
        triples: list = []
        touched: set = set()
        stack = [node]
        while stack:
            current = stack.pop()
            if current in touched:
                continue
            touched.add(current)
            for predicate, obj in graph.predicate_objects(current):
                triples.append((current, predicate, obj))
                if isinstance(obj, BNode):
                    stack.append(obj)
        return triples, touched

    subjects = set(graph.subjects())
    groups: list[list] = []
    reached: set = set()
    for subject in sorted((s for s in subjects if not isinstance(s, BNode)), key=str):
        triples, touched = closure(subject)
        reached |= touched
        if triples:
            groups.append(triples)
    # A blank node no named subject reaches still has to be carried somewhere.
    for subject in sorted((s for s in subjects if isinstance(s, BNode)), key=str):
        if subject in reached:
            continue
        triples, touched = closure(subject)
        reached |= touched
        if triples:
            groups.append(triples)

    result: list[Graph] = []
    current = Graph()
    for triples in groups:
        if len(current) and len(current) + len(triples) > max_triples:
            result.append(current)
            current = Graph()
        for triple in triples:
            current.add(triple)
    if len(current):
        result.append(current)
    return result


def load_condition_graph(
    client: Any, graph: "Graph", named_graph: str, *, batch_size: int, timeout: float | None = None,
    stable_blank_nodes_in_graph: bool = False,
) -> int:
    """Install one condition graph in bounded batches, as RO2 installs a template.

    A single request carrying the whole graph has to wait for the ruleset to
    materialise every consequence of it before the store answers, which on a
    reasoned repository can outlast the request budget. Bounded batches keep each
    request inside the budget, and every batch is in place before the caller
    measures anything, so nothing is ever compared against a half-installed
    graph. A transient 5xx, a read timeout or a dropped connection is retried the
    way `Ro1ApiClient.load_file` retries a 5xx, because re-sending triples that
    are already present is harmless under RDF set semantics. `timeout` replaces
    the long default for a caller that only re-sends triples already installed,
    so a stalled request is retried after minutes and not after ten.
    """
    attempts = int(os.environ.get("ARROWMAPPER_VALIDATION_LOAD_RETRIES", "4"))
    sent = 0
    if stable_blank_nodes_in_graph:
        graph = stable_blank_nodes(graph)
    for batch in condition_graph_batches(graph, batch_size):
        payload = batch.serialize(format="turtle")
        if isinstance(payload, str):
            payload = payload.encode("utf-8")
        response = None
        for attempt in range(attempts):
            try:
                response = client.session.post(
                    f"{client.graphdb_url}/repositories/{client.repository}/statements",
                    params={"context": f"<{named_graph}>"},
                    data=payload,
                    headers={"Content-Type": "text/turtle"},
                    timeout=timeout if timeout is not None else max(client.timeout, RO3_GRAPHDB_OPERATION_TIMEOUT),
                )
            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
                if attempt + 1 >= attempts:
                    raise
                time.sleep(min(1.0 * (2**attempt), 8.0))
                continue
            if response.status_code >= 500 and attempt + 1 < attempts:
                time.sleep(min(1.0 * (2**attempt), 8.0))
                continue
            break
        if response.status_code not in (200, 204):
            raise RuntimeError(
                f"condition graph load failed: HTTP {response.status_code} {response.text[:500]}"
            )
        sent += 1
    return sent

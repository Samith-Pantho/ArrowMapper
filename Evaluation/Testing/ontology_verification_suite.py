#!/usr/bin/env python3
"""
Ontology Builder Verification Suite — Fully Automated (Three-Way)
==================================================================
A. STRUCTURE  : TTL (rdflib) ↔ GraphDB (SPARQL) restriction cross-check,
                both directions; every URI verified against PCA RDL core
B. API LAYER  : GET /ontology/named-graphs (graph registered),
                GET /ontology/custom-status (counts match TTL & SPARQL)
C. ISOLATION  : builder restrictions exist ONLY in the custom graph;
                per-graph triple counts recorded

Prerequisites:
    - docker-compose up -d (backend auto-provisions the pca_rdl repository and
      core ontology on startup — see backend/README.md's "GraphDB Initialization")
    - pip install rdflib requests tabulate matplotlib
Run:
    python ontology_verification_suite.py
"""

import json
import os
import sys
from datetime import datetime

import requests
from rdflib import Graph, URIRef, RDF, RDFS, OWL
from tabulate import tabulate

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

# ─── Configuration ───────────────────────────────────────────
TTL_FILE = "Centrifugal_pump_20260721_125134.ttl"
GRAPHDB_URL = "http://localhost:7200"
REPOSITORY = "pca_rdl"                      # PCA RDL repository name
SPARQL_ENDPOINT = f"{GRAPHDB_URL}/repositories/{REPOSITORY}"
BASE_URL = "http://localhost:8000"          # backend API
LOGIN_EMAIL = "admin@admin.com"
LOGIN_PASSWORD = "admin"
OUTPUT_DIR = "ontology_verification_output"

CLASS_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100004064"  # Centrifugal Pump
HAS_QUALITY = "http://rds.posccaesar.org/ontology/lis14/rdl/hasQuality"
PARTICIPANT_IN = "http://rds.posccaesar.org/ontology/lis14/rdl/participantIn"
PRESSURE_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003596"

checks = []  # high-level pass/fail checks across all parts A–C


def record(name, expected, actual, ok):
    checks.append({"check": name, "expected": expected, "actual": actual,
                   "pass": bool(ok)})
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}: expected={expected}, actual={actual}")


def get_auth_headers():
    resp = requests.post(f"{BASE_URL}/api/v1/auth/login",
                         json={"email": LOGIN_EMAIL, "password": LOGIN_PASSWORD})
    resp.raise_for_status()
    return {"Authorization": f"Bearer {resp.json()['access_token']}",
            "Content-Type": "application/json"}


def sparql_select(query: str) -> list:
    """Run a SPARQL SELECT against GraphDB, return list of binding dicts."""
    resp = requests.post(
        SPARQL_ENDPOINT,
        data={"query": query},
        headers={"Accept": "application/sparql-results+json"},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["results"]["bindings"]


def parse_ttl(path: str):
    """Parse the generated TTL → {(onProperty, someValuesFrom), ...} per type."""
    g = Graph()
    g.parse(path, format="turtle")

    expected_qualities = set()
    expected_activities = set()

    for _, _, restriction in g.triples((URIRef(CLASS_URI), RDFS.subClassOf, None)):
        if (restriction, RDF.type, OWL.Restriction) not in g:
            continue
        on_prop = g.value(restriction, OWL.onProperty)
        target = g.value(restriction, OWL.someValuesFrom)
        if on_prop is None or target is None:
            continue
        if str(on_prop) == HAS_QUALITY:
            expected_qualities.add(str(target))
        elif str(on_prop) == PARTICIPANT_IN:
            expected_activities.add(str(target))

    return expected_qualities, expected_activities


def query_graphdb_restrictions():
    """Query GraphDB for all stored restrictions of the Centrifugal Pump class."""
    query = f"""
    PREFIX owl:  <http://www.w3.org/2002/07/owl#>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    SELECT ?onProperty ?target ?g
    WHERE {{
        GRAPH ?g {{
            <{CLASS_URI}> rdfs:subClassOf ?r .
            ?r a owl:Restriction ;
               owl:onProperty ?onProperty ;
               owl:someValuesFrom ?target .
        }}
    }}
    """
    stored_qualities = set()
    stored_activities = set()
    graphs = set()
    for b in sparql_select(query):
        prop = b["onProperty"]["value"]
        target = b["target"]["value"]
        graphs.add(b["g"]["value"])
        if prop == HAS_QUALITY:
            stored_qualities.add(target)
        elif prop == PARTICIPANT_IN:
            stored_activities.add(target)
    return stored_qualities, stored_activities, graphs


def get_labels(uris: set) -> dict:
    """Fetch rdfs:label for a set of URIs from GraphDB (for readable reports)."""
    if not uris:
        return {}
    values = " ".join(f"<{u}>" for u in uris)
    query = f"""
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    SELECT ?uri ?label
    WHERE {{ VALUES ?uri {{ {values} }} ?uri rdfs:label ?label }}
    """
    labels = {}
    for b in sparql_select(query):
        labels[b["uri"]["value"]] = b["label"]["value"]
    return labels


def verify_uris_in_core(uris: set) -> dict:
    """Check every URI is defined in the PCA RDL core (any triple as subject)."""
    if not uris:
        return {}
    values = " ".join(f"<{u}>" for u in uris)
    query = f"""
    SELECT ?uri (COUNT(?p) AS ?cnt)
    WHERE {{ VALUES ?uri {{ {values} }} ?uri ?p ?o }}
    GROUP BY ?uri
    """
    found = {b["uri"]["value"]: int(b["cnt"]["value"]) > 0 for b in sparql_select(query)}
    return {u: found.get(u, False) for u in uris}


def generate_diagrams(rows, summary, output_dir):
    """Generate all suite diagrams programmatically."""
    if not HAS_MATPLOTLIB:
        print("  Skipping diagrams (matplotlib not installed)")
        return []
    os.makedirs(output_dir, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    paths = []

    # Diagram 1: THREE-WAY counts — TTL vs GraphDB (SPARQL) vs API
    fig, ax = plt.subplots(figsize=(9, 5))
    cats = ["Qualities\n(lis:hasQuality)", "Activities\n(lis:participantIn)"]
    ttl_vals = [summary["expected_qualities"], summary["expected_activities"]]
    gdb_vals = [summary["stored_qualities"], summary["stored_activities"]]
    api_vals = [summary["api_qualities"], summary["api_activities"]]
    x = range(len(cats))
    b1 = ax.bar([i - 0.25 for i in x], ttl_vals, width=0.25,
                color="#3498db", label="TTL (rdflib ground truth)")
    b2 = ax.bar(x, gdb_vals, width=0.25,
                color="#2ecc71", label="GraphDB (direct SPARQL)")
    b3 = ax.bar([i + 0.25 for i in x], api_vals, width=0.25,
                color="#e67e22", label="Backend API (/ontology/custom-status)")
    for bars in (b1, b2, b3):
        for bar in bars:
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
                    str(int(bar.get_height())), ha="center", fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels(cats, fontsize=11)
    ax.set_ylabel("Restriction Count")
    ax.set_title("Three-Way Consistency — TTL vs GraphDB vs Backend API",
                 fontsize=13, fontweight="bold")
    ax.legend()
    p = os.path.join(output_dir, f"three_way_counts.png")
    fig.savefig(p, dpi=300, bbox_inches="tight"); plt.close(fig)
    paths.append(p); print(f"  Saved: {p}")

    # Diagram 2: Named graph isolation — triples per graph (log scale)
    fig, ax = plt.subplots(figsize=(10, 5))
    counts = summary["graph_triple_counts"]
    custom = summary["custom_graph"]
    items = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)
    labels = [(u.rstrip("/").rsplit("/", 1)[-1] or u)[:40]
              + ("  [CUSTOM]" if u == custom else "") for u, _ in items]
    values = [v for _, v in items]
    colors = ["#e67e22" if u == custom else "#3498db" for u, _ in items]
    bars = ax.barh(labels, values, color=colors)
    ax.set_xscale("log")  # core graphs are orders of magnitude larger
    ax.set_xlabel("Triple Count (log scale)")
    ax.set_title("Named Graph Isolation — Triples per Graph in GraphDB",
                 fontsize=13, fontweight="bold")
    for bar, v in zip(bars, values):
        ax.text(v, bar.get_y() + bar.get_height()/2, f" {v:,}",
                va="center", fontsize=9, fontweight="bold")
    ax.invert_yaxis()
    plt.tight_layout()
    p = os.path.join(output_dir, f"graph_isolation_triples.png")
    fig.savefig(p, dpi=300, bbox_inches="tight"); plt.close(fig)
    paths.append(p); print(f"  Saved: {p}")

    # Diagram 3: All suite checks pass/fail overview
    fig, ax = plt.subplots(figsize=(9, 0.6 * len(checks) + 2))
    names = [c["check"] for c in checks]
    passes = [c["pass"] for c in checks]
    colors = ["#2ecc71" if p_ else "#e74c3c" for p_ in passes]
    bars = ax.barh(names, [1] * len(names), color=colors,
                   edgecolor="white", linewidth=2)
    for bar, p_ in zip(bars, passes):
        ax.text(0.5, bar.get_y() + bar.get_height()/2,
                "PASS" if p_ else "FAIL", ha="center", va="center",
                fontweight="bold", color="white", fontsize=11)
    ax.set_xlim(0, 1); ax.set_xticks([])
    n_pass = sum(1 for c in checks if c["pass"])
    ax.set_title(f"Verification Suite — {n_pass}/{len(checks)} Checks Passed",
                 fontsize=13, fontweight="bold")
    ax.invert_yaxis()
    plt.tight_layout()
    p = os.path.join(output_dir, f"suite_checks.png")
    fig.savefig(p, dpi=300, bbox_inches="tight"); plt.close(fig)
    paths.append(p); print(f"  Saved: {p}")

    return paths


def generate_markdown_report(summary, rows, checks, path):
    lines = [
        "# Ontology Builder Verification Suite — Results",
        "",
        f"**Class:** {summary['class_label']} (`{summary['class_uri']}`)",
        f"**TTL file:** `{summary['ttl_file']}`",
        f"**Custom named graph:** `{summary['custom_graph']}`",
        "",
        f"**Result: {summary['checks_passed']}/{summary['checks_total']} suite checks passed**",
        f"**Restrictions fully verified: {summary['fully_verified']}/{summary['total_restrictions']} "
        f"({summary['verification_rate']})**",
        "",
        "## Three-way counts (TTL vs GraphDB vs API)",
        "",
        "| Metric | TTL (rdflib) | GraphDB (SPARQL) | Backend API |",
        "|--------|--------------|-------------------|-------------|",
        f"| Qualities | {summary['expected_qualities']} | {summary['stored_qualities']} | {summary['api_qualities']} |",
        f"| Activities | {summary['expected_activities']} | {summary['stored_activities']} | {summary['api_activities']} |",
        "",
        "## Suite checks",
        "",
        "| Check | Expected | Actual | Result |",
        "|-------|----------|--------|--------|",
    ]
    for c in checks:
        result = "PASS" if c["pass"] else "**FAIL**"
        lines.append(f"| {c['check']} | {c['expected']} | {c['actual']} | {result} |")

    lines += [
        "",
        "## Per-restriction cross-check",
        "",
        "| Label | Type | OWL Predicate | TTL↔GraphDB | In PCA Core | PCA ID |",
        "|-------|------|----------------|--------------|--------------|--------|",
    ]
    for r in rows:
        core = "✓" if r["in_pca_core"] else "✗"
        lines.append(
            f"| {r['label']} | {r['type']} | {r['predicate']} | {r['status']} | {core} | "
            f"{r['uri'].rsplit('/', 1)[-1]} |"
        )

    lines += ["", "## Named graph triple counts", "", "| Graph | Triples |", "|-------|---------|"]
    for g_uri, cnt in summary.get("graph_triple_counts", {}).items():
        marker = " (custom)" if g_uri == summary["custom_graph"] else ""
        lines.append(f"| {g_uri}{marker} | {cnt:,} |")

    failed_checks = [c for c in checks if not c["pass"]]
    if failed_checks:
        lines += ["", "## Failures", ""]
        for c in failed_checks:
            lines.append(f"- **{c['check']}**: expected {c['expected']}, got {c['actual']}")

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"  Markdown report saved: {path}")


def check_graphdb_ready():
    """Fail fast with a clear message if GraphDB is unreachable or the target
    repository doesn't exist yet, instead of crashing deep inside a SPARQL
    query with a raw 404 traceback."""
    try:
        resp = requests.get(f"{GRAPHDB_URL}/rest/repositories", timeout=10)
        resp.raise_for_status()
        repos = [r.get("id") for r in resp.json()]
    except requests.RequestException as e:
        print(f"\n[ERROR] Could not reach GraphDB at {GRAPHDB_URL}: {e}")
        print("        Is the graphdb container running (docker compose ps)?")
        sys.exit(1)

    if REPOSITORY not in repos:
        print(f"\n[ERROR] GraphDB repository '{REPOSITORY}' not found.")
        print(f"        Available repositories: {repos if repos else '(none — GraphDB has no repositories provisioned)'}")
        print(f"        Create/restore the '{REPOSITORY}' repository in GraphDB and upload the PCA RDL ontology "
              f"before running this suite.")
        sys.exit(1)

    print(f"  GraphDB reachable at {GRAPHDB_URL} — repository '{REPOSITORY}' found.")


def main():
    print("=" * 70)
    print("Ontology Builder Verification Suite — Centrifugal Pump (Three-Way)")
    print(f"TTL: {TTL_FILE}")
    print(f"GraphDB: {SPARQL_ENDPOINT}")
    print(f"Backend: {BASE_URL}")
    print("=" * 70)

    check_graphdb_ready()

    headers = get_auth_headers()

    # ── A1. Parse TTL (ground truth) ─────────────────────────────────
    print("\n[1/6] Parsing TTL file (rdflib ground truth)...")
    exp_q, exp_a = parse_ttl(TTL_FILE)
    print(f"  Expected: {len(exp_q)} quality restrictions, {len(exp_a)} activity restrictions")

    # ── A2. Query GraphDB directly (storage truth) ───────────────────
    print("\n[2/6] Querying GraphDB via SPARQL for stored restrictions...")
    sto_q, sto_a, graphs = query_graphdb_restrictions()
    print(f"  Stored:   {len(sto_q)} quality restrictions, {len(sto_a)} activity restrictions")
    print(f"  Named graph(s): {', '.join(graphs) if graphs else 'NONE FOUND'}")
    record("Restrictions stored in exactly one graph", 1, len(graphs), len(graphs) == 1)
    custom_graph = sorted(graphs)[0] if graphs else None

    # ── A3. Per-restriction cross-check + URI core verification ──────
    print("\n[3/6] Cross-checking TTL ↔ GraphDB and verifying URIs in PCA core...")
    all_uris = exp_q | exp_a | sto_q | sto_a | {CLASS_URI}
    labels = get_labels(all_uris)
    in_core = verify_uris_in_core(all_uris)

    rows = []
    for uri in sorted(exp_q | sto_q):
        status = ("OK" if uri in exp_q and uri in sto_q
                  else "MISSING_IN_GRAPHDB" if uri in exp_q
                  else "EXTRA_IN_GRAPHDB")
        rows.append({"uri": uri, "label": labels.get(uri, "?"), "type": "Quality",
                     "predicate": "lis:hasQuality", "status": status,
                     "in_pca_core": in_core.get(uri, False)})
    for uri in sorted(exp_a | sto_a):
        status = ("OK" if uri in exp_a and uri in sto_a
                  else "MISSING_IN_GRAPHDB" if uri in exp_a
                  else "EXTRA_IN_GRAPHDB")
        rows.append({"uri": uri, "label": labels.get(uri, "?"), "type": "Activity",
                     "predicate": "lis:participantIn", "status": status,
                     "in_pca_core": in_core.get(uri, False)})

    table = [[r["label"], r["type"], r["predicate"],
              r["status"], "✓" if r["in_pca_core"] else "✗",
              r["uri"].rsplit("/", 1)[-1]] for r in rows]
    print("\n" + tabulate(table, headers=[
        "Label", "Type", "OWL Predicate", "TTL↔GraphDB", "In PCA Core", "PCA ID"
    ], tablefmt="grid"))

    ok = sum(1 for r in rows if r["status"] == "OK" and r["in_pca_core"])
    record("All TTL restrictions stored in GraphDB", len(exp_q | exp_a),
           sum(1 for r in rows if r["status"] == "OK"),
           all(r["status"] == "OK" for r in rows))
    record("All URIs exist in PCA RDL core", len(rows),
           sum(1 for r in rows if r["in_pca_core"]),
           all(r["in_pca_core"] for r in rows))

    # ── B. API layer: named-graphs listing + custom-status counts ────
    print("\n[4/6] Backend API cross-check (named-graphs + custom-status)...")
    api_q = api_a = -1
    try:
        resp = requests.get(f"{BASE_URL}/api/v1/ontology/named-graphs", headers=headers)
        resp.raise_for_status()
        api_graphs = resp.json().get("named_graphs", [])
        listed = custom_graph is not None and any(
            g.get("named_graph") == custom_graph for g in api_graphs)
        record("Custom graph listed by API", True, listed, listed)

        if custom_graph:
            resp = requests.get(f"{BASE_URL}/api/v1/ontology/custom-status",
                                params={"named_graph": custom_graph}, headers=headers)
            resp.raise_for_status()
            status = resp.json()
            api_q = status.get("qualities_count", -1)
            api_a = status.get("activities_count", -1)
            record("API quality count matches TTL & SPARQL",
                   f"{len(exp_q)}/{len(sto_q)}", api_q,
                   api_q == len(exp_q) == len(sto_q))
            record("API activity count matches TTL & SPARQL",
                   f"{len(exp_a)}/{len(sto_a)}", api_a,
                   api_a == len(exp_a) == len(sto_a))
    except Exception as e:
        print(f"  [ERROR] API layer cross-check failed: {e}")
        record("Backend API cross-check completed without error", "no exception", str(e), False)

    # ── C. Isolation: no leakage + per-graph triple counts ───────────
    print("\n[5/6] Isolation checks (SPARQL)...")
    graph_counts = {}
    try:
        if custom_graph:
            leak_rows = sparql_select(f"""
                PREFIX owl:  <http://www.w3.org/2002/07/owl#>
                PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
                SELECT ?g (COUNT(?r) AS ?cnt) WHERE {{
                    GRAPH ?g {{
                        <{CLASS_URI}> rdfs:subClassOf ?r .
                        ?r a owl:Restriction ;
                           owl:onProperty <{HAS_QUALITY}> ;
                           owl:someValuesFrom <{PRESSURE_URI}> .
                    }}
                    FILTER(?g != <{custom_graph}>)
                }} GROUP BY ?g""")
            leaks = sum(int(b["cnt"]["value"]) for b in leak_rows)
            record("No restriction leakage into core graphs", 0, leaks, leaks == 0)

        count_rows = sparql_select("""
            SELECT ?g (COUNT(?s) AS ?triples)
            WHERE { GRAPH ?g { ?s ?p ?o } }
            GROUP BY ?g ORDER BY DESC(?triples)""")
        graph_counts = {b["g"]["value"]: int(b["triples"]["value"]) for b in count_rows}
        for g_uri, cnt in graph_counts.items():
            marker = " ← CUSTOM" if g_uri == custom_graph else ""
            print(f"    {cnt:>10,}  {g_uri}{marker}")
        if custom_graph:
            expected_min = (len(exp_q) + len(exp_a)) * 4  # 4 triples per restriction
            actual = graph_counts.get(custom_graph, 0)
            record("Custom graph triple count plausible",
                   f">={expected_min}", actual, actual >= expected_min)
    except Exception as e:
        print(f"  [ERROR] Isolation checks failed: {e}")
        record("Isolation checks completed without error", "no exception", str(e), False)

    # ── Summary + outputs ────────────────────────────────────────────
    passed = sum(1 for c in checks if c["pass"])
    summary = {
        "timestamp": datetime.now().isoformat(),
        "ttl_file": TTL_FILE,
        "class_uri": CLASS_URI,
        "class_label": labels.get(CLASS_URI, "Centrifugal Pump"),
        "custom_graph": custom_graph,
        "expected_qualities": len(exp_q), "stored_qualities": len(sto_q),
        "expected_activities": len(exp_a), "stored_activities": len(sto_a),
        "api_qualities": api_q, "api_activities": api_a,
        "total_restrictions": len(rows),
        "fully_verified": ok,
        "missing_in_graphdb": sum(1 for r in rows if r["status"] == "MISSING_IN_GRAPHDB"),
        "extra_in_graphdb": sum(1 for r in rows if r["status"] == "EXTRA_IN_GRAPHDB"),
        "uris_not_in_core": sum(1 for r in rows if not r["in_pca_core"]),
        "verification_rate": f"{ok/len(rows)*100:.0f}%" if rows else "N/A",
        "graph_triple_counts": graph_counts,
        "checks": checks,
        "checks_passed": passed,
        "checks_total": len(checks),
        "rows": rows,
    }

    print("\n" + tabulate(
        [[c["check"], c["expected"], c["actual"], "✓" if c["pass"] else "✗"]
         for c in checks],
        headers=["Suite Check", "Expected", "Actual", "Pass"], tablefmt="grid"))

    print(f"\n{'=' * 70}")
    print("SUMMARY")
    print(f"{'=' * 70}")
    print(f"  Class:               {summary['class_label']} ({CLASS_URI})")
    print(f"  Qualities:           TTL={len(exp_q)} / SPARQL={len(sto_q)} / API={api_q}")
    print(f"  Activities:          TTL={len(exp_a)} / SPARQL={len(sto_a)} / API={api_a}")
    print(f"  Restrictions OK:     {ok}/{len(rows)} ({summary['verification_rate']})")
    print(f"  Suite checks:        {passed}/{len(checks)} passed")

    print("\n[6/6] Writing outputs and generating diagrams...")
    try:
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        report_path = os.path.join(OUTPUT_DIR, "ontology_verification_report.json")
        diagram_paths = generate_diagrams(rows, summary, OUTPUT_DIR)
        summary["diagrams_generated"] = diagram_paths
        with open(report_path, "w") as f:
            json.dump(summary, f, indent=2)
        print(f"  Report saved: {report_path}")
        generate_markdown_report(
            summary, rows, checks,
            path=os.path.join(OUTPUT_DIR, "ontology_verification_report.md"),
        )
    except Exception as e:
        print(f"  [ERROR] Writing outputs/diagrams failed: {e}")

    all_ok = passed == len(checks) and ok == len(rows) and len(rows) > 0
    print(f"\nRESULT: {'PASS — all checks verified' if all_ok else 'FAIL — see report'}")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
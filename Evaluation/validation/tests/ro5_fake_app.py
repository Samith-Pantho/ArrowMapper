"""An in-memory stand-in for the parts of ArrowMapper RO5 calls.

It re-implements, line for line in behaviour, the persistence of a version
(``_insert_versioned_ontology_data``), the comparison data endpoint, the CSV
comparison export (``get_comparison_export``) and the JSON export
(``build_export_json``), so the RO5 pipeline can be exercised offline against the
registered quirks: custom rows stored under the ``-`` sentinel, rows with no
internal name left unmapped, silent dropping of mismatched items and an empty
body when nothing survives.
"""

from __future__ import annotations

import copy
import csv
import io
import itertools
import json
from typing import Any, Mapping, Sequence


class FakeApp:
    def __init__(self, companies: Mapping[str, Mapping[str, str]]) -> None:
        self.companies = {name: dict(record) for name, record in companies.items()}
        self.by_id = {record["company_id"]: name for name, record in companies.items()}
        self.versions: dict[str, dict[str, Any]] = {}
        self.documents: dict[str, dict[str, Any]] = {}
        self.counter = itertools.count(1)
        self.calls = {"data": 0, "export": 0}

    # ----- documents ---------------------------------------------------------------

    def create_document(self, company: str, name: str) -> str:
        document_id = f"doc-{next(self.counter):05d}-0000-0000-0000-000000000000"[:36]
        self.documents[document_id] = {"company": company, "name": name, "status": "active", "versions": []}
        return document_id

    def save(self, document_id: str, content: Mapping[str, Any]) -> dict[str, Any]:
        document = self.documents[document_id]
        number = len(document["versions"]) + 1
        history_id = f"ver-{next(self.counter):05d}-0000-0000-0000-000000000000"[:36]
        classes: dict[str, Any] = {}
        for section in content.get("sections", []):
            pca_class = section.get("pcaClass") or {}
            class_uri = pca_class.get("classUri")
            if not class_uri:
                continue
            qualities, activities = [], []
            for q in section.get("qualities", []):
                uri = (q.get("pcaUri") or "").strip() or None
                name = (q.get("pcaName") or "").strip()
                row = {
                    "name": "-" if not uri else (name or uri), "uri": uri,
                    "unit": q.get("uomSymbol") or q.get("uom") or None, "mapping": None,
                }
                internal = (q.get("internalName") or "").strip()
                if internal:
                    row["mapping"] = {"name": internal, "uri": q.get("internalUri") or None,
                                      "data_type": q.get("dataType") or None, "unit": q.get("internalUnit") or None}
                qualities.append(row)
            for a in section.get("activities", []):
                uri = (a.get("pcaUri") or "").strip() or None
                name = (a.get("pcaName") or "").strip()
                row = {"name": "-" if not uri else (name or uri), "uri": uri, "mapping": None}
                internal = (a.get("internalName") or "").strip()
                if internal:
                    row["mapping"] = {"name": internal, "uri": a.get("internalUri") or None,
                                      "return_type": a.get("returnType") or None}
                activities.append(row)
            classes[class_uri] = {"label": pca_class.get("classLabel") or class_uri, "qualities": qualities,
                                  "activities": activities}
        record = {
            "id": history_id, "document_id": document_id, "company": document["company"],
            "version": f"{number}.0", "ontology_version": "pca-1", "classes": classes,
            "previous": document["versions"][-1] if document["versions"] else None,
        }
        self.versions[history_id] = record
        document["versions"].append(history_id)
        return {"status_code": 200, "body": {"document_history_id": history_id, "version": record["version"],
                                              "validation_status": "pass"}}

    def archive(self, document_id: str) -> dict[str, Any]:
        self.documents[document_id]["status"] = "archived"
        return {"status_code": 200, "body": {}}

    def get_version(self, history_id: str) -> dict[str, Any]:
        record = self.versions[history_id]
        user = self.companies[record["company"]]
        return {"status_code": 200, "body": {
            "ontology_version": record["ontology_version"], "version": record["version"],
            "previous_history_id": record["previous"], "author_name": user["full_name"] or user["email"],
        }}

    def list_versions(self, document_id: str) -> dict[str, Any]:
        document = self.documents[document_id]
        return {"status_code": 200, "body": {"versions": [
            {"document_history_id": vid, "version": self.versions[vid]["version"],
             "previous_history_id": self.versions[vid]["previous"],
             "ontology_version": self.versions[vid]["ontology_version"]}
            for vid in reversed(document["versions"])
        ]}}

    # ----- comparison ----------------------------------------------------------------

    def version_class_data(self, version_id: str, class_uri: str) -> dict[str, Any]:
        self.calls["data"] += 1
        record = self.versions.get(version_id)
        if not record or class_uri not in record["classes"]:
            return {"qualities": [], "activities": [], "found": False}
        info = record["classes"][class_uri]
        return {
            "qualities": [
                {"pca_name": q["name"], "pca_uri": q["uri"] or "-",
                 "internal_name": q["mapping"]["name"] if q["mapping"] else None,
                 "internal_uri": q["mapping"]["uri"] if q["mapping"] else None,
                 "data_type": q["mapping"]["data_type"] if q["mapping"] else None,
                 "internal_unit": q["mapping"]["unit"] if q["mapping"] else None}
                for q in info["qualities"] if q["uri"]
            ],
            "activities": [
                {"pca_name": a["name"], "pca_uri": a["uri"] or "-",
                 "internal_name": a["mapping"]["name"] if a["mapping"] else None,
                 "internal_uri": a["mapping"]["uri"] if a["mapping"] else None,
                 "return_type": a["mapping"]["return_type"] if a["mapping"] else None}
                for a in info["activities"] if a["uri"]
            ],
            "found": True,
        }

    def class_versions(self, class_uri: str, company_id: str) -> list[dict[str, Any]]:
        company = self.by_id[company_id]
        return [
            {"version_id": record["id"], "doc_id": record["document_id"], "version": record["version"]}
            for record in self.versions.values()
            if record["company"] == company and class_uri in record["classes"]
        ]

    def comparison_export(self, items: Sequence[Mapping[str, str]]) -> dict[str, Any]:
        self.calls["export"] += 1
        classes: dict[str, Any] = {}
        for item in items:
            record = self.versions.get(item.get("version_id", ""))
            if not record or item["class_uri"] not in record["classes"]:
                continue
            if item.get("company_id") and self.companies[record["company"]]["company_id"] != item["company_id"]:
                continue
            if item.get("document_id") and record["document_id"] != item["document_id"]:
                continue
            info = record["classes"][item["class_uri"]]
            entry = classes.setdefault(item["class_uri"], {"label": info["label"], "companies": []})
            entry["companies"].append({
                "name": record["company"],
                "qualities": {q["uri"]: q for q in sorted(info["qualities"], key=lambda r: r["name"]) if q["uri"]},
                "activities": {a["uri"]: a for a in sorted(info["activities"], key=lambda r: r["name"]) if a["uri"]},
            })
        rows: list[list[str]] = []
        for entry in classes.values():
            rows.append([f"Class: {entry['label']}"])
            rows.extend(self._section(entry["companies"], "qualities", "Quality Properties", ["Data Type", "Unit"],
                                      lambda m: [m["data_type"] or "", m["unit"] or ""]))
            rows.extend(self._section(entry["companies"], "activities", "Activities", ["Return Type"],
                                      lambda m: [m["return_type"] or ""]))
            rows.append([])
        if not rows:
            return {"status_code": 200, "text": "", "bytes": b""}
        width = max(len(r) for r in rows)
        out = io.StringIO()
        writer = csv.writer(out)
        for row in rows:
            writer.writerow(row + [""] * (width - len(row)))
        text = out.getvalue()
        return {"status_code": 200, "text": text, "bytes": text.encode("utf-8")}

    @staticmethod
    def _section(companies, section, title, extra_headers, extra_fields):
        props, seen = [], set()
        for company in companies:
            for uri, row in company[section].items():
                if uri not in seen:
                    seen.add(uri)
                    props.append((uri, row["name"]))
        if not props:
            return []
        out = [[title]]
        header = ["PCA Name", "PCA URI"]
        for company in companies:
            header += [f"{company['name']} - Internal Name", f"{company['name']} - Internal URI"]
            header += [f"{company['name']} - {h}" for h in extra_headers]
        out.append(header)
        for uri, name in props:
            row = [name, uri]
            for company in companies:
                match = company[section].get(uri)
                if match is None:
                    row += ["N/A", "N/A"] + ["N/A"] * len(extra_headers)
                    continue
                mapping = match["mapping"]
                row += [mapping["name"] if mapping else "", mapping["uri"] or "" if mapping else ""]
                row += extra_fields(mapping) if mapping else [""] * len(extra_headers)
            out.append(row)
        return out

    # ----- JSON export -----------------------------------------------------------------

    def export_json(self, document_id: str, history_id: str | None = None) -> dict[str, Any]:
        document = self.documents[document_id]
        version_id = history_id or document["versions"][-1]
        if version_id not in self.versions:      # addressed by version number
            version_id = next(vid for vid in document["versions"] if self.versions[vid]["version"] == version_id)
        record = self.versions[version_id]
        ontology = []
        for class_uri, info in record["classes"].items():
            qualities = []
            for q in info["qualities"]:
                entry = {"pca_rdl_quality_name": q["name"], "pca_rdl_quality_uri": q["uri"],
                         "data_type": q["mapping"]["data_type"] if q["mapping"] else None, "unit": q["unit"]}
                if q["uri"] is None and q["mapping"]:
                    entry["custom_mapped_data"] = {
                        "company_mapping_quality_name": q["mapping"]["name"],
                        "company_mapping_quality_uri": q["mapping"]["uri"],
                        "company_mapping_quality_data_type": q["mapping"]["data_type"],
                    }
                qualities.append(entry)
            potentials = []
            for a in info["activities"]:
                entry = {"pca_rdl_function_name": a["name"], "pca_rdl_function_uri": a["uri"],
                         "return_type": a["mapping"]["return_type"] if a["mapping"] else None}
                if a["uri"] is None and a["mapping"]:
                    entry["custom_mapped_data"] = {
                        "company_mapping_potential_name": a["mapping"]["name"],
                        "company_mapping_potential_uri": a["mapping"]["uri"],
                        "company_mapping_potential_return_type": a["mapping"]["return_type"],
                    }
                potentials.append(entry)
            ontology.append({"PCA_RDL_Class": info["label"], "PCA_RDL_Class_URI": class_uri,
                             "Mapped_Data": {"Quality": qualities, "Potential": potentials}})
        previous = self.versions[record["previous"]]["version"] if record["previous"] else None
        user = self.companies[record["company"]]
        payload = {
            "Title": document["name"], "Version": record["version"], "Ontologydata": ontology,
            "Metadata": {"created_by": user["full_name"] or user["email"], "created_date": "2026-10-06T00:00:00",
                         "ontology_version": record["ontology_version"], "previous_version": previous},
        }
        return payload


class FakeClient:
    """The slice of ``Ro5ApiClient`` that the RO5 studies use, backed by a ``FakeApp``."""

    def __init__(self, app: FakeApp, company: str = "Company A") -> None:
        self.app = app
        self.company = company

    def version_class_data(self, version_id: str, class_uri: str) -> dict[str, Any]:
        return {"status_code": 200, "body": self.app.version_class_data(version_id, class_uri)}

    def class_versions(self, class_uri: str, company_id: str) -> dict[str, Any]:
        return {"status_code": 200, "body": self.app.class_versions(class_uri, company_id)}

    def comparison_export(self, items: Sequence[Mapping[str, str]]) -> dict[str, Any]:
        return self.app.comparison_export(items)

    def export_raw(self, document_id: str, version_id: str | None = None) -> dict[str, Any]:
        text = json.dumps(self.app.export_json(document_id, version_id), separators=(",", ":"), ensure_ascii=False)
        return {"status_code": 200, "text": text, "bytes": text.encode("utf-8")}

    def observe_save(self, document_id: str, content: Mapping[str, Any], **_: Any) -> dict[str, Any]:
        return self.app.save(document_id, copy.deepcopy(dict(content)))

    def observe_version(self, document_id: str, history_id: str) -> dict[str, Any]:
        return self.app.get_version(history_id)

    def observe_versions(self, document_id: str) -> dict[str, Any]:
        return self.app.list_versions(document_id)

    def archive_document(self, document_id: str) -> dict[str, Any]:
        return self.app.archive(document_id)

    def create_document(self, name: str) -> dict[str, Any]:
        return {"document_id": self.app.create_document(self.company, name)}

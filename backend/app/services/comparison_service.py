import io
import csv
from sqlalchemy.orm import Session
from typing import Dict, List

from app.models.models import (
    CompanyMappingQuality, CompanyMappingPotential,
    PCArdlQuality, PCArdlPotential, PCArdlOntology, Company, DocumentHistory,
)


class ComparisonService:

    @classmethod
    def get_comparison_export(cls, db: Session, items: List[Dict[str, str]]) -> str:
        """Generate a CSV grouped by PCA RDL class and matched by PCA property URI
        across companies — mirroring the Cross-Company Comparison screen's
        Quality Properties / Activities tables, one company-pair of columns per
        selected (company, document version) for that class.

        Every row in the output is padded to the same column count. Spreadsheet
        apps guess the delimiter/column layout from the first row or two, and a
        file that starts with short 1-2 cell title rows followed by much wider
        data rows is commonly misread as a single unstructured text column."""
        rows: List[List[str]] = []

        # Group items by class_uri, resolving each to its company/version data,
        # in the order supplied (the frontend sends the caller's own company
        # first, then each comparison slot's company).
        classes: Dict[str, dict] = {}
        for item in items:
            version_id = item.get("version_id")
            class_uri = item.get("class_uri")
            company_id = item.get("company_id")
            document_id = item.get("document_id")
            if not version_id or not class_uri:
                continue

            history = db.query(DocumentHistory).filter(
                DocumentHistory.document_history_id == version_id
            ).first()
            if not history:
                continue
            if company_id and history.company_id != company_id:
                continue
            if document_id and history.document_id != document_id:
                continue

            ontology = db.query(PCArdlOntology).filter(
                PCArdlOntology.document_history_id == version_id,
                PCArdlOntology.pca_rdl_class_uri == class_uri,
            ).first()
            if not ontology:
                continue

            company = db.query(Company).filter(Company.company_id == history.company_id).first()
            company_name = company.company_name if company else history.company_id

            quality_rows = (
                db.query(PCArdlQuality, CompanyMappingQuality)
                .outerjoin(
                    CompanyMappingQuality,
                    (CompanyMappingQuality.pca_rdl_quality_id == PCArdlQuality.pca_rdl_quality_id)
                    & (CompanyMappingQuality.company_id == history.company_id),
                )
                .filter(PCArdlQuality.pca_rdl_id == ontology.pca_rdl_id)
                .order_by(PCArdlQuality.pca_rdl_quality_name)
                .all()
            )
            potential_rows = (
                db.query(PCArdlPotential, CompanyMappingPotential)
                .outerjoin(
                    CompanyMappingPotential,
                    (CompanyMappingPotential.pca_rdl_potential_id == PCArdlPotential.pca_rdl_potential_id)
                    & (CompanyMappingPotential.company_id == history.company_id),
                )
                .filter(PCArdlPotential.pca_rdl_id == ontology.pca_rdl_id)
                .order_by(PCArdlPotential.pca_rdl_potential_name)
                .all()
            )

            entry = classes.setdefault(class_uri, {"class_label": ontology.pca_rdl_class, "companies": []})
            entry["companies"].append({
                "company_name": company_name,
                "qualities": {q.pca_rdl_quality_uri: (q, m) for q, m in quality_rows if q.pca_rdl_quality_uri},
                "activities": {p.pca_rdl_potential_uri: (p, m) for p, m in potential_rows if p.pca_rdl_potential_uri},
            })

        for entry in classes.values():
            companies = entry["companies"]
            if not companies:
                continue

            rows.append([f"Class: {entry['class_label']}"])

            rows.extend(cls._build_property_section(
                companies, section="qualities", title="Quality Properties",
                extra_headers=["Data Type", "Unit"],
                extra_fields=lambda m: [
                    m.company_mapping_quality_data_type if m else "",
                    m.company_mapping_quality_unit_type if m else "",
                ],
                name_field=lambda m: m.company_mapping_quality_name if m else "",
                uri_field=lambda m: m.company_mapping_quality_uri if m else "",
            ))
            rows.extend(cls._build_property_section(
                companies, section="activities", title="Activities",
                extra_headers=["Return Type"],
                extra_fields=lambda m: [m.company_mapping_potential_return_type if m else ""],
                name_field=lambda m: m.company_mapping_potential_name if m else "",
                uri_field=lambda m: m.company_mapping_potential_uri if m else "",
            ))

            rows.append([])  # blank separator row between classes

        if not rows:
            return ""

        width = max(len(r) for r in rows)
        output = io.StringIO()
        writer = csv.writer(output)
        for row in rows:
            writer.writerow(row + [""] * (width - len(row)))

        return output.getvalue()

    @staticmethod
    def _build_property_section(companies, section, title, extra_headers, extra_fields, name_field, uri_field) -> List[List[str]]:
        # Union of PCA property URIs across all companies for this class, in
        # first-seen order, so every company's row set lines up by property.
        pca_props = []
        seen = set()
        for c in companies:
            for uri, (pca, _mapping) in c[section].items():
                if uri not in seen:
                    seen.add(uri)
                    pca_name = pca.pca_rdl_quality_name if section == "qualities" else pca.pca_rdl_potential_name
                    pca_props.append((uri, pca_name))

        if not pca_props:
            return []

        section_rows: List[List[str]] = [[title]]

        header = ["PCA Name", "PCA URI"]
        for c in companies:
            header += [f"{c['company_name']} - Internal Name", f"{c['company_name']} - Internal URI"]
            header += [f"{c['company_name']} - {h}" for h in extra_headers]
        section_rows.append(header)

        for uri, name in pca_props:
            row = [name, uri]
            for c in companies:
                match = c[section].get(uri)
                if match is None:
                    row += ["N/A", "N/A"] + ["N/A"] * len(extra_headers)
                    continue
                _pca, mapping = match
                row += [name_field(mapping), uri_field(mapping)] + extra_fields(mapping)
            section_rows.append(row)

        return section_rows

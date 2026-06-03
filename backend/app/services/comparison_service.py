import io
import csv
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List, Dict, Any

from app.models.models import (
    CompanyMappingQuality, CompanyMappingPotential,
    PCArdlQuality, PCArdlPotential, PCArdlOntology, Company
)


class ComparisonService:

    @classmethod
    def compare_companies(cls, db: Session, company_ids: List[str], mapping_type: str = "quality") -> Dict[str, Any]:
        """Compare ontology mappings across multiple companies grouped by PCA RDL class."""
        companies = db.query(Company).filter(Company.company_id.in_(company_ids)).all()
        company_map = {c.company_id: c.company_name for c in companies}

        # property_key -> {pca_property, pca_uri, pca_rdl_class, property_type, companies: {cid -> mapping}}
        props: Dict[str, Dict[str, Any]] = {}

        if mapping_type in ("quality", "both"):
            rows = (
                db.query(CompanyMappingQuality, PCArdlQuality, PCArdlOntology)
                .join(PCArdlQuality, CompanyMappingQuality.pca_rdl_quality_id == PCArdlQuality.pca_rdl_quality_id)
                .join(PCArdlOntology, PCArdlQuality.pca_rdl_id == PCArdlOntology.pca_rdl_id)
                .filter(CompanyMappingQuality.company_id.in_(company_ids))
                .all()
            )
            for mapping, quality, pca in rows:
                key = quality.pca_rdl_quality_id
                if key not in props:
                    props[key] = {
                        "pca_property": quality.pca_rdl_quality_name,
                        "pca_uri": quality.pca_rdl_quality_uri or "",
                        "pca_rdl_class": pca.pca_rdl_class,
                        "property_type": "quality",
                        "companies": {},
                    }
                props[key]["companies"][mapping.company_id] = {
                    "company_id": mapping.company_id,
                    "company_name": company_map.get(mapping.company_id, mapping.company_id),
                    "mapped_name": mapping.company_mapping_quality_name,
                    "mapped_uri": mapping.company_mapping_quality_uri,
                    "data_type": mapping.company_mapping_quality_data_type,
                    "unit": mapping.company_mapping_quality_unit_type,
                    "return_type": None,
                }

        if mapping_type in ("potential", "both"):
            rows = (
                db.query(CompanyMappingPotential, PCArdlPotential, PCArdlOntology)
                .join(PCArdlPotential, CompanyMappingPotential.pca_rdl_potential_id == PCArdlPotential.pca_rdl_potential_id)
                .join(PCArdlOntology, PCArdlPotential.pca_rdl_id == PCArdlOntology.pca_rdl_id)
                .filter(CompanyMappingPotential.company_id.in_(company_ids))
                .all()
            )
            for mapping, potential, pca in rows:
                key = f"pot_{potential.pca_rdl_potential_id}"
                if key not in props:
                    props[key] = {
                        "pca_property": potential.pca_rdl_potential_name,
                        "pca_uri": potential.pca_rdl_potential_uri or "",
                        "pca_rdl_class": pca.pca_rdl_class,
                        "property_type": "potential",
                        "companies": {},
                    }
                props[key]["companies"][mapping.company_id] = {
                    "company_id": mapping.company_id,
                    "company_name": company_map.get(mapping.company_id, mapping.company_id),
                    "mapped_name": mapping.company_mapping_potential_name,
                    "mapped_uri": mapping.company_mapping_potential_uri,
                    "data_type": None,
                    "unit": None,
                    "return_type": mapping.company_mapping_potential_return_type,
                }

        # Fill N/A for companies missing a mapping on a property
        na_entry = lambda cid: {
            "company_id": cid,
            "company_name": company_map.get(cid, cid),
            "mapped_name": "N/A",
            "mapped_uri": None,
            "data_type": None,
            "unit": None,
            "return_type": None,
        }
        for prop in props.values():
            for cid in company_ids:
                if cid not in prop["companies"]:
                    prop["companies"][cid] = na_entry(cid)

        # Group by pca_rdl_class for accordion display
        classes: Dict[str, Dict[str, Any]] = {}
        for prop in props.values():
            rdl_class = prop["pca_rdl_class"]
            if rdl_class not in classes:
                classes[rdl_class] = {"pca_rdl_class": rdl_class, "quality": [], "potential": []}
            entry = {
                "pca_property": prop["pca_property"],
                "pca_uri": prop["pca_uri"],
                "companies": list(prop["companies"].values()),
            }
            classes[rdl_class][prop["property_type"]].append(entry)

        return {
            "companies": [
                {"company_id": cid, "company_name": company_map.get(cid, cid)}
                for cid in company_ids
            ],
            "comparison": list(classes.values()),
        }

    @classmethod
    def get_comparison_export(cls, db: Session, company_ids: List[str]) -> str:
        """Generate a CSV of quality and potential comparison data for the given companies."""
        companies = db.query(Company).filter(Company.company_id.in_(company_ids)).all()
        company_map = {c.company_id: c.company_name for c in companies}

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "pca_rdl_class", "property_type", "pca_property_name", "pca_property_uri",
            "company_name", "internal_name", "internal_uri", "data_type", "unit_or_return_type",
        ])

        quality_rows = (
            db.query(CompanyMappingQuality, PCArdlQuality, PCArdlOntology)
            .join(PCArdlQuality, CompanyMappingQuality.pca_rdl_quality_id == PCArdlQuality.pca_rdl_quality_id)
            .join(PCArdlOntology, PCArdlQuality.pca_rdl_id == PCArdlOntology.pca_rdl_id)
            .filter(CompanyMappingQuality.company_id.in_(company_ids))
            .order_by(PCArdlOntology.pca_rdl_class, PCArdlQuality.pca_rdl_quality_name)
            .all()
        )
        for mapping, quality, pca in quality_rows:
            writer.writerow([
                pca.pca_rdl_class,
                "quality",
                quality.pca_rdl_quality_name,
                quality.pca_rdl_quality_uri or "",
                company_map.get(mapping.company_id, mapping.company_id),
                mapping.company_mapping_quality_name,
                mapping.company_mapping_quality_uri or "",
                mapping.company_mapping_quality_data_type or "",
                mapping.company_mapping_quality_unit_type or "",
            ])

        potential_rows = (
            db.query(CompanyMappingPotential, PCArdlPotential, PCArdlOntology)
            .join(PCArdlPotential, CompanyMappingPotential.pca_rdl_potential_id == PCArdlPotential.pca_rdl_potential_id)
            .join(PCArdlOntology, PCArdlPotential.pca_rdl_id == PCArdlOntology.pca_rdl_id)
            .filter(CompanyMappingPotential.company_id.in_(company_ids))
            .order_by(PCArdlOntology.pca_rdl_class, PCArdlPotential.pca_rdl_potential_name)
            .all()
        )
        for mapping, potential, pca in potential_rows:
            writer.writerow([
                pca.pca_rdl_class,
                "potential",
                potential.pca_rdl_potential_name,
                potential.pca_rdl_potential_uri or "",
                company_map.get(mapping.company_id, mapping.company_id),
                mapping.company_mapping_potential_name,
                mapping.company_mapping_potential_uri or "",
                "",
                mapping.company_mapping_potential_return_type or "",
            ])

        return output.getvalue()

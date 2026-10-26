import logging
import os
import re
from typing import List, Dict, Any
from fastapi import UploadFile
from sqlalchemy.orm import Session
from app.infrastructure.graphdb import graphdb_client
from app.infrastructure.settings import settings
from app.shared.time_utils import utcnow

logger = logging.getLogger(__name__)


class OntologyService:
    """Service for ontology operations with GraphDB."""

    @staticmethod
    async def refresh_pca_rdl_version(db: Session) -> str:
        """Fetch each PCA RDL module's version from GraphDB and persist it in
        system_config — one row per module (key=module name, e.g. "core", value=
        its version, e.g. "0.9.1"). The combined "name:version, ..." string that
        every other caller (document save, export metadata, admin status) reads
        as a single ontology_version value is derived on read from these rows
        (see get_cached_pca_rdl_version), rather than stored separately."""
        from app.models.models import SystemConfig

        def _upsert(key: str, value: str):
            config = db.query(SystemConfig).filter(SystemConfig.config_key == key).first()
            if config:
                config.config_value = value
                config.updated_at = utcnow()
            else:
                db.add(SystemConfig(config_key=key, config_value=value))

        modules = await graphdb_client.get_pca_rdl_module_versions()
        if modules:
            for m in modules:
                _upsert(m["name"], m["version"])
            version = graphdb_client.join_module_versions(modules)
        else:
            version = settings.ontology_version

        db.commit()
        return version

    @staticmethod
    async def get_cached_pca_rdl_version(db: Session) -> str:
        """Return the DB-cached PCA RDL version, built dynamically from the
        per-module system_config rows written by refresh_pca_rdl_version.
        If no rows exist, fetches from GraphDB via refresh_pca_rdl_version and stores them."""
        from app.models.models import SystemConfig
        configs = db.query(SystemConfig).order_by(SystemConfig.config_key).all()
        if configs:
            return ", ".join(f"{c.config_key}:{c.config_value}" for c in configs)
        try:
            return await OntologyService.refresh_pca_rdl_version(db)
        except Exception:
            return settings.ontology_version

    @staticmethod
    async def get_pca_classes() -> List[Dict[str, str]]:
        """Fetch all PCA RDL equipment classes."""
        try:
            return await graphdb_client.get_pca_rdl_classes()
        except Exception as e:
            logger.error(f"Error fetching PCA RDL classes: {e}")
            return []

    @staticmethod
    async def get_named_graphs() -> List[Dict[str, str]]:
        """Fetch all named graphs from both repositories."""
        try:
            return await graphdb_client.get_named_graphs()
        except Exception as e:
            logger.error(f"Error fetching named graphs: {e}")
            return []

    @staticmethod
    async def get_custom_ontology_status(named_graph_uri: str, repository: str = None) -> Dict[str, Any]:
        """Get ontology status for a custom named graph."""
        try:
            return await graphdb_client.get_custom_ontology_status(named_graph_uri, repository)
        except Exception as e:
            logger.error(f"Error getting custom ontology status for {named_graph_uri}: {e}")
            return {"status": "unavailable", "error": str(e)}

    @staticmethod
    async def get_all_qualities() -> List[Dict[str, str]]:
        """Fetch all quality subclasses of PhysicalQuantity."""
        try:
            return await graphdb_client.get_all_pca_qualities()
        except Exception as e:
            logger.error(f"Error fetching all PCA qualities: {e}")
            return []

    @staticmethod
    async def get_all_activities() -> List[Dict[str, str]]:
        """Fetch all activity subclasses of Activity."""
        try:
            return await graphdb_client.get_all_pca_activities()
        except Exception as e:
            logger.error(f"Error fetching all PCA activities: {e}")
            return []

    @staticmethod
    async def get_all_mapped_classes() -> List[str]:
        """Get list of PCA class URIs that already have custom mappings in GraphDB."""
        try:
            return await graphdb_client.get_all_mapped_classes()
        except Exception as e:
            logger.error(f"Error fetching all mapped classes: {e}")
            return []

    @staticmethod
    async def get_all_mapped_classes_with_labels() -> List[Dict[str, str]]:
        """Get PCA class URIs with their rdfs:labels for classes that have custom mappings."""
        try:
            return await graphdb_client.get_all_mapped_classes_with_labels()
        except Exception as e:
            logger.error(f"Error fetching mapped classes with labels: {e}")
            return []

    @staticmethod
    async def get_class_mappings(class_uri: str) -> Dict[str, Any]:
        """Get existing qualities and activities mapped for a class in GraphDB."""
        try:
            qualities = await graphdb_client.get_mapped_qualities_for_class(class_uri)
            activities = await graphdb_client.get_mapped_activities_for_class(class_uri)
            return {"qualities": qualities, "activities": activities}
        except Exception as e:
            logger.error(f"Error fetching class mappings for {class_uri}: {e}")
            return {"qualities": [], "activities": []}

    @staticmethod
    async def verify_uris(uris: List[str]) -> Dict[str, bool]:
        """Verify if URIs exist in the PCA RDL repository. Raises on service failure."""
        return await graphdb_client.verify_uri_exists(uris)

    @staticmethod
    async def check_class_property_applicability(
        quality_pairs: List[tuple],
        activity_pairs: List[tuple],
    ) -> Dict[str, set]:
        """Check OWL someValuesFrom applicability for (class, property) pairs. Raises on failure."""
        return await graphdb_client.check_class_property_applicability(quality_pairs, activity_pairs)

    @staticmethod
    async def load_pca_rdl_ontology(
        pca_file: UploadFile,
        source: str,
        named_graph: str
    ) -> Dict[str, Any]:
        """Load a Turtle ontology file into GraphDB.

        Flow:
        1. Check whether the file is a custom-mapping file (OWL restriction triples and
           no owl:Ontology declaration) rather than a core PCA RDL ontology module.
        2. If it does: extract the class URIs it maps and delete any existing mappings
           for those same classes from all custom named graphs, so re-uploading a
           company's updated mappings replaces the old ones instead of accumulating
           stale triples alongside them.
        3. If it's a core ontology file, skip that cleanup entirely — reloading the
           base ontology must never touch companies' existing custom mappings.
        4. Upload the new TTL file to the specified named graph.
        """
        if not pca_file:
            raise ValueError("PCA RDL file is required")
        if not source or not named_graph:
            raise ValueError("Source and Named Graph parameters are required")

        source = source.strip()
        named_graph = named_graph.strip()
        if not source or not named_graph:
            raise ValueError("Source and Named Graph parameters are required")

        try:
            content = await pca_file.read()

            # Step 1/2: only a custom-mapping file's classes get cleaned up first — a
            # core ontology reload leaves every existing custom graph untouched.
            cleanup: Dict[str, Any] = {"deleted_class_count": 0, "checked_graphs": 0}
            if graphdb_client._contains_custom_mappings(content):
                class_uris = graphdb_client._extract_class_uris_from_ttl(content)
                logger.info(f"Extracted {len(class_uris)} mapped class URIs from '{pca_file.filename}'")
                if class_uris:
                    cleanup = await graphdb_client.delete_class_mappings_from_custom_graphs(class_uris)
                    logger.info(
                        f"Cleaned {cleanup['deleted_class_count']} classes across "
                        f"{cleanup['checked_graphs']} custom named graphs"
                    )
            else:
                logger.info(f"'{pca_file.filename}' is a core ontology file — skipping custom-graph cleanup")

            # Step 3: upload the new file
            await graphdb_client.upload_ontology_file(
                content,
                pca_file.filename,
                graphdb_client.pca_rdl_repository,
                named_graph=named_graph,
                source=source,
            )

            status = await graphdb_client.get_pca_rdl_ontology_status()

            replaced = cleanup["deleted_class_count"]
            graphs_checked = cleanup["checked_graphs"]
            cleanup_note = (
                f" Replaced mappings for {replaced} class(es) across {graphs_checked} custom graph(s)."
                if replaced > 0 else ""
            )

            return {
                "success": True,
                "message": f"PCA RDL ontology loaded successfully.{cleanup_note}",
                "pca_rdl_version": status.get("pca_rdl_version"),
                "classes": status.get("pca_class_count", 0),
                "qualities": status.get("qualities_count", 0),
                "activities": status.get("activities_count", 0),
                "replaced_classes": replaced,
                "checked_graphs": graphs_checked,
            }
        except Exception as e:
            logger.error(f"Failed to upload PCA RDL ontology: {e}")
            raise RuntimeError(f"Failed to load PCA RDL ontology: {str(e)}")

    @staticmethod
    async def get_ontology_status() -> dict:
        """Get PCA RDL load status and counts from GraphDB."""
        try:
            return await graphdb_client.get_pca_rdl_ontology_status()
        except Exception as e:
            logger.error(f"Error getting ontology status: {e}")
            return {"status": "unavailable", "error": str(e)}

    @staticmethod
    def generate_ontology_file(
        ontology_name: str,
        mapped_classes: List[Dict],
        created_by_id: str,
        created_by_name: str,
        db: Session,
    ) -> Dict[str, Any]:
        """Generate a Turtle ontology file from mapped classes and persist it."""
        from app.models.models import OntologyFile

        # Build Turtle content
        timestamp_str = utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
        lines = [
            "# ================================================================",
            f"# Ontology: {ontology_name}",
            f"# Generated by ArrowMapper Ontology Builder",
            f"# {timestamp_str}",
            "# ================================================================",
            "",
            "@prefix rdl: <http://rds.posccaesar.org/ontology/plm/rdl/> .",
            "@prefix lis: <http://rds.posccaesar.org/ontology/lis14/rdl/> .",
            "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .",
            "@prefix owl: <http://www.w3.org/2002/07/owl#> .",
            "",
        ]

        total_restrictions = 0
        for cls in mapped_classes:
            class_uri = cls.get("classUri", "")
            class_label = cls.get("classLabel", "")
            qualities = cls.get("qualities", [])
            activities = cls.get("activities", [])

            lines.append(f"# --- {class_label} ---")
            for q in qualities:
                lines.append(f"<{class_uri}> rdfs:subClassOf [")
                lines.append(f"    a owl:Restriction ;")
                lines.append(f"    owl:onProperty lis:hasQuality ;")
                lines.append(f"    owl:someValuesFrom <{q['uri']}>  # {q.get('label', '')}")
                lines.append(f"] .")
                total_restrictions += 1
            for a in activities:
                lines.append(f"<{class_uri}> rdfs:subClassOf [")
                lines.append(f"    a owl:Restriction ;")
                lines.append(f"    owl:onProperty lis:participantIn ;")
                lines.append(f"    owl:someValuesFrom <{a['uri']}>  # {a.get('label', '')}")
                lines.append(f"] .")
                total_restrictions += 1
            lines.append("")

        content = "\n".join(lines)

        # Persist file
        safe_name = re.sub(r"[^\w\-]", "_", ontology_name)
        ts = utcnow().strftime("%Y%m%d_%H%M%S")
        file_name = f"{safe_name}_{ts}.ttl"
        storage_dir = settings.ontology_files_dir
        os.makedirs(storage_dir, exist_ok=True)
        file_path = os.path.join(storage_dir, file_name)

        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)

        # Save record to DB
        record = OntologyFile(
            file_name=file_name,
            file_path=file_path,
            created_by=created_by_id,
            created_by_name=created_by_name,
        )
        db.add(record)
        db.commit()
        db.refresh(record)

        logger.info(f"Generated ontology file '{file_name}' with {total_restrictions} restrictions")
        return {
            "file_id": record.file_id,
            "file_name": file_name,
            "message": f"Ontology '{ontology_name}' generated successfully with {total_restrictions} OWL restrictions across {len(mapped_classes)} classes.",
        }

    @staticmethod
    def get_ontology_file(file_id: str, db: Session):
        """Retrieve ontology file record by ID."""
        from app.models.models import OntologyFile
        return db.query(OntologyFile).filter(OntologyFile.file_id == file_id).first()

    @staticmethod
    def list_ontology_files(db: Session, skip: int = 0, limit: int = 10) -> dict:
        """List previously generated ontology files, newest first, with total count."""
        from app.models.models import OntologyFile
        from sqlalchemy import desc as _desc
        total = db.query(OntologyFile).count()
        files = (
            db.query(OntologyFile)
            .order_by(_desc(OntologyFile.created_at), OntologyFile.file_id)
            .offset(skip)
            .limit(limit)
            .all()
        )
        return {
            "total": total,
            "files": [
                {
                    "file_id": f.file_id,
                    "file_name": f.file_name,
                    "created_at": f.created_at.isoformat() if f.created_at else None,
                    "created_by_name": f.created_by_name,
                }
                for f in files
            ],
        }

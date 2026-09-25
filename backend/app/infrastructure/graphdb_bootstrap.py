"""Auto-provisions the pca_rdl GraphDB repository and its core ontology on
startup, replacing what was previously a manual GraphDB Workbench step
(create repository -> OWL2-RL ruleset -> upload 4 Turtle files into the core
named graph). See backend/README.md's "GraphDB Initialization" section.

Idempotent and safe to run on every backend startup: skips repository
creation if pca_rdl already exists, and skips the file upload entirely if
the repository already reports classes loaded. Never raises — a failure here
(GraphDB unreachable, seed files missing) is logged and the app continues in
the same degraded-but-alive state the rest of the codebase already tolerates
via get_pca_rdl_ontology_status()'s "unavailable"/"empty" statuses.
"""
import asyncio
import logging
from pathlib import Path

from app.infrastructure.graphdb import graphdb_client
from app.infrastructure.settings import settings

logger = logging.getLogger(__name__)

_CORE_NAMED_GRAPH = "http://rds.posccaesar.org/ontology/plm/ont/core"
# Explicit allow-list — IDO-PCA RDL/ also holds other .ttl files (IDO Core.ttl,
# PLM Chebi-adapt.ttl, PLM Datasheet.ttl, PLM Full.ttl, generate_quality_mappings.ttl)
# that must NOT be auto-loaded into the core graph.
_SEED_FILES = ["PLM Core.ttl", "PLM Equipment.ttl", "PLM Process.ttl", "PLM Uom.ttl"]
_CONFIG_TEMPLATE_PATH = Path(__file__).parent / "resources" / "pca_rdl_repository_config.ttl"
_REACHABILITY_RETRIES = 10
_REACHABILITY_RETRY_DELAY_S = 3


async def _wait_for_graphdb_reachable() -> bool:
    """GraphDB's own docker-compose healthcheck only confirms the TCP port is
    listening, not that its REST layer inside the JVM has finished
    initializing — so retry briefly rather than trusting the first call."""
    for attempt in range(1, _REACHABILITY_RETRIES + 1):
        try:
            await graphdb_client.repository_exists(settings.pca_rdl_repository)
            return True
        except Exception as e:
            if attempt == _REACHABILITY_RETRIES:
                logger.warning(f"GraphDB not reachable after {attempt} attempts: {e}")
                return False
            await asyncio.sleep(_REACHABILITY_RETRY_DELAY_S)
    return False


async def _ensure_repository_exists() -> None:
    if await graphdb_client.repository_exists(settings.pca_rdl_repository):
        logger.info(f"GraphDB repository '{settings.pca_rdl_repository}' already exists — skipping creation.")
        return

    config_ttl = _CONFIG_TEMPLATE_PATH.read_text(encoding="utf-8")
    if settings.pca_rdl_repository != "pca_rdl":
        config_ttl = config_ttl.replace('"pca_rdl"', f'"{settings.pca_rdl_repository}"')

    await graphdb_client.create_repository(settings.pca_rdl_repository, config_ttl)
    logger.info(f"Created GraphDB repository '{settings.pca_rdl_repository}' (ruleset: OWL2-RL).")


async def _load_core_ontology_if_empty() -> None:
    status = await graphdb_client.get_pca_rdl_ontology_status()
    if status.get("status") == "ready":
        logger.info(
            f"PCA RDL ontology already loaded ({status.get('pca_class_count')} classes) — skipping upload."
        )
        return

    seed_dir = Path(settings.ontology_seed_dir)
    missing = [name for name in _SEED_FILES if not (seed_dir / name).is_file()]
    if missing:
        logger.error(
            f"Cannot auto-load PCA RDL ontology — missing seed file(s) {missing} under "
            f"'{seed_dir}'. Check the 'IDO-PCA RDL' bind mount in docker-compose.yml, or "
            f"upload them manually via the GraphDB Workbench / POST /api/v1/ontology/load."
        )
        return

    for name in _SEED_FILES:
        content = (seed_dir / name).read_bytes()
        await graphdb_client.upload_ontology_file(
            content, name, settings.pca_rdl_repository,
            named_graph=_CORE_NAMED_GRAPH, source="startup-auto-provision",
        )
        logger.info(f"Uploaded '{name}' into {_CORE_NAMED_GRAPH}.")

    final_status = await graphdb_client.get_pca_rdl_ontology_status()
    logger.info(
        f"PCA RDL ontology loaded: {final_status.get('pca_class_count')} classes, "
        f"{final_status.get('qualities_count')} qualities, {final_status.get('activities_count')} activities."
    )


async def provision_graphdb() -> None:
    """Ensure the pca_rdl repository exists (OWL2-RL) and holds the core
    ontology, auto-loading it on a fresh/empty GraphDB. Called from the
    FastAPI lifespan alongside seed_admin_user() — see backend/app/main.py."""
    try:
        if not await _wait_for_graphdb_reachable():
            logger.warning("Skipping GraphDB auto-provisioning: GraphDB is not reachable.")
            return
        await _ensure_repository_exists()
        await _load_core_ontology_if_empty()
    except Exception as e:
        logger.error(f"GraphDB auto-provisioning failed: {e}")

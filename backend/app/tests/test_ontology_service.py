import pytest
from unittest.mock import AsyncMock, patch

from app.services.ontology_service import OntologyService
from app.infrastructure.graphdb import graphdb_client
from app.infrastructure.settings import settings
from app.models.models import SystemConfig, OntologyFile


PUMP_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100004064"
PRESSURE_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100003596"
PUMPING_URI = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100000011"


class FakeUploadFile:
    """Minimal stand-in for FastAPI's UploadFile: only needs .filename and async .read()."""

    def __init__(self, filename: str, content: bytes):
        self.filename = filename
        self._content = content

    async def read(self) -> bytes:
        return self._content


@pytest.fixture
def ontology_storage_dir(tmp_path, monkeypatch):
    """Redirect ontology file storage to a temp dir for the duration of the test."""
    monkeypatch.setattr(settings, "ontology_files_dir", str(tmp_path))
    return tmp_path


class TestVersionManagement:
    """OntologyService.refresh_pca_rdl_version / get_cached_pca_rdl_version"""

    @pytest.mark.asyncio
    async def test_refresh_pca_rdl_version_success(self, test_db):
        """Mocks graphdb_client.get_pca_rdl_module_versions and verifies the
        per-module rows are created (no separate combined cache row), then
        updated in place on a second refresh."""
        modules_v1 = [{"name": "core", "version": "2.1.0"}, {"name": "equipment", "version": "2.1.0"}]
        with patch.object(graphdb_client, "get_pca_rdl_module_versions", new=AsyncMock(return_value=modules_v1)):
            version = await OntologyService.refresh_pca_rdl_version(test_db)

        assert version == "core:2.1.0, equipment:2.1.0"
        core = test_db.query(SystemConfig).filter(SystemConfig.config_key == "core").first()
        equipment = test_db.query(SystemConfig).filter(SystemConfig.config_key == "equipment").first()
        assert core.config_value == "2.1.0"
        assert equipment.config_value == "2.1.0"
        assert test_db.query(SystemConfig).count() == 2

        modules_v2 = [{"name": "core", "version": "2.2.0"}, {"name": "equipment", "version": "2.2.0"}]
        with patch.object(graphdb_client, "get_pca_rdl_module_versions", new=AsyncMock(return_value=modules_v2)):
            version = await OntologyService.refresh_pca_rdl_version(test_db)

        assert version == "core:2.2.0, equipment:2.2.0"
        test_db.refresh(core)
        assert core.config_value == "2.2.0"
        assert test_db.query(SystemConfig).count() == 2  # updated in place, no new rows

    @pytest.mark.asyncio
    async def test_refresh_pca_rdl_version_no_modules_falls_back_to_settings(self, test_db):
        """GraphDB has no owl:Ontology declarations → combined value falls back to
        settings.ontology_version, and no per-module rows are written."""
        with patch.object(graphdb_client, "get_pca_rdl_module_versions", new=AsyncMock(return_value=[])):
            version = await OntologyService.refresh_pca_rdl_version(test_db)

        assert version == settings.ontology_version
        assert test_db.query(SystemConfig).count() == 0

    @pytest.mark.asyncio
    async def test_refresh_pca_rdl_version_graphdb_unavailable(self, test_db):
        """GraphDB raises → exception propagates, no cache row is written."""
        with patch.object(graphdb_client, "get_pca_rdl_module_versions", new=AsyncMock(side_effect=RuntimeError("GraphDB down"))):
            with pytest.raises(RuntimeError, match="GraphDB down"):
                await OntologyService.refresh_pca_rdl_version(test_db)

        assert test_db.query(SystemConfig).count() == 0

    @pytest.mark.asyncio
    async def test_get_cached_version_from_db(self, test_db):
        """Per-module SystemConfig rows exist → returns them joined, no GraphDB call."""
        test_db.add(SystemConfig(config_key="core", config_value="1.5.0"))
        test_db.commit()

        with patch.object(graphdb_client, "get_pca_rdl_module_versions", new=AsyncMock()) as mock_version:
            result = await OntologyService.get_cached_pca_rdl_version(test_db)

        assert result == "core:1.5.0"
        mock_version.assert_not_called()

    @pytest.mark.asyncio
    async def test_get_cached_version_fallback_to_graphdb(self, test_db):
        """No SystemConfig rows → falls back to refresh_pca_rdl_version and persists the result."""
        modules = [{"name": "core", "version": "3.0.0"}]
        with patch.object(graphdb_client, "get_pca_rdl_module_versions", new=AsyncMock(return_value=modules)):
            result = await OntologyService.get_cached_pca_rdl_version(test_db)

        assert result == "core:3.0.0"
        config = test_db.query(SystemConfig).filter(SystemConfig.config_key == "core").first()
        assert config is not None
        assert config.config_value == "3.0.0"

    @pytest.mark.asyncio
    async def test_get_cached_version_fallback_to_settings(self, test_db):
        """No DB rows AND GraphDB fails → returns settings.ontology_version, no row persisted."""
        with patch.object(graphdb_client, "get_pca_rdl_module_versions", new=AsyncMock(side_effect=RuntimeError("down"))):
            result = await OntologyService.get_cached_pca_rdl_version(test_db)

        assert result == settings.ontology_version
        assert test_db.query(SystemConfig).count() == 0


class TestClassPropertyRetrieval:
    """OntologyService.get_pca_classes"""

    @pytest.mark.asyncio
    async def test_get_pca_classes_success(self):
        classes = [{"classUri": PUMP_URI, "label": "Centrifugal Pump"}]
        with patch.object(graphdb_client, "get_pca_rdl_classes", new=AsyncMock(return_value=classes)):
            result = await OntologyService.get_pca_classes()

        assert result == classes

    @pytest.mark.asyncio
    async def test_get_pca_classes_graphdb_error(self):
        with patch.object(graphdb_client, "get_pca_rdl_classes", new=AsyncMock(side_effect=Exception("timeout"))):
            result = await OntologyService.get_pca_classes()

        assert result == []


class TestNamedGraphOperations:
    """OntologyService.get_named_graphs / get_custom_ontology_status"""

    @pytest.mark.asyncio
    async def test_get_named_graphs_success(self):
        graphs = [{"graph": "http://example.org/custom1", "repository": "pca_rdl"}]
        with patch.object(graphdb_client, "get_named_graphs", new=AsyncMock(return_value=graphs)):
            result = await OntologyService.get_named_graphs()

        assert result == graphs

    @pytest.mark.asyncio
    async def test_get_named_graphs_graphdb_error(self):
        with patch.object(graphdb_client, "get_named_graphs", new=AsyncMock(side_effect=Exception("timeout"))):
            result = await OntologyService.get_named_graphs()

        assert result == []

    @pytest.mark.asyncio
    async def test_get_custom_ontology_status_success(self):
        status = {"status": "ready", "classes_count": 3, "qualities_count": 10, "activities_count": 5}
        with patch.object(graphdb_client, "get_custom_ontology_status", new=AsyncMock(return_value=status)):
            result = await OntologyService.get_custom_ontology_status("http://example.org/custom1")

        assert result == status

    @pytest.mark.asyncio
    async def test_get_custom_ontology_status_unknown_graph(self):
        """Unknown graph → empty/zero counts (not an error)."""
        empty_status = {"status": "empty", "classes_count": 0, "qualities_count": 0, "activities_count": 0}
        with patch.object(graphdb_client, "get_custom_ontology_status", new=AsyncMock(return_value=empty_status)):
            result = await OntologyService.get_custom_ontology_status("http://example.org/nonexistent")

        assert result == empty_status
        assert result["classes_count"] == 0

    @pytest.mark.asyncio
    async def test_get_custom_ontology_status_graphdb_error(self):
        with patch.object(graphdb_client, "get_custom_ontology_status", new=AsyncMock(side_effect=Exception("timeout"))):
            result = await OntologyService.get_custom_ontology_status("http://example.org/custom1")

        assert result["status"] == "unavailable"
        assert "error" in result


class TestMappedClassOperations:
    """OntologyService.get_all_qualities / get_all_activities / get_all_mapped_classes* / get_class_mappings"""

    @pytest.mark.asyncio
    async def test_get_all_qualities(self):
        qualities = [{"uri": PRESSURE_URI, "label": "pressure"}]
        with patch.object(graphdb_client, "get_all_pca_qualities", new=AsyncMock(return_value=qualities)):
            result = await OntologyService.get_all_qualities()

        assert result == qualities

    @pytest.mark.asyncio
    async def test_get_all_qualities_graphdb_error(self):
        with patch.object(graphdb_client, "get_all_pca_qualities", new=AsyncMock(side_effect=Exception("timeout"))):
            result = await OntologyService.get_all_qualities()

        assert result == []

    @pytest.mark.asyncio
    async def test_get_all_activities(self):
        activities = [{"uri": PUMPING_URI, "label": "Pumping"}]
        with patch.object(graphdb_client, "get_all_pca_activities", new=AsyncMock(return_value=activities)):
            result = await OntologyService.get_all_activities()

        assert result == activities

    @pytest.mark.asyncio
    async def test_get_all_activities_graphdb_error(self):
        with patch.object(graphdb_client, "get_all_pca_activities", new=AsyncMock(side_effect=Exception("timeout"))):
            result = await OntologyService.get_all_activities()

        assert result == []

    @pytest.mark.asyncio
    async def test_get_all_mapped_classes(self):
        with patch.object(graphdb_client, "get_all_mapped_classes", new=AsyncMock(return_value=[PUMP_URI])):
            result = await OntologyService.get_all_mapped_classes()

        assert result == [PUMP_URI]

    @pytest.mark.asyncio
    async def test_get_all_mapped_classes_graphdb_error(self):
        with patch.object(graphdb_client, "get_all_mapped_classes", new=AsyncMock(side_effect=Exception("timeout"))):
            result = await OntologyService.get_all_mapped_classes()

        assert result == []

    @pytest.mark.asyncio
    async def test_get_all_mapped_classes_with_labels(self):
        labeled = [{"uri": PUMP_URI, "label": "Centrifugal Pump"}]
        with patch.object(graphdb_client, "get_all_mapped_classes_with_labels", new=AsyncMock(return_value=labeled)):
            result = await OntologyService.get_all_mapped_classes_with_labels()

        assert result == labeled

    @pytest.mark.asyncio
    async def test_get_all_mapped_classes_with_labels_graphdb_error(self):
        with patch.object(graphdb_client, "get_all_mapped_classes_with_labels", new=AsyncMock(side_effect=Exception("timeout"))):
            result = await OntologyService.get_all_mapped_classes_with_labels()

        assert result == []

    @pytest.mark.asyncio
    async def test_get_class_mappings_success(self):
        qualities = [{"uri": PRESSURE_URI, "label": "pressure"}]
        activities = [{"uri": PUMPING_URI, "label": "Pumping"}]
        with patch.object(graphdb_client, "get_mapped_qualities_for_class", new=AsyncMock(return_value=qualities)), \
             patch.object(graphdb_client, "get_mapped_activities_for_class", new=AsyncMock(return_value=activities)):
            result = await OntologyService.get_class_mappings(PUMP_URI)

        assert result == {"qualities": qualities, "activities": activities}

    @pytest.mark.asyncio
    async def test_get_class_mappings_graphdb_error(self):
        with patch.object(graphdb_client, "get_mapped_qualities_for_class", new=AsyncMock(side_effect=Exception("timeout"))):
            result = await OntologyService.get_class_mappings(PUMP_URI)

        assert result == {"qualities": [], "activities": []}


class TestUriVerification:
    """OntologyService.verify_uris"""

    @pytest.mark.asyncio
    async def test_verify_uris_all_exist(self):
        uris = [PRESSURE_URI, PUMPING_URI]
        with patch.object(graphdb_client, "verify_uri_exists", new=AsyncMock(return_value={PRESSURE_URI: True, PUMPING_URI: True})):
            result = await OntologyService.verify_uris(uris)

        assert result == {PRESSURE_URI: True, PUMPING_URI: True}

    @pytest.mark.asyncio
    async def test_verify_uris_some_missing(self):
        uris = [PRESSURE_URI, "http://example.org/fake"]
        with patch.object(graphdb_client, "verify_uri_exists", new=AsyncMock(return_value={PRESSURE_URI: True, "http://example.org/fake": False})):
            result = await OntologyService.verify_uris(uris)

        assert result[PRESSURE_URI] is True
        assert result["http://example.org/fake"] is False

    @pytest.mark.asyncio
    async def test_verify_uris_empty_list(self):
        with patch.object(graphdb_client, "verify_uri_exists", new=AsyncMock(return_value={})) as mock_verify:
            result = await OntologyService.verify_uris([])

        assert result == {}
        mock_verify.assert_awaited_once_with([])


class TestCheckClassPropertyApplicability:
    """OntologyService.check_class_property_applicability"""

    @pytest.mark.asyncio
    async def test_check_class_property_applicability_delegates_to_graphdb(self):
        applicability = {"valid_qualities": {(PUMP_URI, PRESSURE_URI)}, "valid_activities": set()}
        quality_pairs = [(PUMP_URI, PRESSURE_URI)]
        activity_pairs = []
        with patch.object(
            graphdb_client, "check_class_property_applicability", new=AsyncMock(return_value=applicability)
        ) as mock_check:
            result = await OntologyService.check_class_property_applicability(quality_pairs, activity_pairs)

        assert result == applicability
        mock_check.assert_awaited_once_with(quality_pairs, activity_pairs)


class TestOntologyGeneration:
    """OntologyService.generate_ontology_file (CORE TEST — main contribution)"""

    def test_generate_ontology_file_quality_restrictions(self, test_db, ontology_storage_dir):
        mapped_classes = [{
            "classUri": PUMP_URI,
            "classLabel": "Centrifugal Pump",
            "qualities": [{"uri": PRESSURE_URI, "label": "pressure"}],
            "activities": [],
        }]

        result = OntologyService.generate_ontology_file(
            "Test Ontology", mapped_classes, "user-1", "Test User", test_db
        )

        record = test_db.query(OntologyFile).filter(OntologyFile.file_id == result["file_id"]).first()
        assert record is not None
        content = (ontology_storage_dir / record.file_name).read_text(encoding="utf-8")
        assert "a owl:Restriction" in content
        assert "owl:onProperty lis:hasQuality" in content
        assert f"owl:someValuesFrom <{PRESSURE_URI}>" in content
        assert "1 OWL restrictions" in result["message"]

    def test_generate_ontology_file_activity_restrictions(self, test_db, ontology_storage_dir):
        mapped_classes = [{
            "classUri": PUMP_URI,
            "classLabel": "Centrifugal Pump",
            "qualities": [],
            "activities": [{"uri": PUMPING_URI, "label": "Pumping"}],
        }]

        result = OntologyService.generate_ontology_file(
            "Test Ontology", mapped_classes, "user-1", "Test User", test_db
        )

        record = test_db.query(OntologyFile).filter(OntologyFile.file_id == result["file_id"]).first()
        content = (ontology_storage_dir / record.file_name).read_text(encoding="utf-8")
        assert "a owl:Restriction" in content
        assert "owl:onProperty lis:participantIn" in content
        assert f"owl:someValuesFrom <{PUMPING_URI}>" in content
        assert "1 OWL restrictions" in result["message"]

    def test_generate_ontology_file_mixed(self, test_db, ontology_storage_dir):
        mapped_classes = [{
            "classUri": PUMP_URI,
            "classLabel": "Centrifugal Pump",
            "qualities": [{"uri": PRESSURE_URI, "label": "pressure"}],
            "activities": [{"uri": PUMPING_URI, "label": "Pumping"}],
        }]

        result = OntologyService.generate_ontology_file(
            "Test Ontology", mapped_classes, "user-1", "Test User", test_db
        )

        record = test_db.query(OntologyFile).filter(OntologyFile.file_id == result["file_id"]).first()
        content = (ontology_storage_dir / record.file_name).read_text(encoding="utf-8")
        assert "owl:onProperty lis:hasQuality" in content
        assert "owl:onProperty lis:participantIn" in content
        assert "2 OWL restrictions" in result["message"]

    def test_generate_ontology_file_empty_selection(self, test_db, ontology_storage_dir):
        """No properties selected for the class → graceful handling, zero restrictions, file still generated."""
        mapped_classes = [{
            "classUri": PUMP_URI,
            "classLabel": "Centrifugal Pump",
            "qualities": [],
            "activities": [],
        }]

        result = OntologyService.generate_ontology_file(
            "Test Ontology", mapped_classes, "user-1", "Test User", test_db
        )

        assert "0 OWL restrictions" in result["message"]
        record = test_db.query(OntologyFile).filter(OntologyFile.file_id == result["file_id"]).first()
        assert record is not None
        assert (ontology_storage_dir / record.file_name).exists()


class TestFileOperations:
    """OntologyService.get_ontology_file"""

    def test_get_ontology_file_found(self, test_db):
        record = OntologyFile(file_name="foo.ttl", file_path="/tmp/foo.ttl", created_by_name="Tester")
        test_db.add(record)
        test_db.commit()
        test_db.refresh(record)

        result = OntologyService.get_ontology_file(record.file_id, test_db)

        assert result is not None
        assert result.file_id == record.file_id
        assert result.file_name == "foo.ttl"

    def test_get_ontology_file_not_found(self, test_db):
        result = OntologyService.get_ontology_file("nonexistent-file-id", test_db)

        assert result is None


class TestListOntologyFiles:
    """OntologyService.list_ontology_files"""

    def test_returns_total_and_files_newest_first(self, test_db):
        older = OntologyFile(file_name="older.ttl", file_path="/tmp/older.ttl", created_by_name="Tester")
        test_db.add(older)
        test_db.commit()
        test_db.refresh(older)

        newer = OntologyFile(file_name="newer.ttl", file_path="/tmp/newer.ttl", created_by_name="Tester")
        test_db.add(newer)
        test_db.commit()
        test_db.refresh(newer)

        result = OntologyService.list_ontology_files(test_db, skip=0, limit=10)

        assert result["total"] == 2
        assert [f["file_name"] for f in result["files"]] == ["newer.ttl", "older.ttl"]

    def test_respects_skip_and_limit(self, test_db):
        for i in range(3):
            record = OntologyFile(file_name=f"file{i}.ttl", file_path=f"/tmp/file{i}.ttl", created_by_name="Tester")
            test_db.add(record)
            test_db.commit()

        result = OntologyService.list_ontology_files(test_db, skip=1, limit=1)

        assert result["total"] == 3
        assert len(result["files"]) == 1

    def test_empty_when_no_files(self, test_db):
        result = OntologyService.list_ontology_files(test_db, skip=0, limit=10)

        assert result == {"total": 0, "files": []}


class TestUpload:
    """OntologyService.load_pca_rdl_ontology"""

    @pytest.mark.asyncio
    async def test_load_ontology_custom_mapping_file_cleans_up_first(self):
        """A file using the OWL-restriction custom-mapping mechanism triggers cleanup
        of matching classes in existing custom named graphs before it's uploaded."""
        fake_file = FakeUploadFile(
            "pump_mappings.ttl",
            b"@prefix owl: <http://www.w3.org/2002/07/owl#> .\n"
            b"@prefix plm: <http://rds.posccaesar.org/ontology/plm/rdl/> .\n"
            b"<plm:PCA_100004064> rdfs:subClassOf [ a owl:Restriction ] .",
        )
        status = {
            "pca_rdl_version": "2.0.0",
            "pca_class_count": 10,
            "qualities_count": 20,
            "activities_count": 5,
        }

        with patch.object(graphdb_client, "_extract_class_uris_from_ttl", return_value=[PUMP_URI]), \
             patch.object(graphdb_client, "delete_class_mappings_from_custom_graphs",
                          new=AsyncMock(return_value={"deleted_class_count": 2, "checked_graphs": 3})) as mock_cleanup, \
             patch.object(graphdb_client, "upload_ontology_file", new=AsyncMock(return_value=True)) as mock_upload, \
             patch.object(graphdb_client, "get_pca_rdl_ontology_status", new=AsyncMock(return_value=status)):
            result = await OntologyService.load_pca_rdl_ontology(fake_file, "manual_upload", "http://example.org/custom")

        assert result["success"] is True
        assert result["pca_rdl_version"] == "2.0.0"
        assert result["classes"] == 10
        assert result["qualities"] == 20
        assert result["activities"] == 5
        assert result["replaced_classes"] == 2
        assert result["checked_graphs"] == 3
        assert "Replaced mappings for 2 class(es)" in result["message"]
        mock_cleanup.assert_awaited_once_with([PUMP_URI])
        mock_upload.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_load_ontology_core_file_skips_cleanup(self):
        """A core PCA RDL file (class/quality/activity definitions, no OWL restrictions)
        must never trigger cleanup of other companies' existing custom mappings."""
        fake_file = FakeUploadFile(
            "pca_rdl_core.ttl",
            b"@prefix plm: <http://rds.posccaesar.org/ontology/plm/rdl/> .\n<plm:PCA_100004064> a owl:Class .",
        )
        status = {
            "pca_rdl_version": "2.0.0",
            "pca_class_count": 10,
            "qualities_count": 20,
            "activities_count": 5,
        }

        with patch.object(graphdb_client, "_extract_class_uris_from_ttl") as mock_extract, \
             patch.object(graphdb_client, "delete_class_mappings_from_custom_graphs",
                          new=AsyncMock()) as mock_cleanup, \
             patch.object(graphdb_client, "upload_ontology_file", new=AsyncMock(return_value=True)) as mock_upload, \
             patch.object(graphdb_client, "get_pca_rdl_ontology_status", new=AsyncMock(return_value=status)):
            result = await OntologyService.load_pca_rdl_ontology(fake_file, "manual_upload", "http://example.org/core")

        assert result["success"] is True
        assert result["replaced_classes"] == 0
        assert result["checked_graphs"] == 0
        assert "Replaced mappings" not in result["message"]
        mock_extract.assert_not_called()
        mock_cleanup.assert_not_awaited()
        mock_upload.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_load_ontology_custom_mapping_file_with_no_extractable_classes_skips_cleanup_call(self):
        """A custom-mapping file whose content yields no extractable class URIs
        (e.g. only relative/malformed references) skips the cleanup RPC entirely —
        there's nothing to delete."""
        fake_file = FakeUploadFile(
            "empty_mappings.ttl",
            b"@prefix owl: <http://www.w3.org/2002/07/owl#> .\n"
            b"<http://x/SomeClass> rdfs:subClassOf [ a owl:Restriction ] .",
        )
        status = {
            "pca_rdl_version": "2.0.0",
            "pca_class_count": 10,
            "qualities_count": 20,
            "activities_count": 5,
        }

        with patch.object(graphdb_client, "_extract_class_uris_from_ttl", return_value=[]), \
             patch.object(graphdb_client, "delete_class_mappings_from_custom_graphs",
                          new=AsyncMock()) as mock_cleanup, \
             patch.object(graphdb_client, "upload_ontology_file", new=AsyncMock(return_value=True)) as mock_upload, \
             patch.object(graphdb_client, "get_pca_rdl_ontology_status", new=AsyncMock(return_value=status)):
            result = await OntologyService.load_pca_rdl_ontology(fake_file, "manual_upload", "http://example.org/custom")

        assert result["success"] is True
        assert result["replaced_classes"] == 0
        mock_cleanup.assert_not_awaited()
        mock_upload.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_load_ontology_invalid_file(self):
        """No file provided → ValueError before any GraphDB call is made."""
        with pytest.raises(ValueError, match="PCA RDL file is required"):
            await OntologyService.load_pca_rdl_ontology(None, "manual_upload", "http://example.org/core")

    @pytest.mark.asyncio
    async def test_load_ontology_missing_source_and_named_graph(self):
        """File is present but source/named_graph are missing → ValueError before any GraphDB call."""
        fake_file = FakeUploadFile("pump.ttl", b"@prefix plm: <http://rds.posccaesar.org/ontology/plm/rdl/> .")

        with pytest.raises(ValueError, match="Source and Named Graph parameters are required"):
            await OntologyService.load_pca_rdl_ontology(fake_file, "", "")

    @pytest.mark.asyncio
    async def test_load_ontology_whitespace_only_named_graph(self):
        """source/named_graph are non-empty but whitespace-only → still rejected after stripping,
        e.g. a stray leading space that would otherwise produce an invalid GraphDB IRI."""
        fake_file = FakeUploadFile("pump.ttl", b"@prefix plm: <http://rds.posccaesar.org/ontology/plm/rdl/> .")

        with pytest.raises(ValueError, match="Source and Named Graph parameters are required"):
            await OntologyService.load_pca_rdl_ontology(fake_file, "manual_upload", "   ")

    @pytest.mark.asyncio
    async def test_load_ontology_graphdb_unavailable(self):
        fake_file = FakeUploadFile("pump.ttl", b"@prefix plm: <http://rds.posccaesar.org/ontology/plm/rdl/> .")

        with patch.object(graphdb_client, "_extract_class_uris_from_ttl", return_value=[]), \
             patch.object(graphdb_client, "upload_ontology_file",
                          new=AsyncMock(side_effect=ConnectionError("GraphDB unreachable"))):
            with pytest.raises(RuntimeError, match="Failed to load PCA RDL ontology"):
                await OntologyService.load_pca_rdl_ontology(fake_file, "manual_upload", "http://example.org/core")


class TestStatus:
    """OntologyService.get_ontology_status"""

    @pytest.mark.asyncio
    async def test_get_ontology_status_connected(self):
        status = {
            "status": "ready",
            "pca_rdl_version": "2.0.0",
            "pca_class_count": 10,
            "qualities_count": 20,
            "activities_count": 5,
        }
        with patch.object(graphdb_client, "get_pca_rdl_ontology_status", new=AsyncMock(return_value=status)):
            result = await OntologyService.get_ontology_status()

        assert result == status

    @pytest.mark.asyncio
    async def test_get_ontology_status_disconnected(self):
        with patch.object(graphdb_client, "get_pca_rdl_ontology_status", new=AsyncMock(side_effect=Exception("connection refused"))):
            result = await OntologyService.get_ontology_status()

        assert result["status"] == "unavailable"
        assert "error" in result

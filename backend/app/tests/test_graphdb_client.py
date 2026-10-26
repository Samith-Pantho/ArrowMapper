import pytest
import httpx
from unittest.mock import patch, AsyncMock, MagicMock

from app.infrastructure.graphdb import graphdb_client
from app.infrastructure.settings import settings


def _mock_response(json_data=None, raise_error=None):
    response = MagicMock()
    response.json.return_value = json_data
    if raise_error:
        response.raise_for_status.side_effect = raise_error
    else:
        response.raise_for_status.return_value = None
    return response


class TestGraphDBAuth:
    """GRAPHDB_USERNAME / GRAPHDB_PASSWORD are passed to httpx as Basic auth."""

    @pytest.mark.asyncio
    async def test_credentials_forwarded_to_httpx(self):
        from app.infrastructure.graphdb import GraphDBClient
        client = MagicMock()
        client.post = AsyncMock(return_value=_mock_response(json_data={"results": {"bindings": []}}))
        with patch("app.infrastructure.graphdb.settings") as s,              patch("app.infrastructure.graphdb.httpx.AsyncClient", return_value=client) as ctor:
            s.GRAPHDB_URL = "http://graphdb:7200"; s.PCA_RDL_REPOSITORY = "pca_rdl"; s.GRAPHDB_TIMEOUT = 30
            s.graphdb_auth = ("admin", "s3cret")
            await GraphDBClient(base_url="http://graphdb:7200", repository="pca_rdl").query_sparql("ASK {}")

        assert ctor.call_args.kwargs["auth"] == ("admin", "s3cret")

    @pytest.mark.asyncio
    async def test_no_credentials_means_no_auth(self):
        from app.infrastructure.graphdb import GraphDBClient
        client = MagicMock()
        client.post = AsyncMock(return_value=_mock_response(json_data={"results": {"bindings": []}}))
        with patch("app.infrastructure.graphdb.settings") as s,              patch("app.infrastructure.graphdb.httpx.AsyncClient", return_value=client) as ctor:
            s.GRAPHDB_URL = "http://graphdb:7200"; s.PCA_RDL_REPOSITORY = "pca_rdl"; s.GRAPHDB_TIMEOUT = 30
            s.graphdb_auth = None
            await GraphDBClient(base_url="http://graphdb:7200", repository="pca_rdl").query_sparql("ASK {}")

        assert ctor.call_args.kwargs["auth"] is None


class TestQuerySparql:
    """GraphDBClient.query_sparql"""

    @pytest.mark.asyncio
    async def test_query_sparql_success(self):
        client = MagicMock()
        client.post = AsyncMock(return_value=_mock_response(json_data={"results": {"bindings": [{"x": {"value": "1"}}]}}))
        with patch.object(graphdb_client, "_get_http", return_value=client):
            result = await graphdb_client.query_sparql("SELECT * WHERE { ?s ?p ?o }")

        assert result == {"results": {"bindings": [{"x": {"value": "1"}}]}}

    @pytest.mark.asyncio
    async def test_query_sparql_http_error(self):
        client = MagicMock()
        error = httpx.HTTPStatusError("server error", request=MagicMock(), response=MagicMock())
        client.post = AsyncMock(return_value=_mock_response(raise_error=error))
        with patch.object(graphdb_client, "_get_http", return_value=client):
            with pytest.raises(httpx.HTTPStatusError):
                await graphdb_client.query_sparql("SELECT * WHERE { ?s ?p ?o }")

    @pytest.mark.asyncio
    async def test_query_sparql_timeout(self):
        client = MagicMock()
        client.post = AsyncMock(side_effect=httpx.TimeoutException("timed out"))
        with patch.object(graphdb_client, "_get_http", return_value=client):
            with pytest.raises(httpx.TimeoutException):
                await graphdb_client.query_sparql("SELECT * WHERE { ?s ?p ?o }")

    @pytest.mark.asyncio
    async def test_query_sparql_unexpected_error(self):
        """Non-httpx exceptions (e.g. from response.json()) hit the generic except branch."""
        client = MagicMock()
        client.post = AsyncMock(side_effect=ValueError("boom"))
        with patch.object(graphdb_client, "_get_http", return_value=client):
            with pytest.raises(ValueError):
                await graphdb_client.query_sparql("SELECT * WHERE { ?s ?p ?o }")

    @pytest.mark.asyncio
    async def test_update_sparql_success(self):
        client = MagicMock()
        client.post = AsyncMock(return_value=_mock_response())
        with patch.object(graphdb_client, "_get_http", return_value=client):
            result = await graphdb_client.update_sparql("DELETE WHERE { ?s ?p ?o }")

        assert result is True

    @pytest.mark.asyncio
    async def test_update_sparql_error(self):
        client = MagicMock()
        error = httpx.HTTPStatusError("server error", request=MagicMock(), response=MagicMock())
        client.post = AsyncMock(return_value=_mock_response(raise_error=error))
        with patch.object(graphdb_client, "_get_http", return_value=client):
            with pytest.raises(httpx.HTTPStatusError):
                await graphdb_client.update_sparql("DELETE WHERE { ?s ?p ?o }")

    @pytest.mark.asyncio
    async def test_update_sparql_unexpected_error(self):
        client = MagicMock()
        client.post = AsyncMock(side_effect=ValueError("boom"))
        with patch.object(graphdb_client, "_get_http", return_value=client):
            with pytest.raises(ValueError):
                await graphdb_client.update_sparql("DELETE WHERE { ?s ?p ?o }")


class TestUploadOntologyFile:
    """GraphDBClient.upload_ontology_file"""

    @pytest.mark.asyncio
    async def test_upload_ontology_file_ttl(self):
        client = MagicMock()
        client.post = AsyncMock(return_value=_mock_response())
        with patch.object(graphdb_client, "_get_http", return_value=client):
            await graphdb_client.upload_ontology_file(b"data", "pump.ttl", "pca_rdl")

        assert client.post.call_args.kwargs["headers"]["Content-Type"] == "text/turtle"

    @pytest.mark.asyncio
    async def test_upload_ontology_file_rdf(self):
        client = MagicMock()
        client.post = AsyncMock(return_value=_mock_response())
        with patch.object(graphdb_client, "_get_http", return_value=client):
            await graphdb_client.upload_ontology_file(b"data", "pump.rdf", "pca_rdl")

        assert client.post.call_args.kwargs["headers"]["Content-Type"] == "application/rdf+xml"

    @pytest.mark.asyncio
    async def test_upload_ontology_file_owl(self):
        client = MagicMock()
        client.post = AsyncMock(return_value=_mock_response())
        with patch.object(graphdb_client, "_get_http", return_value=client):
            await graphdb_client.upload_ontology_file(b"data", "pump.owl", "pca_rdl")

        assert client.post.call_args.kwargs["headers"]["Content-Type"] == "application/rdf+xml"

    @pytest.mark.asyncio
    async def test_upload_ontology_file_with_named_graph_and_source(self):
        client = MagicMock()
        client.post = AsyncMock(return_value=_mock_response())
        with patch.object(graphdb_client, "_get_http", return_value=client):
            result = await graphdb_client.upload_ontology_file(
                b"data", "pump.ttl", "pca_rdl", named_graph="http://example.org/g1", source="upload"
            )

        assert result is True
        assert client.post.call_args.kwargs["params"] == {"context": "<http://example.org/g1>"}

    @pytest.mark.asyncio
    async def test_upload_ontology_file_without_named_graph(self):
        client = MagicMock()
        client.post = AsyncMock(return_value=_mock_response())
        with patch.object(graphdb_client, "_get_http", return_value=client):
            await graphdb_client.upload_ontology_file(b"data", "pump.ttl", "pca_rdl")

        assert client.post.call_args.kwargs["params"] == {}

    @pytest.mark.asyncio
    async def test_upload_ontology_file_http_error(self):
        client = MagicMock()
        error = httpx.HTTPStatusError("server error", request=MagicMock(), response=MagicMock())
        client.post = AsyncMock(return_value=_mock_response(raise_error=error))
        with patch.object(graphdb_client, "_get_http", return_value=client):
            with pytest.raises(httpx.HTTPStatusError):
                await graphdb_client.upload_ontology_file(b"data", "pump.ttl", "pca_rdl")

    @pytest.mark.asyncio
    async def test_upload_ontology_file_unexpected_error(self):
        client = MagicMock()
        client.post = AsyncMock(side_effect=ValueError("boom"))
        with patch.object(graphdb_client, "_get_http", return_value=client):
            with pytest.raises(ValueError):
                await graphdb_client.upload_ontology_file(b"data", "pump.ttl", "pca_rdl")


class TestVerifyUriExists:
    """GraphDBClient.verify_uri_exists"""

    @pytest.mark.asyncio
    async def test_verify_uri_exists_all_found(self):
        uris = ["http://a.example.org/1", "http://b.example.org/2"]
        bindings = {"results": {"bindings": [{"uri": {"value": u}} for u in uris]}}
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(return_value=bindings)):
            result = await graphdb_client.verify_uri_exists(uris)

        assert result == {uris[0]: True, uris[1]: True}

    @pytest.mark.asyncio
    async def test_verify_uri_exists_some_missing(self):
        uris = ["http://a.example.org/1", "http://b.example.org/2"]
        bindings = {"results": {"bindings": [{"uri": {"value": uris[0]}}]}}
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(return_value=bindings)):
            result = await graphdb_client.verify_uri_exists(uris)

        assert result == {uris[0]: True, uris[1]: False}

    @pytest.mark.asyncio
    async def test_verify_uri_exists_empty_list(self):
        mock_query = AsyncMock()
        with patch.object(graphdb_client, "query_sparql", new=mock_query):
            result = await graphdb_client.verify_uri_exists([])

        assert result == {}
        mock_query.assert_not_called()

    @pytest.mark.asyncio
    async def test_verify_uri_exists_query_error_reraises(self):
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(side_effect=Exception("boom"))):
            with pytest.raises(Exception, match="boom"):
                await graphdb_client.verify_uri_exists(["http://a.example.org/1"])


class TestOneQueryPerLookup:
    """Every URI or pair of a lookup goes out in a single query."""

    @pytest.mark.asyncio
    async def test_verify_uri_exists_sends_every_variant_in_one_query(self):
        uris = [f"http://rds.posccaesar.org/ontology/plm/rdl/PCA_{n:09d}" for n in range(3000)]
        found = set(uris[::2])

        async def answer(query, repository=None):
            return {"results": {"bindings": [
                {"uri": {"value": u}} for u in uris if f"<{u}>" in query and u in found
            ]}}

        mock_query = AsyncMock(side_effect=answer)
        with patch.object(graphdb_client, "query_sparql", new=mock_query):
            result = await graphdb_client.verify_uri_exists(uris)

        assert mock_query.await_count == 1
        sent = mock_query.await_args.args[0]
        assert all(f"<{u}>" in sent for u in uris)
        assert result == {u: (u in found) for u in uris}

    @pytest.mark.asyncio
    async def test_applicability_sends_one_query_per_kind_with_every_pair(self):
        class_uri = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100004064"
        pairs = [(class_uri, f"http://rds.posccaesar.org/ontology/plm/rdl/PCA_{n:09d}") for n in range(2000)]
        valid = set(pairs[::3])

        async def answer(query, repository=None):
            key = "quality" if "hasQuality" in query else "activity"
            return {"results": {"bindings": [
                {"class": {"value": c}, key: {"value": f}}
                for c, f in pairs if f"(<{c}> <{f}>)" in query and (c, f) in valid
            ]}}

        mock_query = AsyncMock(side_effect=answer)
        with patch.object(graphdb_client, "query_sparql", new=mock_query):
            result = await graphdb_client.check_class_property_applicability(pairs, pairs)

        assert mock_query.await_count == 2
        assert result["valid_qualities"] == valid
        assert result["valid_activities"] == valid

    @pytest.mark.asyncio
    async def test_a_kind_with_no_pairs_sends_no_query(self):
        pairs = [("http://c/1", "http://q/1")]
        mock_query = AsyncMock(return_value={"results": {"bindings": []}})
        with patch.object(graphdb_client, "query_sparql", new=mock_query):
            only_qualities = await graphdb_client.check_class_property_applicability(pairs, [])
            assert mock_query.await_count == 1
            mock_query.reset_mock()
            only_activities = await graphdb_client.check_class_property_applicability([], pairs)
            assert mock_query.await_count == 1
            mock_query.reset_mock()
            nothing = await graphdb_client.check_class_property_applicability([], [])
            assert mock_query.await_count == 0

        assert only_qualities == {"valid_qualities": set(), "valid_activities": set()}
        assert only_activities == {"valid_qualities": set(), "valid_activities": set()}
        assert nothing == {"valid_qualities": set(), "valid_activities": set()}


class TestPostedQueriesAndSharedClient:
    """Queries travel in the request body, and one client serves every call."""

    @pytest.mark.asyncio
    async def test_query_is_posted_in_the_body_not_the_url(self):
        client = MagicMock()
        client.post = AsyncMock(return_value=_mock_response(json_data={"results": {"bindings": []}}))
        long_query = "SELECT * WHERE { VALUES ?u { " + " ".join(f"<http://a/{n}>" for n in range(2000)) + " } }"
        with patch.object(graphdb_client, "_get_http", return_value=client):
            await graphdb_client.query_sparql(long_query)

        args, kwargs = client.post.call_args
        assert kwargs["data"] == {"query": long_query}
        assert "params" not in kwargs
        assert kwargs["headers"]["Accept"] == "application/sparql-results+json"
        assert args[0].endswith(f"/repositories/{graphdb_client.repository}")

    @pytest.mark.asyncio
    async def test_the_client_is_created_once_with_a_bounded_pool_and_reused(self):
        from app.infrastructure.graphdb import (
            GRAPHDB_KEEPALIVE_EXPIRY_S, GRAPHDB_MAX_CONNECTIONS, GRAPHDB_MAX_KEEPALIVE_CONNECTIONS, GraphDBClient,
        )

        instance = GraphDBClient(base_url="http://graphdb:7200", repository="pca_rdl")
        with patch("app.infrastructure.graphdb.httpx.AsyncClient") as ctor:
            ctor.return_value.is_closed = False
            first = instance._get_http()
            second = instance._get_http()
            async with instance._session() as lent:
                assert lent is first

        assert first is second
        assert ctor.call_count == 1
        limits = ctor.call_args.kwargs["limits"]
        assert limits.max_connections == GRAPHDB_MAX_CONNECTIONS
        assert limits.max_keepalive_connections == GRAPHDB_MAX_KEEPALIVE_CONNECTIONS
        assert limits.keepalive_expiry == GRAPHDB_KEEPALIVE_EXPIRY_S

    @pytest.mark.asyncio
    async def test_leaving_a_call_does_not_close_the_shared_client(self):
        from app.infrastructure.graphdb import GraphDBClient

        instance = GraphDBClient(base_url="http://graphdb:7200", repository="pca_rdl")
        real = instance._get_http()
        async with instance._session() as lent:
            assert lent is real
        assert not real.is_closed
        await instance.aclose()
        assert real.is_closed
        assert instance._http is None

    @pytest.mark.asyncio
    async def test_a_new_client_is_made_after_close(self):
        from app.infrastructure.graphdb import GraphDBClient

        instance = GraphDBClient(base_url="http://graphdb:7200", repository="pca_rdl")
        first = instance._get_http()
        await instance.aclose()
        second = instance._get_http()
        assert second is not first
        await instance.aclose()

    @pytest.mark.asyncio
    async def test_closing_with_no_client_is_harmless(self):
        from app.infrastructure.graphdb import GraphDBClient

        await GraphDBClient(base_url="http://graphdb:7200", repository="pca_rdl").aclose()

    def test_a_client_made_in_another_event_loop_is_replaced(self):
        import asyncio
        from app.infrastructure.graphdb import GraphDBClient

        instance = GraphDBClient(base_url="http://graphdb:7200", repository="pca_rdl")

        async def grab():
            return instance._get_http()

        first = asyncio.run(grab())
        second = asyncio.run(grab())
        assert first is not second


class TestLoadTimeout:
    """Uploads and deletes get the long load timeout; lookups keep the short one."""

    def test_the_load_timeout_is_longer_than_the_lookup_timeout(self):
        assert graphdb_client.load_timeout > graphdb_client.timeout

    @pytest.mark.asyncio
    async def test_upload_uses_the_load_timeout(self):
        client = MagicMock()
        client.post = AsyncMock(return_value=_mock_response())
        with patch.object(graphdb_client, "_get_http", return_value=client):
            await graphdb_client.upload_ontology_file(b"data", "pump.ttl", "pca_rdl")

        assert client.post.call_args.kwargs["timeout"] == graphdb_client.load_timeout

    @pytest.mark.asyncio
    async def test_update_uses_the_load_timeout(self):
        client = MagicMock()
        client.post = AsyncMock(return_value=_mock_response())
        with patch.object(graphdb_client, "_get_http", return_value=client):
            await graphdb_client.update_sparql("DELETE WHERE { ?s ?p ?o }")

        assert client.post.call_args.kwargs["timeout"] == graphdb_client.load_timeout

    @pytest.mark.asyncio
    async def test_a_query_keeps_the_client_default_timeout(self):
        client = MagicMock()
        client.post = AsyncMock(return_value=_mock_response(json_data={"results": {"bindings": []}}))
        with patch.object(graphdb_client, "_get_http", return_value=client):
            await graphdb_client.query_sparql("ASK {}")

        assert "timeout" not in client.post.call_args.kwargs


class TestContentTypeForFilename:
    """GraphDBClient._content_type_for_filename"""

    def test_content_type_ttl(self):
        assert graphdb_client._content_type_for_filename("pump.ttl") == "text/turtle"

    def test_content_type_rdf(self):
        assert graphdb_client._content_type_for_filename("pump.rdf") == "application/rdf+xml"

    def test_content_type_owl(self):
        assert graphdb_client._content_type_for_filename("pump.owl") == "application/rdf+xml"

    def test_content_type_unknown(self):
        assert graphdb_client._content_type_for_filename("pump.xyz") == "application/octet-stream"


class TestGetRepoEndpoint:
    """GraphDBClient._get_repo_endpoint"""

    def test_get_repo_endpoint_default(self):
        endpoint = graphdb_client._get_repo_endpoint()
        assert endpoint == f"{graphdb_client.base_url}/repositories/{graphdb_client.repository}"

    def test_get_repo_endpoint_custom(self):
        endpoint = graphdb_client._get_repo_endpoint("custom_repo")
        assert endpoint == f"{graphdb_client.base_url}/repositories/custom_repo"


class TestUriVariants:
    """GraphDBClient._uri_variants"""

    def test_uri_variants(self):
        variants = graphdb_client._uri_variants("http://example.org/foo")

        assert set(variants) == {
            "http://example.org/foo",
            "http://example.org/foo/",
            "https://example.org/foo",
            "https://example.org/foo/",
        }

    def test_uri_variants_https_input(self):
        """https:// input (with trailing slash) must also generate the http:// counterparts."""
        variants = graphdb_client._uri_variants("https://example.org/foo/")

        assert set(variants) == {
            "https://example.org/foo",
            "https://example.org/foo/",
            "http://example.org/foo",
            "http://example.org/foo/",
        }

    def test_uri_variants_non_http_scheme_has_no_scheme_swap(self):
        """A URI with neither an http nor https scheme yields only its own
        trailing-slash variants — no scheme-swapped counterpart is added."""
        variants = graphdb_client._uri_variants("urn:isbn:0451450523")

        assert set(variants) == {
            "urn:isbn:0451450523",
            "urn:isbn:0451450523/",
        }


class TestGetPcaRdlClasses:
    """GraphDBClient.get_pca_rdl_classes"""

    @pytest.mark.asyncio
    async def test_success(self):
        bindings = [{"uri": {"value": "http://x/1"}, "label": {"value": "Pump"}}]
        result_data = {"results": {"bindings": bindings}}
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(return_value=result_data)):
            result = await graphdb_client.get_pca_rdl_classes()

        assert result == [{"uri": "http://x/1", "label": "Pump"}]

    @pytest.mark.asyncio
    async def test_exception_returns_empty_list(self):
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(side_effect=Exception("boom"))):
            result = await graphdb_client.get_pca_rdl_classes()

        assert result == []


class TestGetAllPcaQualities:
    """GraphDBClient.get_all_pca_qualities"""

    @pytest.mark.asyncio
    async def test_success(self):
        bindings = [{"quality": {"value": "http://q/1"}, "label": {"value": "Pressure"}}]
        result_data = {"results": {"bindings": bindings}}
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(return_value=result_data)):
            result = await graphdb_client.get_all_pca_qualities()

        assert result == [{"quality": "http://q/1", "label": "Pressure"}]

    @pytest.mark.asyncio
    async def test_exception_returns_empty_list(self):
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(side_effect=Exception("boom"))):
            result = await graphdb_client.get_all_pca_qualities()

        assert result == []


class TestGetAllPcaActivities:
    """GraphDBClient.get_all_pca_activities"""

    @pytest.mark.asyncio
    async def test_success(self):
        bindings = [{"activity": {"value": "http://a/1"}, "label": {"value": "Rotating"}}]
        result_data = {"results": {"bindings": bindings}}
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(return_value=result_data)):
            result = await graphdb_client.get_all_pca_activities()

        assert result == [{"activity": "http://a/1", "label": "Rotating"}]

    @pytest.mark.asyncio
    async def test_exception_returns_empty_list(self):
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(side_effect=Exception("boom"))):
            result = await graphdb_client.get_all_pca_activities()

        assert result == []


class TestGetAllMappedClasses:
    """GraphDBClient.get_all_mapped_classes"""

    @pytest.mark.asyncio
    async def test_success(self):
        bindings = [{"class": {"value": "http://c/1"}}]
        result_data = {"results": {"bindings": bindings}}
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(return_value=result_data)):
            result = await graphdb_client.get_all_mapped_classes()

        assert result == ["http://c/1"]

    @pytest.mark.asyncio
    async def test_exception_returns_empty_list(self):
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(side_effect=Exception("boom"))):
            result = await graphdb_client.get_all_mapped_classes()

        assert result == []


class TestGetAllMappedClassesWithLabels:
    """GraphDBClient.get_all_mapped_classes_with_labels"""

    @pytest.mark.asyncio
    async def test_success_with_and_without_label(self):
        bindings = [
            {"class": {"value": "http://c/1"}, "label": {"value": "Pump"}},
            {"class": {"value": "http://c/2"}},
        ]
        result_data = {"results": {"bindings": bindings}}
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(return_value=result_data)):
            result = await graphdb_client.get_all_mapped_classes_with_labels()

        assert result == [
            {"classUri": "http://c/1", "classLabel": "Pump"},
            {"classUri": "http://c/2", "classLabel": "http://c/2"},
        ]

    @pytest.mark.asyncio
    async def test_exception_returns_empty_list(self):
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(side_effect=Exception("boom"))):
            result = await graphdb_client.get_all_mapped_classes_with_labels()

        assert result == []


class TestGetMappedQualitiesForClass:
    """GraphDBClient.get_mapped_qualities_for_class"""

    @pytest.mark.asyncio
    async def test_success(self):
        bindings = [{"quality": {"value": "http://q/1"}, "label": {"value": "Pressure"}}]
        result_data = {"results": {"bindings": bindings}}
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(return_value=result_data)):
            result = await graphdb_client.get_mapped_qualities_for_class("http://c/1")

        assert result == [{"quality": "http://q/1", "label": "Pressure"}]

    @pytest.mark.asyncio
    async def test_exception_returns_empty_list(self):
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(side_effect=Exception("boom"))):
            result = await graphdb_client.get_mapped_qualities_for_class("http://c/1")

        assert result == []

    @pytest.mark.asyncio
    async def test_query_reads_only_stored_template_restrictions(self):
        """Three parts of this query each carry meaning; none may be dropped.

        The GRAPH scope and the ontology-graph filter confine the match to
        asserted template restrictions, which is what keeps a broader quality out
        of the result. The subClassOf* walk with isIRI keeps a restriction stored
        against a named superclass applicable to its subclasses; dropping it would
        narrow the endpoint to a class's own rows without any test failing.
        """
        captured = {}

        async def capture(query, repository=None):
            captured["query"] = query
            return {"results": {"bindings": []}}

        with patch.object(graphdb_client, "query_sparql", new=capture):
            await graphdb_client.get_mapped_qualities_for_class("http://c/1")

        query = captured["query"]
        assert "GRAPH ?g" in query
        assert "?ontology a owl:Ontology" in query
        assert "rdfs:subClassOf* ?mappedClass" in query
        assert "FILTER(isIRI(?mappedClass))" in query
        # the label and unit lookups must stay outside the graph scope, or the
        # reference-data labels and the entailed units disappear
        assert query.index("?quality rdfs:label ?label") > query.index("?ontology a owl:Ontology")
        assert query.index("rdfs:seeAlso ?uom") > query.index("?ontology a owl:Ontology")


class TestGetMappedActivitiesForClass:
    """GraphDBClient.get_mapped_activities_for_class"""

    @pytest.mark.asyncio
    async def test_success(self):
        bindings = [{"activity": {"value": "http://a/1"}, "label": {"value": "Rotating"}}]
        result_data = {"results": {"bindings": bindings}}
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(return_value=result_data)):
            result = await graphdb_client.get_mapped_activities_for_class("http://c/1")

        assert result == [{"activity": "http://a/1", "label": "Rotating"}]

    @pytest.mark.asyncio
    async def test_exception_returns_empty_list(self):
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(side_effect=Exception("boom"))):
            result = await graphdb_client.get_mapped_activities_for_class("http://c/1")

        assert result == []

    @pytest.mark.asyncio
    async def test_query_reads_only_stored_template_restrictions(self):
        """Same three parts as the quality query; see that test for why each matters."""
        captured = {}

        async def capture(query, repository=None):
            captured["query"] = query
            return {"results": {"bindings": []}}

        with patch.object(graphdb_client, "query_sparql", new=capture):
            await graphdb_client.get_mapped_activities_for_class("http://c/1")

        query = captured["query"]
        assert "GRAPH ?g" in query
        assert "?ontology a owl:Ontology" in query
        assert "rdfs:subClassOf* ?mappedClass" in query
        assert "FILTER(isIRI(?mappedClass))" in query
        assert query.index("?activity rdfs:label ?label") > query.index("?ontology a owl:Ontology")


class TestGetNamedGraphs:
    """GraphDBClient.get_named_graphs"""

    @pytest.mark.asyncio
    async def test_success_classifies_core_and_custom(self):
        graphs_result = {
            "results": {
                "bindings": [
                    {"g": {"value": "http://example.org/core"}},
                    {"g": {"value": "http://example.org/custom"}},
                ]
            }
        }
        core_result = {
            "results": {
                "bindings": [
                    {"g": {"value": "http://example.org/core"}},
                ]
            }
        }
        mock_query = AsyncMock(side_effect=[graphs_result, core_result])
        with patch.object(graphdb_client, "query_sparql", new=mock_query):
            result = await graphdb_client.get_named_graphs()

        assert result == [
            {"named_graph": "http://example.org/core", "type": "core"},
            {"named_graph": "http://example.org/custom", "type": "custom"},
        ]
        assert mock_query.call_count == 2

    @pytest.mark.asyncio
    async def test_exception_returns_empty_list(self):
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(side_effect=Exception("boom"))):
            result = await graphdb_client.get_named_graphs()

        assert result == []


class TestGetPcaRdlModuleVersions:
    """GraphDBClient.get_pca_rdl_module_versions"""

    @staticmethod
    def _binding(uri, version=None):
        b = {"o": {"value": uri}}
        if version is not None:
            b["version"] = {"value": version}
        return b

    @pytest.mark.asyncio
    async def test_parses_module_name_from_uri_and_sorts_by_name(self):
        result_data = {"results": {"bindings": [
            self._binding("http://rds.posccaesar.org/ontology/plm/ont/uom", "0.9.1"),
            self._binding("http://rds.posccaesar.org/ontology/plm/ont/core", "0.9.1"),
            self._binding("http://rds.posccaesar.org/ontology/plm/ont/equipment", "0.9.1"),
            self._binding("http://rds.posccaesar.org/ontology/plm/ont/process", "0.9.1"),
        ]}}
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(return_value=result_data)):
            modules = await graphdb_client.get_pca_rdl_module_versions()

        assert modules == [
            {"name": "core", "version": "0.9.1"},
            {"name": "equipment", "version": "0.9.1"},
            {"name": "process", "version": "0.9.1"},
            {"name": "uom", "version": "0.9.1"},
        ]

    @pytest.mark.asyncio
    async def test_missing_version_becomes_empty_string(self):
        result_data = {"results": {"bindings": [self._binding("http://x/core")]}}
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(return_value=result_data)):
            modules = await graphdb_client.get_pca_rdl_module_versions()

        assert modules == [{"name": "core", "version": ""}]

    @pytest.mark.asyncio
    async def test_binding_without_uri_is_skipped(self):
        result_data = {"results": {"bindings": [{}]}}
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(return_value=result_data)):
            modules = await graphdb_client.get_pca_rdl_module_versions()

        assert modules == []

    @pytest.mark.asyncio
    async def test_exception_returns_empty_list(self):
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(side_effect=Exception("boom"))):
            modules = await graphdb_client.get_pca_rdl_module_versions()

        assert modules == []


class TestJoinModuleVersions:
    """GraphDBClient.join_module_versions"""

    def test_joins_name_colon_version_comma_separated(self):
        modules = [
            {"name": "core", "version": "0.9.1"},
            {"name": "equipment", "version": "0.9.1"},
        ]
        assert graphdb_client.join_module_versions(modules) == "core:0.9.1, equipment:0.9.1"

    def test_empty_list_joins_to_empty_string(self):
        assert graphdb_client.join_module_versions([]) == ""


class TestGetPcaRdlCoreVersion:
    """GraphDBClient.get_pca_rdl_core_version"""

    @pytest.mark.asyncio
    async def test_returns_combined_string_from_modules(self):
        modules = [
            {"name": "core", "version": "0.9.1"},
            {"name": "equipment", "version": "0.9.1"},
        ]
        with patch.object(graphdb_client, "get_pca_rdl_module_versions", new=AsyncMock(return_value=modules)):
            version = await graphdb_client.get_pca_rdl_core_version()

        assert version == "core:0.9.1, equipment:0.9.1"

    @pytest.mark.asyncio
    async def test_falls_back_when_no_modules(self):
        with patch.object(graphdb_client, "get_pca_rdl_module_versions", new=AsyncMock(return_value=[])):
            version = await graphdb_client.get_pca_rdl_core_version()

        assert version == settings.ontology_version


class TestGetPcaRdlOntologyStatus:
    """GraphDBClient.get_pca_rdl_ontology_status"""

    @staticmethod
    def _count_result(n):
        return {"results": {"bindings": [{"count": {"value": str(n)}}]}}

    @pytest.mark.asyncio
    async def test_success_ready(self):
        mock_query = AsyncMock(side_effect=[self._count_result(5), self._count_result(3), self._count_result(2)])
        with patch.object(graphdb_client, "query_sparql", new=mock_query), \
             patch.object(graphdb_client, "get_pca_rdl_core_version", new=AsyncMock(return_value="1.0")):
            status = await graphdb_client.get_pca_rdl_ontology_status()

        assert status == {
            "status": "ready",
            "pca_rdl_version": "1.0",
            "pca_class_count": 5,
            "qualities_count": 3,
            "activities_count": 2,
        }

    @pytest.mark.asyncio
    async def test_success_empty_when_zero_classes(self):
        mock_query = AsyncMock(side_effect=[self._count_result(0), self._count_result(0), self._count_result(0)])
        with patch.object(graphdb_client, "query_sparql", new=mock_query), \
             patch.object(graphdb_client, "get_pca_rdl_core_version", new=AsyncMock(return_value="1.0")):
            status = await graphdb_client.get_pca_rdl_ontology_status()

        assert status["status"] == "empty"

    @pytest.mark.asyncio
    async def test_extract_count_handles_malformed_result(self):
        """A result missing the expected shape should make _extract_count fall back to 0."""
        malformed = {}
        mock_query = AsyncMock(side_effect=[malformed, malformed, malformed])
        with patch.object(graphdb_client, "query_sparql", new=mock_query), \
             patch.object(graphdb_client, "get_pca_rdl_core_version", new=AsyncMock(return_value="1.0")):
            status = await graphdb_client.get_pca_rdl_ontology_status()

        assert status["pca_class_count"] == 0
        assert status["qualities_count"] == 0
        assert status["activities_count"] == 0
        assert status["status"] == "empty"

    @pytest.mark.asyncio
    async def test_exception_returns_unavailable(self):
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(side_effect=Exception("boom"))):
            status = await graphdb_client.get_pca_rdl_ontology_status()

        assert status["status"] == "unavailable"
        assert status["pca_rdl_version"] == "-"
        assert status["error"] == "boom"


class TestGetCustomOntologyStatus:
    """GraphDBClient.get_custom_ontology_status"""

    @staticmethod
    def _count_result(n):
        return {"results": {"bindings": [{"count": {"value": str(n)}}]}}

    @pytest.mark.asyncio
    async def test_success_ready_uses_default_repository(self):
        mock_query = AsyncMock(side_effect=[self._count_result(4), self._count_result(2), self._count_result(1)])
        with patch.object(graphdb_client, "query_sparql", new=mock_query):
            status = await graphdb_client.get_custom_ontology_status("http://example.org/g1")

        assert status == {
            "status": "ready",
            "classes_count": 4,
            "qualities_count": 2,
            "activities_count": 1,
        }
        assert mock_query.call_args_list[0].kwargs["repository"] == graphdb_client.pca_rdl_repository

    @pytest.mark.asyncio
    async def test_success_empty_with_custom_repository(self):
        mock_query = AsyncMock(side_effect=[self._count_result(0), self._count_result(0), self._count_result(0)])
        with patch.object(graphdb_client, "query_sparql", new=mock_query):
            status = await graphdb_client.get_custom_ontology_status(
                "http://example.org/g1", repository="custom_repo"
            )

        assert status["status"] == "empty"
        assert mock_query.call_args_list[0].kwargs["repository"] == "custom_repo"

    @pytest.mark.asyncio
    async def test_exception_returns_unavailable(self):
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(side_effect=Exception("boom"))):
            status = await graphdb_client.get_custom_ontology_status("http://example.org/g1")

        assert status["status"] == "unavailable"
        assert status["error"] == "boom"
        assert status["classes_count"] == 0

    @pytest.mark.asyncio
    async def test_extract_count_handles_malformed_result(self):
        """A result missing the expected shape should make the nested _extract_count fall back to 0."""
        malformed = {}
        mock_query = AsyncMock(side_effect=[malformed, malformed, malformed])
        with patch.object(graphdb_client, "query_sparql", new=mock_query):
            status = await graphdb_client.get_custom_ontology_status("http://example.org/g1")

        assert status["classes_count"] == 0
        assert status["qualities_count"] == 0
        assert status["activities_count"] == 0
        assert status["status"] == "empty"


class TestCheckClassPropertyApplicability:
    """GraphDBClient.check_class_property_applicability"""

    @pytest.mark.asyncio
    async def test_quality_pairs_only(self):
        result_data = {
            "results": {
                "bindings": [{"class": {"value": "http://c/1"}, "quality": {"value": "http://q/1"}}]
            }
        }
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(return_value=result_data)):
            result = await graphdb_client.check_class_property_applicability(
                quality_pairs=[("http://c/1", "http://q/1")], activity_pairs=[]
            )

        assert result["valid_qualities"] == {("http://c/1", "http://q/1")}
        assert result["valid_activities"] == set()

    @pytest.mark.asyncio
    async def test_activity_pairs_only(self):
        result_data = {
            "results": {
                "bindings": [{"class": {"value": "http://c/1"}, "activity": {"value": "http://a/1"}}]
            }
        }
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(return_value=result_data)):
            result = await graphdb_client.check_class_property_applicability(
                quality_pairs=[], activity_pairs=[("http://c/1", "http://a/1")]
            )

        assert result["valid_activities"] == {("http://c/1", "http://a/1")}
        assert result["valid_qualities"] == set()

    @pytest.mark.asyncio
    async def test_both_empty_returns_without_query(self):
        mock_query = AsyncMock()
        with patch.object(graphdb_client, "query_sparql", new=mock_query):
            result = await graphdb_client.check_class_property_applicability(
                quality_pairs=[], activity_pairs=[]
            )

        assert result == {"valid_qualities": set(), "valid_activities": set()}
        mock_query.assert_not_called()

    @pytest.mark.asyncio
    async def test_both_provided(self):
        quality_result = {
            "results": {"bindings": [{"class": {"value": "http://c/1"}, "quality": {"value": "http://q/1"}}]}
        }
        activity_result = {
            "results": {"bindings": [{"class": {"value": "http://c/2"}, "activity": {"value": "http://a/1"}}]}
        }
        mock_query = AsyncMock(side_effect=[quality_result, activity_result])
        with patch.object(graphdb_client, "query_sparql", new=mock_query):
            result = await graphdb_client.check_class_property_applicability(
                quality_pairs=[("http://c/1", "http://q/1")],
                activity_pairs=[("http://c/2", "http://a/1")],
            )

        assert result["valid_qualities"] == {("http://c/1", "http://q/1")}
        assert result["valid_activities"] == {("http://c/2", "http://a/1")}


class TestExtractClassUrisFromTtl:
    """GraphDBClient._extract_class_uris_from_ttl"""

    def test_extracts_full_angle_bracket_uris(self):
        content = b"<http://rds.posccaesar.org/ontology/plm/rdl/RDLxxx> a owl:Class ."
        uris = graphdb_client._extract_class_uris_from_ttl(content)

        assert uris == ["http://rds.posccaesar.org/ontology/plm/rdl/RDLxxx"]

    def test_expands_plm_prefixed_names(self):
        content = (
            b"@prefix plm: <http://rds.posccaesar.org/ontology/plm/rdl/> .\n"
            b"plm:RDLyyy a owl:Class .\n"
        )
        uris = graphdb_client._extract_class_uris_from_ttl(content)

        assert "http://rds.posccaesar.org/ontology/plm/rdl/RDLyyy" in uris

    def test_ignores_non_plm_prefixes(self):
        # Note: the namespace URI intentionally has no "#" — the comment-stripping
        # regex treats "#" as starting a line comment, which would otherwise mangle
        # the closing ">" of a hash-based namespace like rdf-schema# before the
        # @prefix regex ever sees it.
        content = (
            b"@prefix xsd: <http://www.w3.org/2001/XMLSchema/> .\n"
            b'xsd:label "test" .\n'
        )
        uris = graphdb_client._extract_class_uris_from_ttl(content)

        assert uris == []

    def test_strips_single_line_comments_before_matching(self):
        content = (
            b"# <http://rds.posccaesar.org/ontology/plm/rdl/RDLcommented> should be ignored\n"
            b"<http://rds.posccaesar.org/ontology/plm/rdl/RDLreal> a owl:Class .\n"
        )
        uris = graphdb_client._extract_class_uris_from_ttl(content)

        assert uris == ["http://rds.posccaesar.org/ontology/plm/rdl/RDLreal"]

    def test_no_matches_returns_empty_list(self):
        content = b"@prefix owl: <http://www.w3.org/2002/07/owl#> .\n"
        uris = graphdb_client._extract_class_uris_from_ttl(content)

        assert uris == []


class TestContainsCustomMappings:
    """GraphDBClient._contains_custom_mappings"""

    def test_detects_conventional_owl_prefix_restriction(self):
        content = (
            b"@prefix owl: <http://www.w3.org/2002/07/owl#> .\n"
            b"<http://x/Pump> rdfs:subClassOf [ a owl:Restriction ] .\n"
        )
        assert graphdb_client._contains_custom_mappings(content) is True

    def test_detects_full_owl_restriction_uri(self):
        content = b"<http://x/Pump> rdfs:subClassOf [ a <http://www.w3.org/2002/07/owl#Restriction> ] .\n"
        assert graphdb_client._contains_custom_mappings(content) is True

    def test_detects_aliased_owl_prefix(self):
        content = (
            b"@prefix o2: <http://www.w3.org/2002/07/owl#> .\n"
            b"<http://x/Pump> rdfs:subClassOf [ a o2:Restriction ] .\n"
        )
        assert graphdb_client._contains_custom_mappings(content) is True

    def test_core_ontology_file_without_restrictions_is_false(self):
        content = (
            b"@prefix plm: <http://rds.posccaesar.org/ontology/plm/rdl/> .\n"
            b"plm:RDLxxx a owl:Class .\n"
        )
        assert graphdb_client._contains_custom_mappings(content) is False

    def test_ignores_restriction_mentioned_only_in_a_comment(self):
        content = b"# uses owl:Restriction for mappings\nplm:RDLxxx a owl:Class .\n"
        assert graphdb_client._contains_custom_mappings(content) is False

    def test_core_module_with_restrictions_and_rdf_type_ontology_is_false(self):
        """PLM Equipment / PLM Uom use restrictions in their own axioms but declare
        owl:Ontology with `rdf:type` — they are core modules, not custom mappings."""
        content = (
            b"@prefix owl: <http://www.w3.org/2002/07/owl#> .\n"
            b"@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .\n"
            b"<http://rds.posccaesar.org/ontology/plm/ont/uom> rdf:type owl:Ontology ;\n"
            b"    owl:versionInfo \"1\" .\n"
            b"<http://x/Pump> rdfs:subClassOf [ rdf:type owl:Restriction ] .\n"
        )
        assert graphdb_client._contains_custom_mappings(content) is False

    def test_restrictions_with_a_ontology_declaration_is_false(self):
        content = (
            b"@prefix owl: <http://www.w3.org/2002/07/owl#> .\n"
            b"<http://x/ont> a owl:Ontology .\n"
            b"<http://x/Pump> rdfs:subClassOf [ a owl:Restriction ] .\n"
        )
        assert graphdb_client._contains_custom_mappings(content) is False

    def test_restrictions_with_full_iri_ontology_declaration_is_false(self):
        content = (
            b"<http://x/ont> <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> "
            b"<http://www.w3.org/2002/07/owl#Ontology> .\n"
            b"<http://x/Pump> rdfs:subClassOf [ a <http://www.w3.org/2002/07/owl#Restriction> ] .\n"
        )
        assert graphdb_client._contains_custom_mappings(content) is False

    def test_ontology_declaration_only_in_a_comment_still_custom(self):
        content = (
            b"@prefix owl: <http://www.w3.org/2002/07/owl#> .\n"
            b"# <http://x/ont> a owl:Ontology .\n"
            b"<http://x/Pump> rdfs:subClassOf [ a owl:Restriction ] .\n"
        )
        assert graphdb_client._contains_custom_mappings(content) is True

    @pytest.mark.parametrize("file_name, expected", [
        ("PLM Core.ttl", False),
        ("PLM Equipment.ttl", False),
        ("PLM Process.ttl", False),
        ("PLM Uom.ttl", False),
    ])
    def test_real_seed_modules_are_core(self, file_name, expected):
        from pathlib import Path
        seed = Path(__file__).resolve().parents[3] / "IDO-PCA RDL" / file_name
        if not seed.is_file():
            pytest.skip(f"seed file not available: {seed}")
        assert graphdb_client._contains_custom_mappings(seed.read_bytes()) is expected

    def test_builder_generated_file_is_custom(self, tmp_path, monkeypatch):
        """A file produced by OntologyService.generate_ontology_file is detected as custom."""
        from unittest.mock import MagicMock
        from app.services.ontology_service import OntologyService
        from app.infrastructure.settings import settings
        monkeypatch.setattr(settings, "ontology_files_dir", str(tmp_path), raising=False)
        db = MagicMock()

        result = OntologyService.generate_ontology_file(
            "Pump mappings",
            [{"classUri": "http://rds.posccaesar.org/ontology/plm/rdl/PCA_1",
              "classLabel": "pump",
              "qualities": [{"uri": "http://rds.posccaesar.org/ontology/plm/rdl/PCA_2", "label": "q"}],
              "activities": []}],
            "user-1", "User One", db,
        )

        content = (tmp_path / result["file_name"]).read_bytes()
        assert graphdb_client._contains_custom_mappings(content) is True


class TestDeleteClassMappingsFromCustomGraphs:
    """GraphDBClient.delete_class_mappings_from_custom_graphs"""

    @pytest.mark.asyncio
    async def test_empty_class_uris_returns_immediately(self):
        mock_query = AsyncMock()
        with patch.object(graphdb_client, "query_sparql", new=mock_query):
            result = await graphdb_client.delete_class_mappings_from_custom_graphs([])

        assert result == {"deleted_class_count": 0, "checked_graphs": 0}
        mock_query.assert_not_called()

    @pytest.mark.asyncio
    async def test_no_custom_graphs_found(self):
        result_data = {"results": {"bindings": []}}
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(return_value=result_data)):
            result = await graphdb_client.delete_class_mappings_from_custom_graphs(["http://c/1"])

        assert result == {"deleted_class_count": 0, "checked_graphs": 0}

    @pytest.mark.asyncio
    async def test_graphs_query_error_treated_as_no_custom_graphs(self):
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(side_effect=Exception("boom"))):
            result = await graphdb_client.delete_class_mappings_from_custom_graphs(["http://c/1"])

        assert result == {"deleted_class_count": 0, "checked_graphs": 0}

    @pytest.mark.asyncio
    async def test_success_deletes_from_custom_graphs(self):
        graphs_result = {"results": {"bindings": [{"g": {"value": "http://example.org/custom"}}]}}
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(return_value=graphs_result)), \
             patch.object(graphdb_client, "update_sparql", new=AsyncMock(return_value=True)) as mock_update:
            result = await graphdb_client.delete_class_mappings_from_custom_graphs(
                ["http://c/1", "http://c/2"]
            )

        assert result == {"deleted_class_count": 2, "checked_graphs": 1}
        mock_update.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_delete_query_error_raises(self):
        graphs_result = {"results": {"bindings": [{"g": {"value": "http://example.org/custom"}}]}}
        with patch.object(graphdb_client, "query_sparql", new=AsyncMock(return_value=graphs_result)), \
             patch.object(graphdb_client, "update_sparql", new=AsyncMock(side_effect=Exception("boom"))):
            with pytest.raises(Exception, match="boom"):
                await graphdb_client.delete_class_mappings_from_custom_graphs(["http://c/1"])


class TestParseBinding:
    """GraphDBClient._parse_binding"""

    def test_parse_binding_extracts_values(self):
        binding = {"uri": {"value": "http://x/1"}, "label": {"value": "Pump"}}
        result = graphdb_client._parse_binding(binding)

        assert result == {"uri": "http://x/1", "label": "Pump"}

    def test_parse_binding_handles_missing_value_key(self):
        binding = {"uri": {}}
        result = graphdb_client._parse_binding(binding)

        assert result == {"uri": ""}

import re
import asyncio
import httpx
import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator, Optional, List, Dict, Any, Set
from app.infrastructure.settings import settings

logger = logging.getLogger(__name__)

# One connection pool is shared by every call. These bound it so a burst of
# validation requests cannot open an unbounded number of connections to GraphDB.
GRAPHDB_MAX_CONNECTIONS = 20
GRAPHDB_MAX_KEEPALIVE_CONNECTIONS = 10
GRAPHDB_KEEPALIVE_EXPIRY_S = 15.0


class GraphDBClient:
    """Client for communicating with GraphDB SPARQL endpoint."""
    
    def __init__(self, base_url: str = settings.GRAPHDB_URL, repository: str = settings.PCA_RDL_REPOSITORY):
        self.base_url = base_url.rstrip("/")
        self.repository = repository
        self.pca_rdl_repository = settings.PCA_RDL_REPOSITORY
        self.timeout = settings.GRAPHDB_TIMEOUT
        self.load_timeout = settings.GRAPHDB_LOAD_TIMEOUT
        self.auth = settings.graphdb_auth
        self._http: Optional[httpx.AsyncClient] = None
        self._http_loop: Optional[asyncio.AbstractEventLoop] = None

    def _get_http(self) -> httpx.AsyncClient:
        """The shared HTTP client, created on first use.

        Keeping one client keeps its connections to GraphDB open, so a request does
        not pay for a new connection and authentication each time. An httpx client
        belongs to the event loop it first ran in; if the running loop is a different
        one (a script that calls ``asyncio.run`` more than once), a new client is made
        and the old one is dropped without being awaited.
        """
        loop = asyncio.get_running_loop()
        if self._http is None or self._http.is_closed or self._http_loop is not loop:
            self._http = httpx.AsyncClient(
                timeout=self.timeout,
                auth=self.auth,
                limits=httpx.Limits(
                    max_connections=GRAPHDB_MAX_CONNECTIONS,
                    max_keepalive_connections=GRAPHDB_MAX_KEEPALIVE_CONNECTIONS,
                    keepalive_expiry=GRAPHDB_KEEPALIVE_EXPIRY_S,
                ),
            )
            self._http_loop = loop
        return self._http

    @asynccontextmanager
    async def _session(self) -> AsyncIterator[httpx.AsyncClient]:
        """Lend the shared client for one call; leaving the block does not close it."""
        yield self._get_http()

    async def aclose(self) -> None:
        """Close the shared client; called once when the application shuts down."""
        client, self._http, self._http_loop = self._http, None, None
        if client is not None and not client.is_closed:
            await client.aclose()
    
    def _get_repo_endpoint(self, repository: Optional[str] = None) -> str:
        repo_name = repository or self.repository
        return f"{self.base_url}/repositories/{repo_name}"

    def _content_type_for_filename(self, filename: str) -> str:
        if filename.lower().endswith(".ttl"):
            return "text/turtle"
        if filename.lower().endswith(".rdf") or filename.lower().endswith(".owl") or filename.lower().endswith(".xml"):
            return "application/rdf+xml"
        return "application/octet-stream"
    
    async def query_sparql(
        self, 
        query: str, 
        repository: Optional[str] = None
    ) -> Dict[str, Any]:
        """Execute a SPARQL SELECT/ASK query against a given repository."""
        try:
            endpoint = self._get_repo_endpoint(repository)
            # POST with the query in the body: a GET carries it in the URL, where GraphDB
            # refuses a request line over about 8 KB.
            async with self._session() as client:
                response = await client.post(
                    endpoint,
                    data={"query": query},
                    headers={"Accept": "application/sparql-results+json"}
                )
                response.raise_for_status()
                return response.json()
        except httpx.HTTPError as e:
            logger.error(f"SPARQL query failed for repository {repository or self.repository}: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error in SPARQL query: {e}")
            raise
    
    async def update_sparql(self, query: str, repository: Optional[str] = None) -> bool:
        """Execute a SPARQL UPDATE query against a given repository."""
        try:
            endpoint = f"{self._get_repo_endpoint(repository)}/statements"
            async with self._session() as client:
                response = await client.post(
                    endpoint,
                    data={"update": query},
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    timeout=self.load_timeout,
                )
                response.raise_for_status()
                return True
        except httpx.HTTPError as e:
            logger.error(f"SPARQL update failed for repository {repository or self.repository}: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error in SPARQL update: {e}")
            raise

    async def repository_exists(self, repository: Optional[str] = None) -> bool:
        """Whether a repository is already provisioned on this GraphDB instance.

        GraphDB's `/rest/repositories` returns a JSON list of repo descriptor
        objects, each with an "id" field — same parsing already proven working
        in Evaluation/ontology_verification_suite.py's check_graphdb_ready().
        """
        repo_name = repository or self.repository
        async with self._session() as client:
            response = await client.get(f"{self.base_url}/rest/repositories")
            response.raise_for_status()
            repo_ids = [r.get("id") for r in response.json()]
            return repo_name in repo_ids

    async def create_repository(self, repository: str, config_ttl: str) -> None:
        """Create a GraphDB repository from a Turtle SAIL repository-config
        document (see backend/app/infrastructure/resources/pca_rdl_repository_config.ttl
        for the OWL2-RL config used to provision pca_rdl)."""
        try:
            async with self._session() as client:
                response = await client.post(
                    f"{self.base_url}/rest/repositories",
                    files={"config": ("repository-config.ttl", config_ttl.encode("utf-8"), "text/turtle")},
                )
                response.raise_for_status()
        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to create repository '{repository}': {e} — response body: {e.response.text}")
            raise
        except httpx.HTTPError as e:
            logger.error(f"Failed to create repository '{repository}': {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error creating repository '{repository}': {e}")
            raise

    async def upload_ontology_file(
        self,
        file_content: bytes,
        filename: str,
        repository: str,
        named_graph: Optional[str] = None,
        source: Optional[str] = None,
    ) -> bool:
        """Upload an ontology file directly into a GraphDB repository."""
        try:
            endpoint = f"{self._get_repo_endpoint(repository)}/statements"
            content_type = self._content_type_for_filename(filename)
            params = {"context": f"<{named_graph}>"} if named_graph else {}
            # Note: source parameter can be used for tracking provenance; currently passed but not required
            async with self._session() as client:
                response = await client.post(
                    endpoint,
                    content=file_content,
                    headers={"Content-Type": content_type},
                    params=params,
                    timeout=self.load_timeout,
                )
                response.raise_for_status()
                return True
        except httpx.HTTPError as e:
            logger.error(f"Failed to upload ontology file {filename} to repository {repository}: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error uploading ontology file {filename}: {e}")
            raise
    
    
    async def get_pca_rdl_classes(self) -> List[Dict[str, str]]:
        """Fetch the equipment classes offered by the ontology builder.

        A label is required, since it is what the administrator reads and searches
        on; the comment is optional, so a class that carries none is still listed.
        """
        query = f"""
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        PREFIX plm: <http://rds.posccaesar.org/ontology/plm/rdl/>
        PREFIX lis: <http://rds.posccaesar.org/ontology/lis14/rdl/>

        SELECT ?uri ?label ?description WHERE {{
            ?uri rdfs:subClassOf lis:InanimatePhysicalObject .
            ?uri rdfs:label ?label .
            OPTIONAL {{ ?uri rdfs:comment ?description . }}
        }}
        ORDER BY ?label
        """
        
        try:
            result = await self.query_sparql(query, repository=self.pca_rdl_repository)
            bindings = result.get("results", {}).get("bindings", [])
            return [self._parse_binding(b) for b in bindings]
        except Exception as e:
            logger.error(f"Failed to fetch PCA RDL classes: {e}")
            return []
    
    async def get_all_pca_qualities(self) -> List[Dict[str, str]]:
        """Fetch all Quality subclasses of PhysicalQuantity from the PCA RDL repository."""
        query = """
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
        PREFIX lis: <http://rds.posccaesar.org/ontology/lis14/rdl/>
        PREFIX rdl: <http://rds.posccaesar.org/ontology/plm/rdl/>
        PREFIX om2: <http://www.ontology-of-units-of-measure.org/resource/om-2/>

        SELECT ?quality ?label ?symbol ?uom ?uomLabel ?uomSymbol WHERE {
            ?quality rdfs:subClassOf lis:PhysicalQuantity .
            ?quality rdfs:label ?label .
            OPTIONAL { ?quality om2:symbol ?symbol . }
            OPTIONAL {
                ?quality rdfs:seeAlso ?uom .
                ?uom rdfs:label ?uomLabel .
                OPTIONAL { ?uom om2:symbol ?uomSymbol . }
            }
        }
        ORDER BY ?label
        """
        try:
            result = await self.query_sparql(query, repository=self.pca_rdl_repository)
            return [self._parse_binding(b) for b in result.get("results", {}).get("bindings", [])]
        except Exception as e:
            logger.error(f"Failed to fetch all PCA qualities: {e}")
            return []

    async def get_all_pca_activities(self) -> List[Dict[str, str]]:
        """Fetch all Activity subclasses from the PCA RDL repository."""
        query = """
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        PREFIX lis: <http://rds.posccaesar.org/ontology/lis14/rdl/>

        SELECT ?activity ?label WHERE {
            ?activity rdfs:subClassOf lis:Activity .
            ?activity rdfs:label ?label .
        }
        ORDER BY ?label
        """
        try:
            result = await self.query_sparql(query, repository=self.pca_rdl_repository)
            return [self._parse_binding(b) for b in result.get("results", {}).get("bindings", [])]
        except Exception as e:
            logger.error(f"Failed to fetch all PCA activities: {e}")
            return []
        
    async def get_all_mapped_classes(self) -> List[str]:
        """Get PCA class URIs with OWL restrictions in custom (non-core) named graphs."""
        query = """
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        PREFIX owl: <http://www.w3.org/2002/07/owl#>
        SELECT DISTINCT ?class WHERE {
            GRAPH ?g {
                ?class rdfs:subClassOf ?r .
                ?r a owl:Restriction .
            }
            FILTER NOT EXISTS {
                GRAPH ?g { ?ontology a owl:Ontology }
            }
        }
        """
        try:
            result = await self.query_sparql(query, repository=self.pca_rdl_repository)
            return [b["class"]["value"] for b in result.get("results", {}).get("bindings", [])]
        except Exception as e:
            logger.error(f"Failed to fetch all mapped classes: {e}")
            return []

    async def get_all_mapped_classes_with_labels(self) -> List[Dict[str, str]]:
        """Get PCA class URIs and their rdfs:labels for classes with custom mappings in GraphDB."""
        query = """
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        PREFIX owl: <http://www.w3.org/2002/07/owl#>
        SELECT DISTINCT ?class ?label WHERE {
            GRAPH ?g {
                ?class rdfs:subClassOf ?r .
                ?r a owl:Restriction .
            }
            FILTER NOT EXISTS {
                GRAPH ?g { ?ontology a owl:Ontology }
            }
            OPTIONAL { ?class rdfs:label ?label . }
        }
        ORDER BY ?label
        """
        try:
            result = await self.query_sparql(query, repository=self.pca_rdl_repository)
            items = []
            for b in result.get("results", {}).get("bindings", []):
                uri = b["class"]["value"]
                label = b["label"]["value"] if "label" in b else uri
                items.append({"classUri": uri, "classLabel": label})
            return items
        except Exception as e:
            logger.error(f"Failed to fetch mapped classes with labels: {e}")
            return []

    async def get_mapped_qualities_for_class(self, class_uri: str) -> List[Dict[str, str]]:
        """Fetch the qualities a stored template maps for a class.

        Returns the qualities explicitly selected for this class or for one of its
        named superclasses, and nothing broader or narrower. The upward walk over
        named classes stays outside ``GRAPH`` so a restriction stored against a
        parent class still applies; ``isIRI`` keeps it to named classes, because
        the anonymous restriction nodes are what carry quality-hierarchy
        entailments. The restriction itself must be asserted inside a template
        graph, which is what stops a broader quality from being reported merely
        because another class selected it.

        Labels, symbols and units are read outside the graph scope on purpose:
        they live in the reference ontology, and ``rdfs:seeAlso`` is entailed from
        the PCA unit subproperties rather than asserted anywhere.
        """
        query = f"""
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        PREFIX owl: <http://www.w3.org/2002/07/owl#>
        PREFIX lis: <http://rds.posccaesar.org/ontology/lis14/rdl/>
        PREFIX om2: <http://www.ontology-of-units-of-measure.org/resource/om-2/>

        SELECT DISTINCT ?quality ?label ?symbol ?uom ?uomLabel ?uomSymbol WHERE {{
            <{class_uri}> rdfs:subClassOf* ?mappedClass .
            FILTER(isIRI(?mappedClass))

            GRAPH ?g {{
                ?mappedClass rdfs:subClassOf ?r .
                ?r a owl:Restriction .
                ?r owl:onProperty lis:hasQuality .
                ?r owl:someValuesFrom ?quality .
            }}
            FILTER NOT EXISTS {{
                GRAPH ?g {{ ?ontology a owl:Ontology }}
            }}

            ?quality rdfs:label ?label .
            OPTIONAL {{ ?quality om2:symbol ?symbol . }}
            OPTIONAL {{
                ?quality rdfs:seeAlso ?uom .
                ?uom rdfs:label ?uomLabel .
                OPTIONAL {{ ?uom om2:symbol ?uomSymbol . }}
            }}
        }} ORDER BY ?label
        """
        try:
            result = await self.query_sparql(query, repository=self.pca_rdl_repository)
            return [self._parse_binding(b) for b in result.get("results", {}).get("bindings", [])]
        except Exception as e:
            logger.error(f"Failed to fetch mapped qualities for {class_uri}: {e}")
            return []

    async def get_mapped_activities_for_class(self, class_uri: str) -> List[Dict[str, str]]:
        """Fetch the activities a stored template maps for a class.

        Mirrors :meth:`get_mapped_qualities_for_class`: the activities explicitly
        selected for this class or for one of its named superclasses, with nothing
        broader or narrower added by reasoning. The label is read outside the
        graph scope because it lives in the reference ontology.
        """
        query = f"""
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        PREFIX owl: <http://www.w3.org/2002/07/owl#>
        PREFIX lis: <http://rds.posccaesar.org/ontology/lis14/rdl/>

        SELECT DISTINCT ?activity ?label WHERE {{
            <{class_uri}> rdfs:subClassOf* ?mappedClass .
            FILTER(isIRI(?mappedClass))

            GRAPH ?g {{
                ?mappedClass rdfs:subClassOf ?r .
                ?r a owl:Restriction .
                ?r owl:onProperty lis:participantIn .
                ?r owl:someValuesFrom ?activity .
            }}
            FILTER NOT EXISTS {{
                GRAPH ?g {{ ?ontology a owl:Ontology }}
            }}

            ?activity rdfs:label ?label .
        }} ORDER BY ?label
        """
        try:
            result = await self.query_sparql(query, repository=self.pca_rdl_repository)
            return [self._parse_binding(b) for b in result.get("results", {}).get("bindings", [])]
        except Exception as e:
            logger.error(f"Failed to fetch mapped activities for {class_uri}: {e}")
            return []

    async def get_named_graphs(self) -> List[Dict[str, str]]:
        """Fetch all named graphs from pca_rdl and classify as core or custom."""
        graphs_query = """
        SELECT DISTINCT ?g WHERE {
            GRAPH ?g { ?s ?p ?o }
        }
        """

        core_graphs_query = """
        PREFIX owl: <http://www.w3.org/2002/07/owl#>
        SELECT DISTINCT ?g WHERE {
            GRAPH ?g { ?o a owl:Ontology }
        }
        """

        try:
            result = await self.query_sparql(graphs_query, repository=self.pca_rdl_repository)
            all_graphs = [b["g"]["value"] for b in result.get("results", {}).get("bindings", [])]

            core_result = await self.query_sparql(core_graphs_query, repository=self.pca_rdl_repository)
            core_graph_uris = {b["g"]["value"] for b in core_result.get("results", {}).get("bindings", [])}

            return [
                {"named_graph": g, "type": "core" if g in core_graph_uris else "custom"}
                for g in all_graphs
            ]
        except Exception as e:
            logger.error(f"Failed to fetch named graphs: {e}")
            return []
    
    async def get_pca_rdl_module_versions(self) -> List[Dict[str, str]]:
        """Query each PCA RDL ontology module (core, process, equipment, uom, ...)
        for its owl:versionInfo, one row per named graph. The module name is the
        last path segment of its ontology URI, e.g.
        http://rds.posccaesar.org/ontology/plm/ont/equipment -> "equipment".
        """
        query = """
        PREFIX owl: <http://www.w3.org/2002/07/owl#>

        SELECT ?o ?version WHERE {
            GRAPH ?g {
                ?o a owl:Ontology .
                OPTIONAL { ?o owl:versionInfo ?version . }
            }
        }
        """
        try:
            result = await self.query_sparql(query, repository=self.pca_rdl_repository)
            bindings = result.get("results", {}).get("bindings", [])
            modules: Dict[str, str] = {}
            for b in bindings:
                uri = b.get("o", {}).get("value", "")
                if not uri:
                    continue
                name = uri.rstrip("/").rsplit("/", 1)[-1]
                modules[name] = b.get("version", {}).get("value", "")
            return [{"name": name, "version": modules[name]} for name in sorted(modules)]
        except Exception as e:
            logger.error(f"Failed to fetch PCA RDL module versions: {e}")
            return []

    @staticmethod
    def join_module_versions(modules: List[Dict[str, str]]) -> str:
        """"name:version, name:version, ..." — the single combined ontology-version
        value used everywhere a document/export/status needs one string (admin
        ontology status, document_history.ontology_version, pca_rdl_ontology_version)."""
        return ", ".join(f"{m['name']}:{m['version']}" for m in modules)

    async def get_pca_rdl_core_version(self) -> str:
        """Combined ontology-version string across all PCA RDL modules — see
        join_module_versions(). Falls back to settings.ontology_version if GraphDB
        has no owl:Ontology declarations (e.g. nothing loaded yet)."""
        modules = await self.get_pca_rdl_module_versions()
        if not modules:
            return settings.ontology_version
        return self.join_module_versions(modules)

    async def get_pca_rdl_ontology_status(self) -> Dict[str, Any]:
        """Query PCA RDL ontology for class, quality, and activity (potential) counts."""
        def _extract_count(result: Dict[str, Any]) -> int:
            try:
                return int(result["results"]["bindings"][0]["count"]["value"])
            except (KeyError, IndexError, ValueError):
                return 0

        # Count equipment classes (labelled subclasses of InanimatePhysicalObject).
        # Same criterion as get_pca_rdl_classes, so the figure the status endpoint
        # reports is the number of classes the builder actually lists.
        pca_class_count_query = """
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        PREFIX lis: <http://rds.posccaesar.org/ontology/lis14/rdl/>
        PREFIX plm: <http://rds.posccaesar.org/ontology/plm/rdl/>
        SELECT (COUNT(DISTINCT ?c) AS ?count)
        WHERE {
            ?c rdfs:subClassOf lis:InanimatePhysicalObject .
            ?c rdfs:label ?label .
        }
        """

        # Count qualities (PhysicalQuantity subclasses)
        pca_qualities_query = """
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        PREFIX lis: <http://rds.posccaesar.org/ontology/lis14/rdl/>
        SELECT (COUNT(DISTINCT ?q) AS ?count)
        WHERE {
            ?q rdfs:subClassOf lis:PhysicalQuantity .
            ?q rdfs:label ?label .
        }
        """

        # Count activities (Activity subclasses)
        pca_activities_query = """
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        PREFIX lis: <http://rds.posccaesar.org/ontology/lis14/rdl/>
        SELECT (COUNT(DISTINCT ?a) AS ?count)
        WHERE {
            ?a rdfs:subClassOf lis:Activity .
            ?a rdfs:label ?label .
        }
        """

        try:
            pca_class_count = _extract_count(await self.query_sparql(pca_class_count_query, repository=self.pca_rdl_repository))
            qualities_count = _extract_count(await self.query_sparql(pca_qualities_query, repository=self.pca_rdl_repository))
            activities_count = _extract_count(await self.query_sparql(pca_activities_query, repository=self.pca_rdl_repository))
            pca_version = await self.get_pca_rdl_core_version()

            return {
                "status": "ready" if pca_class_count > 0 else "empty",
                "pca_rdl_version": pca_version,
                "pca_class_count": pca_class_count,
                "qualities_count": qualities_count,
                "activities_count": activities_count,
            }
        except Exception as e:
            logger.error(f"Failed to get PCA RDL ontology status: {e}")
            return {
                "status": "unavailable",
                "pca_rdl_version": "-",
                "pca_class_count": 0,
                "qualities_count": 0,
                "activities_count": 0,
                "error": str(e),
            }

    async def get_custom_ontology_status(self, named_graph_uri: str, repository: Optional[str] = None) -> Dict[str, Any]:
        """Get class/quality/activity counts for a custom named graph."""
        repo = repository or self.pca_rdl_repository

        def _extract_count(result: Dict[str, Any]) -> int:
            try:
                return int(result["results"]["bindings"][0]["count"]["value"])
            except (KeyError, IndexError, ValueError):
                return 0

        classes_query = f"""
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        PREFIX owl: <http://www.w3.org/2002/07/owl#>
        SELECT (COUNT(DISTINCT ?class) AS ?count) WHERE {{
            GRAPH <{named_graph_uri}> {{
                ?class rdfs:subClassOf ?r .
                ?r a owl:Restriction .
            }}
        }}
        """
        qualities_query = f"""
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        PREFIX owl: <http://www.w3.org/2002/07/owl#>
        PREFIX lis: <http://rds.posccaesar.org/ontology/lis14/rdl/>
        SELECT (COUNT(DISTINCT ?quality) AS ?count) WHERE {{
            GRAPH <{named_graph_uri}> {{
                ?class rdfs:subClassOf ?r .
                ?r a owl:Restriction .
                ?r owl:onProperty lis:hasQuality .
                ?r owl:someValuesFrom ?quality .
            }}
        }}
        """
        activities_query = f"""
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        PREFIX owl: <http://www.w3.org/2002/07/owl#>
        PREFIX lis: <http://rds.posccaesar.org/ontology/lis14/rdl/>
        SELECT (COUNT(DISTINCT ?activity) AS ?count) WHERE {{
            GRAPH <{named_graph_uri}> {{
                ?class rdfs:subClassOf ?r .
                ?r a owl:Restriction .
                ?r owl:onProperty lis:participantIn .
                ?r owl:someValuesFrom ?activity .
            }}
        }}
        """
        try:
            classes_count = _extract_count(await self.query_sparql(classes_query, repository=repo))
            qualities_count = _extract_count(await self.query_sparql(qualities_query, repository=repo))
            activities_count = _extract_count(await self.query_sparql(activities_query, repository=repo))
            return {
                "status": "ready" if classes_count > 0 else "empty",
                "classes_count": classes_count,
                "qualities_count": qualities_count,
                "activities_count": activities_count,
            }
        except Exception as e:
            logger.error(f"Failed to get custom ontology status for {named_graph_uri}: {e}")
            return {
                "status": "unavailable",
                "error": str(e),
                "classes_count": 0,
                "qualities_count": 0,
                "activities_count": 0,
            }

    @staticmethod
    def _uri_variants(uri: str) -> List[str]:
        """Scheme (http/https) and trailing-slash variants of a URI, for tolerant matching."""
        stripped = uri[:-1] if uri.endswith('/') else uri
        bases = {stripped, stripped + '/'}
        variants = set()
        for base in bases:
            variants.add(base)
            if base.startswith('http://'):
                variants.add('https://' + base[len('http://'):])
            elif base.startswith('https://'):
                variants.add('http://' + base[len('https://'):])
        return list(variants)

    async def verify_uri_exists(self, uris: List[str]) -> Dict[str, bool]:
        """Verify if URIs exist in the PCA RDL repository as subject or object.

        Tolerant of http/https scheme and trailing-slash differences: each input
        URI is checked against all such variants before being reported as missing.
        """
        if not uris:
            return {}

        variant_map: Dict[str, List[str]] = {uri: self._uri_variants(uri) for uri in uris}
        all_variants = sorted({v for variants in variant_map.values() for v in variants})

        try:
            uri_list = " ".join(f"<{v}>" for v in all_variants)
            # Check both subject and object positions — many PCA RDL URIs (e.g. UoM,
            # quality superclasses) appear only as objects in rdfs:subClassOf triples.
            query = f"""
                    SELECT DISTINCT ?uri WHERE {{
                        VALUES ?uri {{ {uri_list} }}
                        {{ ?uri ?p ?o }} UNION {{ ?s ?p ?uri }}
                    }}
                    """
            result = await self.query_sparql(query, repository=self.pca_rdl_repository)
            existing = {
                binding["uri"]["value"]
                for binding in result.get("results", {}).get("bindings", [])
            }
            return {
                uri: any(v in existing for v in variants)
                for uri, variants in variant_map.items()
            }
        except Exception as e:
            logger.error(f"Failed to verify URIs: {e}")
            raise

    async def check_class_property_applicability(
        self,
        quality_pairs: List[tuple],
        activity_pairs: List[tuple],
    ) -> Dict[str, set]:
        """
        For each (class_uri, property_uri) pair, verify whether the PCA RDL class
        has a direct owl:someValuesFrom restriction for that quality or activity.
        Raises on GraphDB failure so callers can detect unavailability.
        """
        valid_qualities: set = set()
        valid_activities: set = set()

        if quality_pairs:
            values_block = " ".join(f"(<{c}> <{q}>)" for c, q in quality_pairs)
            query = f"""
            PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
            PREFIX owl: <http://www.w3.org/2002/07/owl#>
            PREFIX lis: <http://rds.posccaesar.org/ontology/lis14/rdl/>

            SELECT DISTINCT ?class ?quality WHERE {{
                VALUES (?class ?quality) {{ {values_block} }}
                ?class rdfs:subClassOf ?r .
                ?r a owl:Restriction .
                ?r owl:onProperty lis:hasQuality .
                ?r owl:someValuesFrom ?quality .
            }}
            """
            result = await self.query_sparql(query, repository=self.pca_rdl_repository)
            for b in result.get("results", {}).get("bindings", []):
                valid_qualities.add((b["class"]["value"], b["quality"]["value"]))

        if activity_pairs:
            values_block = " ".join(f"(<{c}> <{a}>)" for c, a in activity_pairs)
            query = f"""
            PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
            PREFIX owl: <http://www.w3.org/2002/07/owl#>
            PREFIX lis: <http://rds.posccaesar.org/ontology/lis14/rdl/>

            SELECT DISTINCT ?class ?activity WHERE {{
                VALUES (?class ?activity) {{ {values_block} }}
                ?class rdfs:subClassOf ?r .
                ?r a owl:Restriction .
                ?r owl:onProperty lis:participantIn .
                ?r owl:someValuesFrom ?activity .
            }}
            """
            result = await self.query_sparql(query, repository=self.pca_rdl_repository)
            for b in result.get("results", {}).get("bindings", []):
                valid_activities.add((b["class"]["value"], b["activity"]["value"]))

        return {"valid_qualities": valid_qualities, "valid_activities": valid_activities}


    @staticmethod
    def _extract_class_uris_from_ttl(content: bytes) -> List[str]:
        """Extract PCA RDL class URIs (plm: namespace) from Turtle file content."""
        text = content.decode("utf-8", errors="replace")
        uris: Set[str] = set()

        # Strip single-line comments so we don't match URIs inside them
        text_no_comments = re.sub(r'#[^\n]*', '', text)

        # Build prefix map from @prefix declarations
        prefix_map: Dict[str, str] = {}
        for m in re.finditer(r'@prefix\s+(\w*):\s*<([^>]+)>\s*\.', text_no_comments):
            prefix_map[m.group(1)] = m.group(2)

        # Collect all full angle-bracket URIs in the plm/rdl namespace
        for m in re.finditer(r'<(https?://rds\.posccaesar\.org/ontology/plm/rdl/[^>]+)>', text_no_comments):
            uris.add(m.group(1))

        # Expand prefixed names whose base maps to plm/rdl
        for prefix, base in prefix_map.items():
            if 'posccaesar.org/ontology/plm/rdl' not in base:
                continue
            for m in re.finditer(rf'\b{re.escape(prefix)}:([A-Za-z0-9_\-]+)', text_no_comments):
                uris.add(f"{base}{m.group(1)}")

        return list(uris)

    @staticmethod
    def _contains_custom_mappings(content: bytes) -> bool:
        """Whether this Turtle file is a custom-mapping file: it uses OWL restriction
        triples (e.g. `<class> rdfs:subClassOf [ a owl:Restriction ; ... ]`) AND carries
        no `owl:Ontology` declaration. Core PCA RDL modules always declare one, and some
        of them (PLM Equipment, PLM Uom) use restrictions in their own axioms, so
        restrictions alone don't identify a custom file; the builder's generated files
        never declare one. This is the same `owl:Ontology` test get_named_graphs() and
        delete_class_mappings_from_custom_graphs() use to tell core graphs from custom
        ones. Only custom-mapping files should trigger the pre-upload cleanup of matching
        classes in existing custom named graphs — a core ontology reload must never
        touch other companies' custom mappings.
        """
        text = content.decode("utf-8", errors="replace")
        # A '#' only starts a Turtle comment at the start of a line or after
        # whitespace — inside a URI like owl#Restriction it's immediately preceded
        # by a non-space character, so (unlike _extract_class_uris_from_ttl's
        # cruder stripping) this must not treat that '#' as a comment marker.
        text_no_comments = re.sub(r'(?<!\S)#[^\n]*', '', text)

        def prefixes_for(namespace: str, conventional: str) -> Set[str]:
            found = {
                m.group(1)
                for m in re.finditer(rf'@prefix\s+(\w*):\s*<{re.escape(namespace)}>\s*\.', text_no_comments)
            }
            found.add(conventional)  # conventional alias, used even without an explicit @prefix line
            return found

        owl_ns = "http://www.w3.org/2002/07/owl#"
        rdf_ns = "http://www.w3.org/1999/02/22-rdf-syntax-ns#"
        owl_prefixes = prefixes_for(owl_ns, "owl")
        rdf_prefixes = prefixes_for(rdf_ns, "rdf")

        def owl_term(local: str) -> str:
            alternatives = [re.escape(f"<{owl_ns}{local}>")]
            alternatives += [rf'\b{re.escape(p)}:{local}\b' for p in owl_prefixes]
            return "(?:" + "|".join(alternatives) + ")"

        has_restriction = re.search(owl_term("Restriction"), text_no_comments) is not None

        # `<x> a owl:Ontology`, `<x> rdf:type owl:Ontology` (the form the PLM seed modules
        # use), or either with full IRIs.
        type_predicate = "(?:" + "|".join(
            [r'(?<![\w:])a', re.escape(f"<{rdf_ns}type>")]
            + [rf'\b{re.escape(p)}:type' for p in rdf_prefixes]
        ) + ")"
        declares_ontology = re.search(
            rf'{type_predicate}\s+{owl_term("Ontology")}', text_no_comments
        ) is not None

        return has_restriction and not declares_ontology

    async def delete_class_mappings_from_custom_graphs(self, class_uris: List[str]) -> Dict[str, Any]:
        """Delete OWL restriction triples for the given class URIs from all custom named graphs.

        Removes both the subClassOf → blank-node triple and all properties of that blank node.
        Skips graphs that contain an owl:Ontology declaration (core graphs).
        """
        if not class_uris:
            return {"deleted_class_count": 0, "checked_graphs": 0}

        # Discover custom named graphs first so we can report the count
        graphs_query = """
        PREFIX owl: <http://www.w3.org/2002/07/owl#>
        SELECT DISTINCT ?g WHERE {
            GRAPH ?g { ?s ?p ?o }
            FILTER NOT EXISTS { GRAPH ?g { ?ont a owl:Ontology } }
        }
        """
        try:
            result = await self.query_sparql(graphs_query, repository=self.pca_rdl_repository)
            custom_graphs = [b["g"]["value"] for b in result.get("results", {}).get("bindings", [])]
        except Exception as e:
            logger.error(f"Failed to list custom named graphs for cleanup: {e}")
            custom_graphs = []

        if not custom_graphs:
            return {"deleted_class_count": 0, "checked_graphs": 0}

        values_clause = " ".join(f"<{uri}>" for uri in class_uris)
        delete_query = f"""
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        PREFIX owl: <http://www.w3.org/2002/07/owl#>

        DELETE {{
            GRAPH ?g {{
                ?class rdfs:subClassOf ?bn .
                ?bn ?p ?o .
            }}
        }}
        WHERE {{
            GRAPH ?g {{
                ?class rdfs:subClassOf ?bn .
                ?bn ?p ?o .
            }}
            VALUES ?class {{ {values_clause} }}
            FILTER NOT EXISTS {{ GRAPH ?g {{ ?ont a owl:Ontology }} }}
        }}
        """
        try:
            await self.update_sparql(delete_query, repository=self.pca_rdl_repository)
        except Exception as e:
            logger.error(f"Failed to delete class mappings from custom graphs: {e}")
            raise

        return {"deleted_class_count": len(class_uris), "checked_graphs": len(custom_graphs)}

    @staticmethod
    def _parse_binding(binding: Dict[str, Any]) -> Dict[str, str]:
        """Parse a SPARQL binding."""
        return {
            key: value.get("value", "")
            for key, value in binding.items()
        }


# Global client instance
graphdb_client = GraphDBClient()
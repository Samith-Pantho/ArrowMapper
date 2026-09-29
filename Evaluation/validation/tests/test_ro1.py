from __future__ import annotations

import os
import shutil
import sys
import time
import unittest
from unittest import mock
from pathlib import Path
from types import SimpleNamespace

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
EVALUATION_ROOT = PACKAGE_ROOT.parent
REPO_ROOT = EVALUATION_ROOT.parent
WORK_ROOT = PACKAGE_ROOT / "tests" / "_work_ro1"
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.ro1 import (
    EXPECTED_POPULATION,
    HAS_QUALITY,
    PARTICIPANT_IN,
    build_registered_cases,
    evaluate_generated_graph,
    expected_graph,
    expected_restrictions,
    load_population,
    parse_turtle,
    registered_seed_book,
    structural_violations,
)
from validation.common.ro1_api import Ro1ApiClient, validate_graphdb_url
from validation.common.ro1_tools import (
    compare_robot_conversion,
    inspect_reasoned_graph,
    mutate_turtle,
    robot_command,
    run_robot_pipeline,
    scan_oops,
)


class Ro1PopulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.population, cls.oracle = load_population(REPO_ROOT)
        cls.seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro1")
        cls.cases = build_registered_cases(cls.population, cls.seeds)

    def test_pinned_population_matches_registration(self) -> None:
        self.assertEqual(self.population.counts, EXPECTED_POPULATION)

    def test_registered_matrix_has_all_classes_and_seeds(self) -> None:
        self.assertEqual(len(self.cases), 234 * 15)
        self.assertEqual(len({case.seed for case in self.cases}), 15)
        self.assertEqual(len({case.class_uri for case in self.cases}), 234)

    def test_registered_matrix_covers_every_filler(self) -> None:
        qualities = {term.uri for case in self.cases for term in case.qualities}
        activities = {term.uri for case in self.cases for term in case.activities}
        self.assertEqual(qualities, {term.uri for term in self.population.qualities})
        self.assertEqual(activities, {term.uri for term in self.population.activities})

    def test_source_oracle_traverses_named_superclasses(self) -> None:
        compressor = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100001002"
        artefact = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100001001"
        self.assertIn(artefact, self.oracle.transitive_superclasses(compressor))

    def test_expected_graph_satisfies_all_core_oracles(self) -> None:
        case = self.cases[0]
        result = evaluate_generated_graph(case, expected_graph(case), self.population)
        self.assertTrue(result["pass"])
        self.assertEqual(result["quality"]["precision"], 1.0)
        self.assertEqual(result["quality"]["recall"], 1.0)
        self.assertEqual(result["activity"]["precision"], 1.0)
        self.assertEqual(result["activity"]["recall"], 1.0)

    def test_expected_restrictions_use_both_registered_predicates(self) -> None:
        restrictions = expected_restrictions(self.cases[0])
        self.assertIn(HAS_QUALITY, {item[0] for item in restrictions})
        self.assertIn(PARTICIPANT_IN, {item[0] for item in restrictions})


class Ro1MutationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.population, _ = load_population(REPO_ROOT)
        seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro1")
        cls.case = build_registered_cases(cls.population, seeds)[0]

    def setUp(self) -> None:
        shutil.rmtree(WORK_ROOT, ignore_errors=True)
        WORK_ROOT.mkdir(parents=True)
        self.source = WORK_ROOT / "source.ttl"
        expected_graph(self.case).serialize(destination=self.source, format="turtle")

    def tearDown(self) -> None:
        shutil.rmtree(WORK_ROOT, ignore_errors=True)

    def test_wrong_property_mutation_is_detected_locally(self) -> None:
        target = mutate_turtle(self.source, WORK_ROOT / "wrong.ttl", "wrong_property")
        result = evaluate_generated_graph(self.case, parse_turtle(target.read_bytes()), self.population)
        self.assertFalse(result["pass"])
        self.assertTrue(
            any(item["type"] == "predicate_filler_signature" for item in result["structural_violations"])
        )

    def test_missing_filler_mutation_is_detected_locally(self) -> None:
        from rdflib.namespace import OWL

        target = mutate_turtle(self.source, WORK_ROOT / "missing.ttl", "missing_filler")
        mutated = parse_turtle(target.read_bytes())
        violations = structural_violations(
            mutated,
            equipment_uris={term.uri for term in self.population.equipment_classes},
            quality_uris={term.uri for term in self.population.qualities},
            activity_uris={term.uri for term in self.population.activities},
        )
        self.assertTrue(any(item["type"] == "filler_cardinality" for item in violations))
        properties = set(mutated.objects(None, OWL.onProperty))
        self.assertTrue(
            any(
                all(
                    mutated.value(restriction, OWL.someValuesFrom) is None
                    for restriction in mutated.subjects(OWL.onProperty, property_uri)
                )
                for property_uri in properties
            )
        )

    def test_wrong_filler_category_mutation_targets_the_quality_restriction(self) -> None:
        """An activity URI in a hasQuality restriction must break the signature."""
        replacement = self.case.activities[0].uri
        target = mutate_turtle(
            self.source,
            WORK_ROOT / "category.ttl",
            "wrong_filler_category",
            replacement_uri=replacement,
        )
        mutated = parse_turtle(target.read_bytes())
        violations = structural_violations(
            mutated,
            equipment_uris={term.uri for term in self.population.equipment_classes},
            quality_uris={term.uri for term in self.population.qualities},
            activity_uris={term.uri for term in self.population.activities},
        )
        self.assertTrue(
            any(item["type"] == "predicate_filler_signature" for item in violations),
            "an activity filler under hasQuality must violate the registered signature",
        )
        from rdflib import URIRef
        from rdflib.namespace import OWL

        mutated_quality_fillers = {
            str(filler)
            for restriction in mutated.subjects(OWL.onProperty, URIRef(HAS_QUALITY))
            for filler in mutated.objects(restriction, OWL.someValuesFrom)
        }
        self.assertIn(replacement, mutated_quality_fillers)

    def test_wrong_filler_category_mutation_requires_a_replacement(self) -> None:
        with self.assertRaises(Exception):
            mutate_turtle(self.source, WORK_ROOT / "category2.ttl", "wrong_filler_category")

    def test_malformed_iri_mutation_leaves_the_registered_namespace(self) -> None:
        """A relative reference either fails to load or resolves outside PCA RDL."""
        target = mutate_turtle(self.source, WORK_ROOT / "malformed.ttl", "malformed_iri")
        self.assertIn("not a registered iri", target.read_text(encoding="utf-8"))
        try:
            mutated = parse_turtle(target.read_bytes())
        except Exception:
            return  # A strict parser rejecting the document is also detection.
        from rdflib.namespace import OWL

        fillers = {str(value) for value in mutated.objects(None, OWL.someValuesFrom)}
        self.assertTrue(
            any(
                not value.startswith("http://rds.posccaesar.org/ontology/plm/rdl/")
                for value in fillers
            ),
            "the mutated filler must not remain inside the registered namespace",
        )

    def test_unknown_mutation_is_rejected(self) -> None:
        with self.assertRaises(Exception):
            mutate_turtle(self.source, WORK_ROOT / "nope.ttl", "not_a_registered_mutation")

    def test_reasoned_graph_summary_checks_entailment_and_unsatisfiable_classes(self) -> None:
        reasoned = WORK_ROOT / "reasoned.owl"
        expected_graph(self.case).serialize(destination=reasoned, format="xml")
        result = inspect_reasoned_graph(
            reasoned,
            class_uri=self.case.class_uri,
            expected=expected_restrictions(self.case),
        )
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["entailment"]["recall"], 1.0)
        self.assertEqual(result["unsatisfiable_named_classes"], [])

    def test_robot_absence_is_incomplete_not_pass(self) -> None:
        result = run_robot_pipeline(
            generated_file=self.source,
            pinned_inputs=[],
            output_dir=WORK_ROOT / "robot",
            rules=[],
        )
        if robot_command() is None:
            self.assertEqual(result["status"], "incomplete")

    def test_oops_integration_parses_a_mocked_service_response(self) -> None:
        response = mock.MagicMock()
        response.status = 200
        response.headers = {"content-type": "application/xml"}
        response.read.return_value = (
            b'<oops:OOPSResponse xmlns:oops="http://www.oeg-upm.net/oops">'
            b"<oops:Pitfall><oops:Code>P08</oops:Code></oops:Pitfall>"
            b"<oops:Pitfall><oops:Code>P22</oops:Code></oops:Pitfall>"
            b"</oops:OOPSResponse>"
        )
        opened = mock.MagicMock()
        opened.return_value.__enter__.return_value = response
        output = WORK_ROOT / "oops.xml"
        with mock.patch.dict(os.environ, {"ARROWMAPPER_RO1_OOPS": "1"}), mock.patch(
            "validation.common.ro1_tools.urllib.request.urlopen", opened
        ):
            result = scan_oops(self.source, output)
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["pitfall_codes"], ["P08", "P22"])
        self.assertTrue(output.is_file())
        request = opened.call_args.args[0]
        self.assertEqual(request.headers["Content-type"], "application/xml; charset=UTF-8")
        self.assertIn(b"<OOPSRequest>", request.data)
        self.assertIn(b"<![CDATA[", request.data)
        self.assertIn(b"<rdf:RDF", request.data)

    def test_oops_service_error_is_not_recorded_as_a_clean_scan(self) -> None:
        response = mock.MagicMock()
        response.status = 200
        response.headers = {"content-type": "application/xml"}
        response.read.return_value = (
            b'<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
            b'<rdf:Description rdf:about="http://www.oeg-upm.net/oops/unexpected_error">'
            b"<title>OOPS! something went wrong.</title></rdf:Description></rdf:RDF>"
        )
        opened = mock.MagicMock()
        opened.return_value.__enter__.return_value = response
        with mock.patch.dict(os.environ, {"ARROWMAPPER_RO1_OOPS": "1"}), mock.patch(
            "validation.common.ro1_tools.urllib.request.urlopen", opened
        ):
            result = scan_oops(self.source, WORK_ROOT / "oops-error.xml")
        self.assertEqual(result["status"], "incomplete")
        self.assertIn("unexpected_error", result["error"])

    def test_robot_conversion_ignores_only_added_owl_declarations(self) -> None:
        from rdflib import Graph, URIRef
        from rdflib.namespace import OWL, RDF

        converted = WORK_ROOT / "converted.owl"
        graph = Graph().parse(self.source, format="turtle")
        graph.add((URIRef(self.case.class_uri), RDF.type, OWL.Class))
        graph.serialize(destination=converted, format="xml")
        result = compare_robot_conversion(self.source, converted)
        self.assertIsNone(result["error"])
        self.assertTrue(result["isomorphic"])


class Ro1GuardTests(unittest.TestCase):
    def test_graphdb_guard_accepts_validation_port(self) -> None:
        self.assertEqual(
            validate_graphdb_url(
                "http://localhost:7300", {"ARROWMAPPER_VALIDATION_GRAPHDB_PORT": "7300"}
            ),
            "http://localhost:7300",
        )

    def test_graphdb_guard_rejects_production_port_and_remote_host(self) -> None:
        with self.assertRaises(Exception):
            validate_graphdb_url(
                "http://localhost:7200", {"ARROWMAPPER_VALIDATION_GRAPHDB_PORT": "7300"}
            )
        with self.assertRaises(Exception):
            validate_graphdb_url(
                "http://example.com:7300", {"ARROWMAPPER_VALIDATION_GRAPHDB_PORT": "7300"}
            )

    @staticmethod
    def _bare_client(session, *, token="old", refresh_token=None):
        client = object.__new__(Ro1ApiClient)
        client.api_url = "http://localhost:8100"
        client.timeout = 60.0
        client.session = session
        client.token = token
        client.refresh_token = refresh_token
        client._token_expires_at = None
        client._refresh_expires_at = None
        client._fixture_account = None
        client.login_count = 1
        client.token_refresh_count = 0
        client.failed_token_refresh_count = 0
        client.unexpected_401_count = 0
        return client

    def test_authenticated_request_relogs_once_after_401(self) -> None:
        responses = [SimpleNamespace(status_code=401), SimpleNamespace(status_code=200)]

        class Session:
            def __init__(self) -> None:
                self.headers = []

            def request(self, _method, _url, *, headers, **_kwargs):
                self.headers.append(headers)
                return responses.pop(0)

        client = self._bare_client(Session())

        def relogin():
            client.token = "new"
            client.login_count += 1
            return {"email": "admin@example.test", "role": "admin"}

        client.login_fixture_admin = relogin
        response = client._api_request("GET", "/protected")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(client.reauthentication_count, 1)
        self.assertEqual(client.unexpected_401_count, 1)
        self.assertEqual(client.token_refresh_count, 0)
        self.assertEqual(client.session.headers[0]["Authorization"], "Bearer old")
        self.assertEqual(client.session.headers[1]["Authorization"], "Bearer new")

    def test_expiring_token_is_renewed_through_the_refresh_endpoint(self) -> None:
        """A stale access token must use /auth/refresh, not the fixture password."""

        class Session:
            def __init__(self) -> None:
                self.posts = []

            def post(self, url, *, json, **_kwargs):
                self.posts.append((url, json))
                return SimpleNamespace(
                    status_code=200,
                    json=lambda: {"access_token": "renewed", "refresh_token": "r2"},
                )

        session = Session()
        client = self._bare_client(session, refresh_token="r1")
        client._token_expires_at = time.time() - 1  # already expired
        client.login_fixture_admin = lambda: self.fail("must not re-authenticate")

        client._ensure_authenticated()

        self.assertEqual(client.token, "renewed")
        self.assertEqual(client.refresh_token, "r2")
        self.assertEqual(client.token_refresh_count, 1)
        self.assertEqual(client.reauthentication_count, 0)
        self.assertEqual(session.posts[0][0], "http://localhost:8100/api/v1/auth/refresh")
        self.assertEqual(session.posts[0][1], {"current_token": "r1"})

    def test_rejected_refresh_falls_back_to_a_full_login(self) -> None:
        class Session:
            def post(self, _url, *, json, **_kwargs):  # noqa: ARG002
                return SimpleNamespace(status_code=401, json=lambda: {})

        client = self._bare_client(Session(), refresh_token="stale")
        client._token_expires_at = time.time() - 1
        logins = []

        def relogin():
            logins.append(True)
            client.token = "fresh"
            client.login_count += 1
            return {"email": "admin@example.test", "role": "admin"}

        client.login_fixture_admin = relogin
        client._ensure_authenticated()

        self.assertEqual(logins, [True])
        self.assertEqual(client.token, "fresh")
        self.assertEqual(client.token_refresh_count, 0)
        self.assertEqual(client.failed_token_refresh_count, 1)

    def test_graphdb_retries_a_transient_server_error(self) -> None:
        responses = [
            SimpleNamespace(status_code=500, text="memory pressure"),
            SimpleNamespace(status_code=200, text="ok"),
        ]

        class Session:
            def post(self, *_args, **_kwargs):
                return responses.pop(0)

        client = object.__new__(Ro1ApiClient)
        client.timeout = 60.0
        client.session = Session()
        client.graphdb_url = "http://localhost:7300"
        client.repository = "pca_rdl_validation_test"
        with mock.patch.dict(
            os.environ, {"ARROWMAPPER_VALIDATION_GRAPHDB_RETRIES": "2"}
        ), mock.patch("validation.common.ro1_api.time.sleep"):
            response = client._graphdb_request("ASK {}", accept="application/json")
        self.assertEqual(response.status_code, 200)


if __name__ == "__main__":
    unittest.main()


class Ro1EvaluationDesignTests(unittest.TestCase):
    """Guard the parts of the RO1 design that live outside the tool wrappers."""

    def test_every_registered_mutation_names_a_detector(self) -> None:
        from validation.ro1_external_tool_checks import MUTATION_MATRIX, REQUIRED_RULES

        names = [item["name"] for item in MUTATION_MATRIX]
        self.assertEqual(len(names), len(set(names)), "mutation names must be unique")
        for item in MUTATION_MATRIX:
            self.assertIn(item["detector"], {"robot_verify", "signature_oracle", "hermit"})
            if item["detector"] == "robot_verify":
                self.assertIn(item["rule"], REQUIRED_RULES)

    def test_required_rule_files_exist(self) -> None:
        from validation.ro1_external_tool_checks import REQUIRED_RULES

        available = {path.stem for path in (PACKAGE_ROOT / "rules").glob("ro1_*.rq")}
        self.assertEqual(set(REQUIRED_RULES) - available, set())

    def test_seed_sample_spreads_across_equipment_classes(self) -> None:
        """One case per seed, and not the same class fifteen times."""
        from validation.ro1_external_tool_checks import _sample_by_seed

        population, _ = load_population(REPO_ROOT)
        seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro1")
        cases = build_registered_cases(population, seeds)
        sample = _sample_by_seed(cases)
        self.assertEqual(len(sample), len(seeds))
        self.assertEqual(len({case.seed for case in sample}), len(seeds))
        self.assertGreater(
            len({case.class_uri for case in sample}),
            1,
            "the external-tool sample must not test a single equipment class",
        )
        self.assertEqual([case.case_id for case in _sample_by_seed(cases)],
                         [case.case_id for case in sample],
                         "sampling must be deterministic")

    def test_validation_stack_auth_configuration_is_the_registered_one(self) -> None:
        """Rate limiting and refresh lifetime match production; the access-token
        lifetime is the one registered deviation and must stay at 60 minutes so
        the deviation recorded in preregistration.yaml stays true."""
        text = (EVALUATION_ROOT / "docker-compose.validation.yml").read_text(encoding="utf-8")
        self.assertIn("ACCESS_TOKEN_EXPIRE_MINUTES: 60", text)
        self.assertIn("REFRESH_TOKEN_EXPIRE_DAYS: 7", text)
        self.assertIn('RATE_LIMIT_ENABLED: "true"', text)
        self.assertIn("RATE_LIMIT_REQUESTS: 5", text)
        self.assertIn("RATE_LIMIT_WINDOW_SECONDS: 900", text)

    def test_deployed_and_validation_stacks_agree_except_on_the_registered_deviation(self) -> None:
        """Catch a drift between the two compose files that nobody registered."""
        import re

        def auth_settings(path):
            values = {}
            for key in (
                "JWT_ALGORITHM",
                "REFRESH_TOKEN_EXPIRE_DAYS",
                "RATE_LIMIT_ENABLED",
                "RATE_LIMIT_REQUESTS",
                "RATE_LIMIT_WINDOW_SECONDS",
            ):
                match = re.search(rf"^\s*{key}:\s*(\S+)\s*$", path.read_text(encoding="utf-8"), re.M)
                values[key] = match.group(1) if match else None
            return values

        deployed = auth_settings(REPO_ROOT / "docker-compose.yml")
        validation = auth_settings(EVALUATION_ROOT / "docker-compose.validation.yml")
        for key, expected in deployed.items():
            if expected is None or expected.startswith("${"):
                continue
            self.assertEqual(
                validation[key],
                expected,
                f"{key} drifted from the deployed stack without being registered",
            )

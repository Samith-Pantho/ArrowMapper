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
    LIS,
    PARTICIPANT_IN,
    OntologyTerm,
    TemplateCase,
    build_registered_cases,
    evaluate_generated_graph,
    expected_graph,
    expected_restrictions,
    load_population,
    parse_turtle,
    registered_seed_book,
    structural_violations,
)
from validation.common.ro1_template_oracle import (
    build_seed_template,
    compare_case_against_template,
)
from validation.common.ro1_api import Ro1ApiClient, validate_graphdb_url
from validation.common.ro1_tools import (
    compare_robot_conversion,
    inspect_reasoned_graph,
    is_equivalent_class_guard_violation,
    load_json_config,
    mutate_turtle,
    parse_robot_report_tsv,
    robot_command,
    run_elk_reasoning,
    run_hermit_reason_only,
    run_robot_diff,
    run_robot_pipeline,
    run_robot_reduce,
    scan_oops,
)

FIXTURES_ROOT = PACKAGE_ROOT / "tests" / "fixtures"


class Ro1PopulationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.population, cls.oracle = load_population(REPO_ROOT)
        cls.seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro1")
        cls.cases = build_registered_cases(cls.population, cls.seeds)

    def test_pinned_population_matches_registration(self) -> None:
        self.assertEqual(self.population.counts, EXPECTED_POPULATION)

    def test_registered_matrix_has_all_classes_and_seeds(self) -> None:
        self.assertEqual(len(self.cases), 234 * len(self.seeds))
        self.assertEqual(len({case.seed for case in self.cases}), len(self.seeds))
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
    """W3: one local (no-JVM) test per fault kind in the full single-fault
    enumeration, run against both restriction slots via subTest. Each asserts
    both that the graph was perturbed exactly as the operator's registered
    defect describes and that the independent signature oracle's structural
    check the operator names actually fires -- the same shadow-verification
    style the original five-operator tests used."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.population, _ = load_population(REPO_ROOT)
        seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro1")
        cls.case = build_registered_cases(cls.population, seeds)[0]

    def setUp(self) -> None:
        shutil.rmtree(WORK_ROOT, ignore_errors=True)
        WORK_ROOT.mkdir(parents=True)
        self.source = WORK_ROOT / "source.ttl"
        graph = expected_graph(self.case)
        # The malformed_property_iri_*/malformed_filler_iri_* mutations splice
        # the serialised text at a literal "owl:onProperty lis:hasQuality"
        # marker, matching ArrowMapper's own writer (see the real
        # tests/fixtures generated/*.ttl); binding the same prefix here makes
        # this independently-built fixture serialise the same way, instead of
        # rdflib's default full-IRI form for an unbound namespace.
        graph.bind("lis", LIS)
        graph.serialize(destination=self.source, format="turtle")

    def tearDown(self) -> None:
        shutil.rmtree(WORK_ROOT, ignore_errors=True)

    def _mutate(self, name: str) -> Path:
        return mutate_turtle(
            self.source,
            WORK_ROOT / f"{name}.ttl",
            name,
            case=self.case,
            population=self.population,
        )

    def _violations(self, graph) -> list[dict[str, str]]:
        return structural_violations(
            graph,
            equipment_uris={term.uri for term in self.population.equipment_classes},
            quality_uris={term.uri for term in self.population.qualities},
            activity_uris={term.uri for term in self.population.activities},
        )

    def test_wrong_property_to_unregistered_mutation_is_detected_locally(self) -> None:
        for slot in ("quality", "activity"):
            with self.subTest(slot=slot):
                mutated = parse_turtle(self._mutate(f"wrong_property_to_unregistered_{slot}").read_bytes())
                self.assertTrue(
                    any(item["type"] == "predicate_filler_signature" for item in self._violations(mutated))
                )

    def test_wrong_property_to_other_registered_mutation_is_detected_locally(self) -> None:
        from rdflib import URIRef
        from rdflib.namespace import OWL

        for slot, other_property in (("quality", PARTICIPANT_IN), ("activity", HAS_QUALITY)):
            with self.subTest(slot=slot):
                mutated = parse_turtle(self._mutate(f"wrong_property_to_other_registered_{slot}").read_bytes())
                self.assertTrue(
                    any(item["type"] == "predicate_filler_signature" for item in self._violations(mutated))
                )
                self.assertTrue(list(mutated.subjects(OWL.onProperty, URIRef(other_property))))

    def test_malformed_property_iri_mutation_leaves_the_registered_predicates(self) -> None:
        for slot in ("quality", "activity"):
            with self.subTest(slot=slot):
                target = self._mutate(f"malformed_property_iri_{slot}")
                self.assertIn("not a registered property", target.read_text(encoding="utf-8"))
                try:
                    mutated = parse_turtle(target.read_bytes())
                except Exception:
                    continue  # A strict parser rejecting the document is also detection.
                from rdflib.namespace import OWL

                properties = {str(value) for value in mutated.objects(None, OWL.onProperty)}
                self.assertTrue(any(value not in (HAS_QUALITY, PARTICIPANT_IN) for value in properties))

    def test_missing_filler_mutation_is_detected_locally(self) -> None:
        from rdflib import URIRef
        from rdflib.namespace import OWL

        for slot, property_uri in (("quality", HAS_QUALITY), ("activity", PARTICIPANT_IN)):
            with self.subTest(slot=slot):
                mutated = parse_turtle(self._mutate(f"missing_filler_{slot}").read_bytes())
                self.assertTrue(any(item["type"] == "filler_cardinality" for item in self._violations(mutated)))
                self.assertTrue(
                    any(
                        mutated.value(restriction, OWL.someValuesFrom) is None
                        for restriction in mutated.subjects(OWL.onProperty, URIRef(property_uri))
                    )
                )

    def test_wrong_filler_category_mutation_is_detected_locally(self) -> None:
        from rdflib import URIRef
        from rdflib.namespace import OWL

        cases = {
            "quality": (HAS_QUALITY, self.case.activities[0].uri),
            "activity": (PARTICIPANT_IN, self.case.qualities[0].uri),
        }
        for slot, (property_uri, replacement) in cases.items():
            with self.subTest(slot=slot):
                mutated = parse_turtle(self._mutate(f"wrong_filler_category_{slot}").read_bytes())
                self.assertTrue(
                    any(item["type"] == "predicate_filler_signature" for item in self._violations(mutated))
                )
                fillers = {
                    str(filler)
                    for restriction in mutated.subjects(OWL.onProperty, URIRef(property_uri))
                    for filler in mutated.objects(restriction, OWL.someValuesFrom)
                }
                self.assertIn(replacement, fillers)

    def test_malformed_filler_iri_mutation_leaves_the_registered_namespace(self) -> None:
        for slot in ("quality", "activity"):
            with self.subTest(slot=slot):
                target = self._mutate(f"malformed_filler_iri_{slot}")
                self.assertIn("not a registered iri", target.read_text(encoding="utf-8"))
                try:
                    mutated = parse_turtle(target.read_bytes())
                except Exception:
                    continue
                from rdflib.namespace import OWL

                fillers = {str(value) for value in mutated.objects(None, OWL.someValuesFrom)}
                self.assertTrue(any(not value.startswith(PCA_RDL) for value in fillers))

    def test_wrong_quantifier_mutation_is_detected_locally(self) -> None:
        from rdflib import URIRef
        from rdflib.namespace import OWL

        for slot, property_uri in (("quality", HAS_QUALITY), ("activity", PARTICIPANT_IN)):
            with self.subTest(slot=slot):
                mutated = parse_turtle(self._mutate(f"wrong_quantifier_{slot}").read_bytes())
                self.assertTrue(any(item["type"] == "wrong_quantifier" for item in self._violations(mutated)))
                self.assertTrue(
                    any(
                        mutated.value(restriction, OWL.someValuesFrom) is None
                        and mutated.value(restriction, OWL.allValuesFrom) is not None
                        for restriction in mutated.subjects(OWL.onProperty, URIRef(property_uri))
                    )
                )

    def test_duplicate_filler_mutation_is_detected_locally(self) -> None:
        from rdflib import URIRef
        from rdflib.namespace import OWL

        for slot, property_uri in (("quality", HAS_QUALITY), ("activity", PARTICIPANT_IN)):
            with self.subTest(slot=slot):
                mutated = parse_turtle(self._mutate(f"duplicate_filler_{slot}").read_bytes())
                self.assertTrue(any(item["type"] == "filler_cardinality" for item in self._violations(mutated)))
                restriction = next(mutated.subjects(OWL.onProperty, URIRef(property_uri)))
                fillers = set(mutated.objects(restriction, OWL.someValuesFrom))
                self.assertEqual(len(fillers), 2, "the added filler must differ from the registered one")

    def test_duplicate_property_mutation_is_detected_locally(self) -> None:
        from rdflib import URIRef
        from rdflib.namespace import OWL

        for slot, property_uri, other_uri in (
            ("quality", HAS_QUALITY, PARTICIPANT_IN),
            ("activity", PARTICIPANT_IN, HAS_QUALITY),
        ):
            with self.subTest(slot=slot):
                mutated = parse_turtle(self._mutate(f"duplicate_property_{slot}").read_bytes())
                self.assertTrue(
                    any(item["type"] == "on_property_cardinality" for item in self._violations(mutated))
                )
                restriction = next(mutated.subjects(OWL.onProperty, URIRef(property_uri)))
                properties = {str(value) for value in mutated.objects(restriction, OWL.onProperty)}
                self.assertEqual(properties, {property_uri, other_uri})

    def test_restriction_type_missing_mutation_is_detected_locally(self) -> None:
        from rdflib import URIRef
        from rdflib.namespace import OWL, RDF

        for slot, property_uri in (("quality", HAS_QUALITY), ("activity", PARTICIPANT_IN)):
            with self.subTest(slot=slot):
                mutated = parse_turtle(self._mutate(f"restriction_type_missing_{slot}").read_bytes())
                self.assertTrue(
                    any(item["type"] == "missing_restriction_type" for item in self._violations(mutated))
                )
                restriction = next(mutated.subjects(OWL.onProperty, URIRef(property_uri)))
                self.assertNotIn((restriction, RDF.type, OWL.Restriction), mutated)

    def test_restriction_not_blank_mutation_is_detected_locally(self) -> None:
        from rdflib import BNode, URIRef
        from rdflib.namespace import OWL

        for slot, property_uri in (("quality", HAS_QUALITY), ("activity", PARTICIPANT_IN)):
            with self.subTest(slot=slot):
                mutated = parse_turtle(self._mutate(f"restriction_not_blank_{slot}").read_bytes())
                self.assertTrue(
                    any(item["type"] == "restriction_not_blank_node" for item in self._violations(mutated))
                )
                self.assertFalse(
                    any(isinstance(r, BNode) for r in mutated.subjects(OWL.onProperty, URIRef(property_uri)))
                )

    def test_subclassof_edge_removed_mutation_is_detected_locally(self) -> None:
        for slot in ("quality", "activity"):
            with self.subTest(slot=slot):
                mutated = parse_turtle(self._mutate(f"subclassof_edge_removed_{slot}").read_bytes())
                self.assertTrue(any(item["type"] == "orphan_restriction" for item in self._violations(mutated)))

    def test_subclassof_to_equivalentclass_mutation_is_detected_locally(self) -> None:
        from rdflib.namespace import OWL

        for slot in ("quality", "activity"):
            with self.subTest(slot=slot):
                mutated = parse_turtle(self._mutate(f"subclassof_to_equivalentclass_{slot}").read_bytes())
                self.assertTrue(any(item["type"] == "unexpected_predicate" for item in self._violations(mutated)))
                self.assertTrue(list(mutated.subjects(OWL.equivalentClass, None)))

    def test_subject_wrong_class_mutation_is_detected_locally(self) -> None:
        for slot in ("quality", "activity"):
            with self.subTest(slot=slot):
                mutated = parse_turtle(self._mutate(f"subject_wrong_class_{slot}").read_bytes())
                self.assertTrue(any(item["type"] == "subject_signature" for item in self._violations(mutated)))

    def test_unexpected_predicate_added_mutation_is_detected_locally(self) -> None:
        mutated = parse_turtle(self._mutate("unexpected_predicate_added").read_bytes())
        self.assertTrue(any(item["type"] == "unexpected_predicate" for item in self._violations(mutated)))

    def test_unknown_mutation_is_rejected(self) -> None:
        with self.assertRaises(Exception):
            mutate_turtle(self.source, WORK_ROOT / "nope.ttl", "not_a_registered_mutation")

    def test_every_operator_in_the_config_has_a_local_mutation_test(self) -> None:
        """Registration-gap guard: a new operator added to mutation_operators.yaml
        without a corresponding local test above must fail this test rather than
        silently ship untested."""
        config = load_json_config(PACKAGE_ROOT / "config" / "mutation_operators.yaml")
        tested_prefixes = {
            "wrong_property_to_unregistered",
            "wrong_property_to_other_registered",
            "malformed_property_iri",
            "missing_filler",
            "wrong_filler_category",
            "malformed_filler_iri",
            "wrong_quantifier",
            "duplicate_filler",
            "duplicate_property",
            "restriction_type_missing",
            "restriction_not_blank",
            "subclassof_edge_removed",
            "subclassof_to_equivalentclass",
            "subject_wrong_class",
            "unsatisfiable_class",
            "unexpected_predicate_added",
        }
        for operator in config["operators"]:
            kind = operator["id"]
            for slot in ("_quality", "_activity"):
                if kind.endswith(slot):
                    kind = kind[: -len(slot)]
                    break
            self.assertIn(kind, tested_prefixes, f"{operator['id']} has no local mutation test")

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
        client._fixture_role = "admin"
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

        roles = []

        def relogin(role):
            roles.append(role)
            client.token = "new"
            client.login_count += 1
            return {"email": "admin@example.test", "role": role}

        client._login_fixture = relogin
        response = client._api_request("GET", "/protected")
        self.assertEqual(roles, ["admin"])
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

    def test_a_renewed_session_keeps_the_role_it_logged_in_with(self) -> None:
        # An engineer session must not silently become an administrator one when
        # its token is renewed: the application reserves some endpoints for
        # non-administrators, so a role change part way through a multi-hour run
        # would start failing, or quietly measure the wrong subject.
        class Session:
            def post(self, _url, *, json, **_kwargs):  # noqa: ARG002
                return SimpleNamespace(status_code=401, json=lambda: {})

        client = self._bare_client(Session(), refresh_token="stale")
        client._fixture_role = "user"
        client._token_expires_at = time.time() - 1
        roles = []

        def relogin(role):
            roles.append(role)
            client.token = "fresh"
            return {"email": "a@a.com", "role": role}

        client._login_fixture = relogin
        client._ensure_authenticated()

        self.assertEqual(roles, ["user"])

    def test_rejected_refresh_falls_back_to_a_full_login(self) -> None:
        class Session:
            def post(self, _url, *, json, **_kwargs):  # noqa: ARG002
                return SimpleNamespace(status_code=401, json=lambda: {})

        client = self._bare_client(Session(), refresh_token="stale")
        client._token_expires_at = time.time() - 1
        logins = []

        def relogin(role):
            logins.append(role)
            client.token = "fresh"
            client.login_count += 1
            return {"email": "admin@example.test", "role": role}

        client._login_fixture = relogin
        client._ensure_authenticated()

        self.assertEqual(logins, ["admin"])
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

    def test_drop_graph_retries_a_transient_read_timeout(self) -> None:
        import requests

        responses = [
            requests.ReadTimeout("GraphDB was still materialising the drop"),
            SimpleNamespace(status_code=204, text=""),
        ]

        class Session:
            def __init__(self) -> None:
                self.calls = 0

            def post(self, *_args, **_kwargs):
                self.calls += 1
                result = responses.pop(0)
                if isinstance(result, Exception):
                    raise result
                return result

        session = Session()
        client = object.__new__(Ro1ApiClient)
        client.timeout = 60.0
        client.session = session
        client.graphdb_url = "http://localhost:7300"
        client.repository = "pca_rdl_validation_test"
        with mock.patch.dict(
            os.environ, {"ARROWMAPPER_VALIDATION_GRAPHDB_RETRIES": "2"}
        ), mock.patch("validation.common.ro1_api.time.sleep"):
            client.drop_graph("urn:arrowmapper:validation:ro3:101:C0")

        self.assertEqual(session.calls, 2)


class LoadTimeoutTests(unittest.TestCase):
    def test_the_client_waits_longer_than_a_delete_and_an_upload_together(self) -> None:
        import re

        from validation.common import ro1_api

        compose = (EVALUATION_ROOT / "docker-compose.validation.yml").read_text(encoding="utf-8")
        backend_limit = int(re.search(r"GRAPHDB_LOAD_TIMEOUT: \$\{[A-Z_]+:-(\d+)\}", compose).group(1))
        self.assertGreater(backend_limit, 30)
        self.assertGreater(ro1_api.LOAD_REQUEST_TIMEOUT, 2 * backend_limit)
        source = (PACKAGE_ROOT / "common" / "ro1_api.py").read_text(encoding="utf-8")
        self.assertIn("max(self.timeout, LOAD_REQUEST_TIMEOUT)", source)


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

    def test_the_filler_stride_covers_both_catalogues_in_every_seed(self) -> None:
        """Coverage is a property of the stride, not of a run that happened to go well.

        The start position steps by FILLER_STRIDE through each catalogue. When the
        stride is coprime with the catalogue size and there are at least as many
        equipment classes as entries, every entry is some class's start position,
        so a single seed selects the whole catalogue. Without coprimality the
        starts land on a fraction of the slots and the per-class filler count can
        lock to the start position, capping coverage silently.
        """
        import math

        from validation.common.ro1 import FILLER_STRIDE

        population, _ = load_population(REPO_ROOT)
        seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro1")
        for catalogue in (population.qualities, population.activities):
            self.assertEqual(math.gcd(FILLER_STRIDE, len(catalogue)), 1)
            self.assertGreaterEqual(len(population.equipment_classes), len(catalogue))

        cases = build_registered_cases(population, seeds)
        for seed in seeds:
            for_seed = [case for case in cases if case.seed == seed]
            self.assertEqual(
                {term.uri for case in for_seed for term in case.qualities},
                {term.uri for term in population.qualities},
            )
            self.assertEqual(
                {term.uri for case in for_seed for term in case.activities},
                {term.uri for term in population.activities},
            )
            for case in for_seed:
                self.assertTrue(case.qualities)
                self.assertTrue(case.activities)

    def test_registered_cases_are_reproducible(self) -> None:
        population, _ = load_population(REPO_ROOT)
        seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro1")
        first = build_registered_cases(population, seeds)
        second = build_registered_cases(population, seeds)
        self.assertEqual(
            [(case.case_id, case.qualities, case.activities) for case in first],
            [(case.case_id, case.qualities, case.activities) for case in second],
        )

    def test_seed_sample_spreads_across_equipment_classes(self) -> None:
        """Two cases per seed (registered n=30), and not the same class thirty times."""
        from validation.ro1_external_tool_checks import SAMPLE_CASES_PER_SEED, _sample_by_seed

        population, _ = load_population(REPO_ROOT)
        seeds = registered_seed_book(PACKAGE_ROOT).for_group("ro1")
        cases = build_registered_cases(population, seeds)
        sample = _sample_by_seed(cases)
        self.assertEqual(len(sample), len(seeds) * SAMPLE_CASES_PER_SEED)
        self.assertEqual(len({case.seed for case in sample}), len(seeds))
        for seed in {case.seed for case in sample}:
            picks = [case for case in sample if case.seed == seed]
            self.assertEqual(len(picks), SAMPLE_CASES_PER_SEED)
            self.assertEqual(
                len({case.class_uri for case in picks}),
                SAMPLE_CASES_PER_SEED,
                "a seed's own picks must not repeat the same equipment class",
            )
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
        the deviation recorded in ro1_decisions.yaml stays true."""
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


class Ro1RegistrationTests(unittest.TestCase):
    """W1/W2/W3: registered classification tables cannot silently drift.

    These stub the tool layer entirely (real captured fixtures in, or
    hand-built counts/codes) and check only the decision logic: how a report
    is classified, how an OOPS! pitfall is dispositioned, and that the
    mutation-operator config resolves and covers its domains. No claim in the
    thesis comes from these fixtures; they exist so a logic bug is caught in
    milliseconds rather than at hour three of a full run.
    """

    def test_report_classification_covers_fixture_checks(self) -> None:
        """Every check name in the real captured report fixture must be registered;
        a synthetic unknown check name must fail the run (§11.4 W1)."""
        from validation.ro1_external_tool_checks import (
            classify_report_findings,
            load_report_classification,
        )

        classification = load_report_classification()
        fixture = FIXTURES_ROOT / "robot_capture_s01-c001" / "report.tsv"
        counts = parse_robot_report_tsv(fixture)
        self.assertGreater(len(counts), 0, "the captured report fixture must have real findings")
        result = classify_report_findings(counts, classification)
        self.assertEqual(result["unclassified_checks"], [])

        synthetic_counts = dict(counts)
        synthetic_counts["totally_unregistered_check"] = 1
        synthetic_result = classify_report_findings(synthetic_counts, classification)
        self.assertEqual(synthetic_result["unclassified_checks"], ["totally_unregistered_check"])

    def test_report_classification_table_matches_the_jar_extracted_catalogue(self) -> None:
        """The table's domain is exactly the 33 report_queries/*.rq the jar ships,
        not a hand-picked subset (Implementation Plan §4 point 2)."""
        from validation.ro1_external_tool_checks import load_report_classification

        classification = load_report_classification()
        rq_dir = FIXTURES_ROOT / "robot_report_queries"
        rq_names = {path.stem for path in rq_dir.glob("*.rq")}
        self.assertEqual(set(classification.keys()), rq_names)
        for entry in classification.values():
            self.assertIn(
                entry["category"],
                {"in_scope", "packaging", "reference_data", "not_applicable"},
            )

    def test_oops_disposition_covers_the_full_catalogue(self) -> None:
        from validation.ro1_external_tool_checks import load_oops_dispositions

        dispositions = load_oops_dispositions()
        self.assertEqual(len(dispositions), 41)
        self.assertEqual({f"P{index:02d}" for index in range(1, 42)}, set(dispositions.keys()))
        for entry in dispositions.values():
            self.assertIn(
                entry["disposition"],
                {
                    "diagnostic_packaging",
                    "diagnostic_isolated_scan_artifact",
                    "absent_by_construction",
                    "in_scope",
                },
            )
            self.assertIn("automated_by_oops", entry)

    def test_oops_automated_pitfalls_match_the_papers_figure_8(self) -> None:
        """The 32 pitfalls Figure 8 lists as automated (structural pattern
        matching, lexical content analysis, specific characteristic search);
        every other P01-P40 pitfall (P41 postdates the paper) must be marked
        not automated. Getting this wrong is exactly what let P14/P16/P23 be
        registered in_scope without anyone checking OOPS! could ever report
        them at all."""
        from validation.ro1_external_tool_checks import load_oops_dispositions

        dispositions = load_oops_dispositions()
        automated = {
            "P02", "P03", "P04", "P05", "P06", "P07", "P08", "P10", "P11", "P12", "P13",
            "P19", "P20", "P21", "P22", "P24", "P25", "P26", "P27", "P28", "P29", "P30",
            "P31", "P32", "P33", "P34", "P35", "P36", "P37", "P38", "P39", "P40",
        }
        self.assertEqual(len(automated), 32)
        for code in (f"P{index:02d}" for index in range(1, 41)):
            self.assertEqual(
                dispositions[code]["automated_by_oops"],
                code in automated,
                f"{code} automation status disagrees with the paper's Figure 8",
            )

    def test_unregistered_oops_pitfall_fails_the_study(self) -> None:
        from validation.ro1_external_tool_checks import (
            classify_oops_pitfalls,
            load_oops_dispositions,
        )

        dispositions = load_oops_dispositions()
        result = classify_oops_pitfalls(["P99"], dispositions)
        self.assertEqual(result["unregistered_pitfalls"], ["P99"])
        self.assertEqual(result["in_scope_pitfalls"], [])
        self.assertEqual(result["absent_by_construction_pitfalls"], [])

    def test_in_scope_oops_pitfall_is_flagged_not_diagnostic(self) -> None:
        from validation.ro1_external_tool_checks import (
            classify_oops_pitfalls,
            load_oops_dispositions,
        )

        dispositions = load_oops_dispositions()
        # P14, P16 and P23 are in_scope but not automated by OOPS! (confirmed
        # empirically for P14 against the live service); P40 is in_scope and
        # is one of the 32 automated pitfalls.
        for code in ("P14", "P16", "P23", "P40"):
            with self.subTest(code=code):
                result = classify_oops_pitfalls([code], dispositions)
                self.assertEqual(result["in_scope_pitfalls"], [code])
                self.assertEqual(result["unregistered_pitfalls"], [])

    def test_absent_by_construction_oops_pitfall_fails_the_study(self) -> None:
        """A pitfall requiring a positively wrong construct the registered
        grammar never emits (e.g. P02's owl:equivalentClass-based synonym
        classes) must fail the study exactly like an in_scope pitfall, not be
        waved through as diagnostic noise."""
        from validation.ro1_external_tool_checks import (
            classify_oops_pitfalls,
            load_oops_dispositions,
        )

        dispositions = load_oops_dispositions()
        result = classify_oops_pitfalls(["P02"], dispositions)
        self.assertEqual(result["absent_by_construction_pitfalls"], ["P02"])
        self.assertEqual(result["in_scope_pitfalls"], [])
        self.assertEqual(result["unregistered_pitfalls"], [])

    def test_diagnostic_oops_pitfalls_do_not_fail_the_study(self) -> None:
        from validation.ro1_external_tool_checks import (
            classify_oops_pitfalls,
            load_oops_dispositions,
        )

        dispositions = load_oops_dispositions()
        result = classify_oops_pitfalls(["P34", "P38", "P39"], dispositions)
        self.assertEqual(result["unregistered_pitfalls"], [])
        self.assertEqual(result["in_scope_pitfalls"], [])
        self.assertEqual(result["absent_by_construction_pitfalls"], [])
        self.assertEqual({entry["code"] for entry in result["pitfalls"]}, {"P34", "P38", "P39"})

    def test_every_mutation_operator_resolves_to_a_detector(self) -> None:
        from validation.ro1_external_tool_checks import MUTATION_OPERATORS_CONFIG

        config = load_json_config(MUTATION_OPERATORS_CONFIG)
        for operator in config["operators"]:
            self.assertIn(operator["detector"], {"robot_verify", "signature_oracle", "hermit"})
            if operator["detector"] in {"robot_verify", "signature_oracle"}:
                self.assertIsNotNone(operator["rule_or_violation"])

    def test_mutation_matrix_matches_the_operator_config(self) -> None:
        from validation.ro1_external_tool_checks import MUTATION_MATRIX, MUTATION_OPERATORS_CONFIG

        config = load_json_config(MUTATION_OPERATORS_CONFIG)
        self.assertEqual(
            [item["name"] for item in MUTATION_MATRIX],
            [operator["id"] for operator in config["operators"]],
        )

    def test_pitfall_coverage_table_is_total_over_both_domains(self) -> None:
        """Both coverage tables in mutation_operators.yaml must be total: every
        operator names a pitfall or an explicit 'no counterpart', and every one
        of the 40 catalogue pitfalls has a status (§11.4 W3)."""
        from validation.ro1_external_tool_checks import MUTATION_OPERATORS_CONFIG

        config = load_json_config(MUTATION_OPERATORS_CONFIG)
        operators = config["operators"]
        for operator in operators:
            self.assertIn("catalogue_pitfall", operator)
            if operator["catalogue_pitfall"] is None:
                self.assertIn(
                    "catalogue_note", operator, f"{operator['id']} needs a no-counterpart reason"
                )

        pitfalls = config["catalogue_coverage"]["pitfalls"]
        self.assertEqual(len(pitfalls), 40)
        self.assertEqual({f"P{index:02d}" for index in range(1, 41)}, {p["code"] for p in pitfalls})
        for pitfall in pitfalls:
            self.assertIn(pitfall["status"], {"injectable", "observable_only", "not_expressible"})

        # Every operator's catalogue_pitfall (when not null) must itself be
        # marked injectable in the pitfalls table, or the two tables disagree.
        pitfall_status = {p["code"]: p["status"] for p in pitfalls}
        for operator in operators:
            code = operator["catalogue_pitfall"]
            if code is not None:
                self.assertEqual(
                    pitfall_status[code],
                    "injectable",
                    f"{operator['id']} claims {code} but the pitfall table does not mark it injectable",
                )

    def test_write_mutation_coverage_csv_matches_the_config(self) -> None:
        from validation.ro1_external_tool_checks import write_mutation_coverage_csv

        shutil.rmtree(WORK_ROOT, ignore_errors=True)
        WORK_ROOT.mkdir(parents=True)
        try:
            destination = WORK_ROOT / "mutation_coverage.csv"
            metrics = write_mutation_coverage_csv(destination)
            self.assertEqual(metrics["catalogue_pitfalls_total"], 40)
            self.assertEqual(
                metrics["catalogue_pitfalls_injectable"]
                + metrics["catalogue_pitfalls_observable_only"]
                + metrics["catalogue_pitfalls_not_expressible"],
                40,
            )
            self.assertTrue(destination.is_file())
            rows = destination.read_text(encoding="utf-8").splitlines()
            self.assertIn("table,key,value,detail", rows[0])
        finally:
            shutil.rmtree(WORK_ROOT, ignore_errors=True)


def _stub_run_command(*, exit_code=0, timed_out=False, report_fixture=None):
    """Build a ``run_command`` stand-in that writes a captured fixture's
    content to whatever ``--output`` path the real command would have
    written, instead of invoking ROBOT (W5/W6/W7 tests never need a JVM)."""

    def _run(command, *, cwd, timeout=600.0):
        if report_fixture is not None and "--output" in command:
            destination = Path(command[command.index("--output") + 1])
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(report_fixture.read_text(encoding="utf-8"), encoding="utf-8")
        return {
            "command": " ".join(str(item) for item in command),
            "exit_code": None if timed_out else exit_code,
            "stdout": "",
            "stderr": "",
            "elapsed_seconds": 0.01,
            "timed_out": timed_out,
        }

    return _run


class Ro1W5W6W7Tests(unittest.TestCase):
    """W5 (ELK/HermiT differential), W6 (robot diff second oracle) and W7
    (reduce + equivalence-guard invariants): stub the subprocess layer with
    real captured fixtures from tests/fixtures/robot_capture_s01-c001/, per
    the same rationale as Ro1RegistrationTests -- these check the decision
    logic, not ROBOT itself, and must run in milliseconds without a JVM."""

    def setUp(self) -> None:
        shutil.rmtree(WORK_ROOT, ignore_errors=True)
        WORK_ROOT.mkdir(parents=True)
        self.fixtures = FIXTURES_ROOT / "robot_capture_s01-c001"

    def tearDown(self) -> None:
        shutil.rmtree(WORK_ROOT, ignore_errors=True)

    def _left_right(self) -> tuple[Path, Path]:
        left = WORK_ROOT / "left.owl"
        right = WORK_ROOT / "right.owl"
        left.write_text("left placeholder", encoding="utf-8")
        right.write_text("right placeholder", encoding="utf-8")
        return left, right

    # --- W6: robot diff as a second comparison oracle -----------------

    def test_robot_diff_identical_from_a_real_captured_fixture(self) -> None:
        left, right = self._left_right()
        stub = _stub_run_command(report_fixture=self.fixtures / "diff_identical.txt")
        with mock.patch("validation.common.ro1_tools.robot_command", return_value=["robot"]), \
             mock.patch("validation.common.ro1_tools.run_command", side_effect=stub):
            result = run_robot_diff(left=left, right=right, output_path=WORK_ROOT / "diff.txt")
        self.assertEqual(result["status"], "identical")
        self.assertTrue(result["identical"])

    def test_robot_diff_different_from_a_real_captured_fixture(self) -> None:
        left, right = self._left_right()
        stub = _stub_run_command(report_fixture=self.fixtures / "diff_merged_vs_reasoned.txt")
        with mock.patch("validation.common.ro1_tools.robot_command", return_value=["robot"]), \
             mock.patch("validation.common.ro1_tools.run_command", side_effect=stub):
            result = run_robot_diff(left=left, right=right, output_path=WORK_ROOT / "diff.txt")
        self.assertEqual(result["status"], "different")
        self.assertFalse(result["identical"])
        self.assertEqual(result["left_only_axioms"], 0)
        self.assertEqual(result["right_only_axioms"], 6)

    def test_robot_diff_exit_code_is_never_the_signal(self) -> None:
        """robot diff always exits 0 even when the ontologies differ
        (confirmed against the pinned jar); a non-zero exit is a genuine
        tool error, not a 'different' result."""
        left, right = self._left_right()
        stub = _stub_run_command(exit_code=1)
        with mock.patch("validation.common.ro1_tools.robot_command", return_value=["robot"]), \
             mock.patch("validation.common.ro1_tools.run_command", side_effect=stub):
            result = run_robot_diff(left=left, right=right, output_path=WORK_ROOT / "diff.txt")
        self.assertEqual(result["status"], "tool_error")
        self.assertIsNone(result["identical"])

    def test_robot_diff_timeout_is_incomplete(self) -> None:
        left, right = self._left_right()
        stub = _stub_run_command(timed_out=True)
        with mock.patch("validation.common.ro1_tools.robot_command", return_value=["robot"]), \
             mock.patch("validation.common.ro1_tools.run_command", side_effect=stub):
            result = run_robot_diff(left=left, right=right, output_path=WORK_ROOT / "diff.txt")
        self.assertEqual(result["status"], "incomplete")

    def test_robot_diff_absent_tool_is_not_run(self) -> None:
        left, right = self._left_right()
        with mock.patch("validation.common.ro1_tools.robot_command", return_value=None):
            result = run_robot_diff(left=left, right=right, output_path=WORK_ROOT / "diff.txt")
        self.assertEqual(result["status"], "not_run")

    # --- W7: reduce never reports what it removed ----------------------

    def test_reduce_reports_completion_only_not_a_removed_count(self) -> None:
        """reduce itself is silent about what it removed (confirmed against
        the pinned jar, even at -vv); the caller must diff input vs output."""
        source = WORK_ROOT / "merged.owl"
        source.write_text("merged placeholder", encoding="utf-8")
        stub = _stub_run_command()
        with mock.patch("validation.common.ro1_tools.robot_command", return_value=["robot"]), \
             mock.patch("validation.common.ro1_tools.run_command", side_effect=stub):
            result = run_robot_reduce(source=source, output_path=WORK_ROOT / "reduced.owl")
        self.assertEqual(result["status"], "complete")
        self.assertNotIn("removed_axioms", result)

    def test_reduce_with_no_redundant_axioms_from_a_real_captured_fixture(self) -> None:
        """A correctly generated module has 0 redundant axioms: reduce +
        robot diff against the real s01-c001 baseline agree it is unchanged."""
        merged = WORK_ROOT / "merged.owl"
        merged.write_text("merged placeholder", encoding="utf-8")
        reduce_stub = _stub_run_command()
        with mock.patch("validation.common.ro1_tools.robot_command", return_value=["robot"]), \
             mock.patch("validation.common.ro1_tools.run_command", side_effect=reduce_stub):
            reduce_result = run_robot_reduce(source=merged, output_path=WORK_ROOT / "reduced.owl")
        self.assertEqual(reduce_result["status"], "complete")

        diff_stub = _stub_run_command(report_fixture=self.fixtures / "diff_input_vs_reduced.txt")
        with mock.patch("validation.common.ro1_tools.robot_command", return_value=["robot"]), \
             mock.patch("validation.common.ro1_tools.run_command", side_effect=diff_stub):
            diff_result = run_robot_diff(
                left=merged, right=WORK_ROOT / "reduced.owl", output_path=WORK_ROOT / "diff.txt"
            )
        self.assertEqual(diff_result["status"], "identical")
        redundant_axioms = 0 if diff_result["status"] == "identical" else diff_result["left_only_axioms"]
        self.assertEqual(redundant_axioms, 0)

    def test_reduce_with_a_deliberately_redundant_axiom_is_detected(self) -> None:
        """§11.4 W7: a module with a deliberately redundant axiom is detected.
        Fixture is synthetic (labelled in its filename): the real captured
        sample never had a redundant axiom to remove, so this hand-edits the
        real diff report's format with two removed axioms instead."""
        merged = WORK_ROOT / "merged.owl"
        merged.write_text("merged placeholder", encoding="utf-8")
        diff_stub = _stub_run_command(
            report_fixture=self.fixtures / "diff_reduce_synthetic_redundant.txt"
        )
        with mock.patch("validation.common.ro1_tools.robot_command", return_value=["robot"]), \
             mock.patch("validation.common.ro1_tools.run_command", side_effect=diff_stub):
            diff_result = run_robot_diff(
                left=merged, right=WORK_ROOT / "reduced.owl", output_path=WORK_ROOT / "diff.txt"
            )
        self.assertEqual(diff_result["status"], "different")
        redundant_axioms = (
            0 if diff_result["status"] == "identical" else diff_result["left_only_axioms"]
        )
        self.assertEqual(redundant_axioms, 2)

    def test_robot_diff_parses_the_literal_removed_axiom_lines(self) -> None:
        """W7's redundant-axiom disposition needs the actual axiom text, not
        just the count, to tell a template-inherited restriction apart from a
        genuine defect."""
        merged = WORK_ROOT / "merged.owl"
        merged.write_text("merged placeholder", encoding="utf-8")
        diff_stub = _stub_run_command(
            report_fixture=self.fixtures / "diff_reduce_synthetic_redundant.txt"
        )
        with mock.patch("validation.common.ro1_tools.robot_command", return_value=["robot"]), \
             mock.patch("validation.common.ro1_tools.run_command", side_effect=diff_stub):
            diff_result = run_robot_diff(
                left=merged, right=WORK_ROOT / "reduced.owl", output_path=WORK_ROOT / "diff.txt"
            )
        self.assertEqual(len(diff_result["left_only_axiom_lines"]), 2)
        self.assertEqual(diff_result["right_only_axiom_lines"], [])
        self.assertTrue(
            diff_result["left_only_axiom_lines"][0].startswith(
                "SubClassOf(<http://rds.posccaesar.org/ontology/plm/rdl/PCA_100001001>"
            )
        )

    def test_is_template_inherited_redundancy_matches_the_modules_own_restriction(self) -> None:
        """§w7_reduce_redundancy_disposition: an axiom counts as diagnostic
        template-inherited redundancy only when it is exactly one of the
        module's own hasQuality/participantIn restriction triples asserted on
        the case's own class -- nothing else."""
        from validation.ro1_external_tool_checks import _is_template_inherited_redundancy

        class_uri = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100001001"
        participant_in_line = (
            "SubClassOf(<http://rds.posccaesar.org/ontology/plm/rdl/PCA_100001001> "
            "ObjectSomeValuesFrom(<http://rds.posccaesar.org/ontology/lis14/rdl/participantIn> "
            "<http://rds.posccaesar.org/ontology/plm/rdl/PCA_100000001>))"
        )
        has_quality_line = (
            "SubClassOf(<http://rds.posccaesar.org/ontology/plm/rdl/PCA_100001001> "
            "ObjectSomeValuesFrom(<http://rds.posccaesar.org/ontology/lis14/rdl/hasQuality> "
            "<http://rds.posccaesar.org/ontology/plm/rdl/PCA_100000002>))"
        )
        self.assertTrue(_is_template_inherited_redundancy(participant_in_line, class_uri=class_uri))
        self.assertTrue(_is_template_inherited_redundancy(has_quality_line, class_uri=class_uri))

        # Wrong subject class -- not this case's own restriction.
        self.assertFalse(
            _is_template_inherited_redundancy(
                participant_in_line,
                class_uri="http://rds.posccaesar.org/ontology/plm/rdl/PCA_999999",
            )
        )
        # Wrong property -- not one of the module's two fixed-grammar triples.
        other_property_line = participant_in_line.replace(
            "lis14/rdl/participantIn", "lis14/rdl/someOtherProperty"
        )
        self.assertFalse(_is_template_inherited_redundancy(other_property_line, class_uri=class_uri))
        # Plain SubClassOf(class, class) -- not an ObjectSomeValuesFrom restriction at all.
        plain_subclass_line = (
            "SubClassOf(<http://rds.posccaesar.org/ontology/plm/rdl/PCA_100001001> "
            "<http://rds.posccaesar.org/ontology/plm/rdl/PCA_100000900>)"
        )
        self.assertFalse(_is_template_inherited_redundancy(plain_subclass_line, class_uri=class_uri))

    def test_reduce_redundant_axiom_matching_the_template_shape_is_classified_diagnostic(
        self,
    ) -> None:
        """A redundant axiom that is exactly the module's own participantIn
        restriction, entailed via the class's registered PCA RDL ancestry,
        parses and classifies as template-inherited via the real diff text."""
        from validation.ro1_external_tool_checks import _is_template_inherited_redundancy

        merged = WORK_ROOT / "merged.owl"
        merged.write_text("merged placeholder", encoding="utf-8")
        diff_stub = _stub_run_command(
            report_fixture=self.fixtures / "diff_reduce_synthetic_template_inherited.txt"
        )
        with mock.patch("validation.common.ro1_tools.robot_command", return_value=["robot"]), \
             mock.patch("validation.common.ro1_tools.run_command", side_effect=diff_stub):
            diff_result = run_robot_diff(
                left=merged, right=WORK_ROOT / "reduced.owl", output_path=WORK_ROOT / "diff.txt"
            )
        self.assertEqual(diff_result["left_only_axioms"], 1)
        axiom_lines = diff_result["left_only_axiom_lines"]
        self.assertEqual(len(axiom_lines), 1)
        class_uri = "http://rds.posccaesar.org/ontology/plm/rdl/PCA_100001001"
        self.assertTrue(_is_template_inherited_redundancy(axiom_lines[0], class_uri=class_uri))

    # --- W7: the equivalent-classes guard ------------------------------

    def test_equivalent_class_guard_violation_detected_from_real_error_text(self) -> None:
        detail = (self.fixtures / "reason_equivalent_class_guard_stderr.txt").read_text(
            encoding="utf-8"
        )
        self.assertTrue(is_equivalent_class_guard_violation(detail))

    def test_unsatisfiable_class_rejection_is_not_an_equivalence_violation(self) -> None:
        """A HermiT rejection for an unrelated reason (e.g. the registered
        unsatisfiable_class mutation control) must not be misread as an
        equivalent-classes-guard violation."""
        detail = "ERROR org.obolibrary.robot.ReasonerHelper - There are 1 unsatisfiable classes in the ontology."
        self.assertFalse(is_equivalent_class_guard_violation(detail))

    def test_equivalent_class_guard_violation_tolerates_missing_detail(self) -> None:
        self.assertFalse(is_equivalent_class_guard_violation(None))

    # --- W5: ELK/HermiT differential reasoning -------------------------

    def test_filter_to_el_profile_removes_allvaluesfrom_from_a_real_captured_fixture(self) -> None:
        """The real pinned_merged.owl fixture (the actual PCA RDL/IDO merged
        closure, before ArrowMapper's own axioms are even considered) is known
        to carry owl:allValuesFrom restrictions from the reference ontologies;
        filtering must remove every one and leave nothing behind."""
        from rdflib.namespace import OWL

        from validation.common.ro1_tools import filter_to_el_profile, parse_owl_or_turtle

        source = self.fixtures / "pinned_merged.owl"
        output = WORK_ROOT / "merged_el.owl"
        result = filter_to_el_profile(source, output)
        self.assertEqual(result["status"], "complete")
        self.assertGreater(result["axioms_removed"], 0)
        filtered_graph, errors = parse_owl_or_turtle(output)
        self.assertEqual(errors, [])
        self.assertEqual(list(filtered_graph.subjects(OWL.allValuesFrom, None)), [])

    def test_filter_to_el_profile_preserves_somevaluesfrom_restrictions(self) -> None:
        """A someValuesFrom restriction (ArrowMapper's own registered shape) is
        untouched by EL-filtering, since it is already within OWL 2 EL."""
        from rdflib import BNode, Graph, URIRef
        from rdflib.namespace import OWL, RDF, RDFS

        from validation.common.ro1_tools import filter_to_el_profile, parse_owl_or_turtle

        equipment = URIRef(f"{PCA_RDL}Equip1")
        someValuesRestriction = BNode()
        allValuesRestriction = BNode()
        graph = Graph()
        graph.add((equipment, RDFS.subClassOf, someValuesRestriction))
        graph.add((someValuesRestriction, RDF.type, OWL.Restriction))
        graph.add((someValuesRestriction, OWL.onProperty, URIRef(HAS_QUALITY)))
        graph.add((someValuesRestriction, OWL.someValuesFrom, URIRef(f"{PCA_RDL}Q1")))
        other = URIRef(f"{PCA_RDL}Other")
        graph.add((other, RDFS.subClassOf, allValuesRestriction))
        graph.add((allValuesRestriction, RDF.type, OWL.Restriction))
        graph.add((allValuesRestriction, OWL.onProperty, URIRef(HAS_QUALITY)))
        graph.add((allValuesRestriction, OWL.allValuesFrom, URIRef(f"{PCA_RDL}Q2")))
        source = WORK_ROOT / "mixed.owl"
        graph.serialize(destination=source, format="xml")

        output = WORK_ROOT / "mixed_el.owl"
        result = filter_to_el_profile(source, output)
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["axioms_removed"], 1)
        filtered_graph, errors = parse_owl_or_turtle(output)
        self.assertEqual(errors, [])
        self.assertEqual(list(filtered_graph.subjects(OWL.allValuesFrom, None)), [])
        # Identified via the stable named equipment subject rather than the
        # original blank-node object, since RDF/XML round-tripping is free to
        # assign the restriction a different internal blank-node identifier.
        restriction = filtered_graph.value(equipment, RDFS.subClassOf)
        self.assertIsNotNone(restriction)
        self.assertEqual(filtered_graph.value(restriction, OWL.someValuesFrom), URIRef(f"{PCA_RDL}Q1"))

    def test_elk_reasoning_absent_tool_is_incomplete(self) -> None:
        merged = WORK_ROOT / "merged.owl"
        merged.write_text("merged placeholder", encoding="utf-8")
        with mock.patch("validation.common.ro1_tools.robot_command", return_value=None):
            result = run_elk_reasoning(merged=merged, output_dir=WORK_ROOT)
        self.assertEqual(result["status"], "incomplete")

    def test_elk_reasoning_completes_and_writes_its_own_output_file(self) -> None:
        merged = WORK_ROOT / "merged.owl"
        merged.write_text("merged placeholder", encoding="utf-8")
        stub = _stub_run_command()
        with mock.patch("validation.common.ro1_tools.robot_command", return_value=["robot"]), \
             mock.patch("validation.common.ro1_tools.run_command", side_effect=stub):
            result = run_elk_reasoning(merged=merged, output_dir=WORK_ROOT)
        self.assertEqual(result["status"], "complete")

    def test_elk_reasoning_rejected_is_distinct_from_incomplete(self) -> None:
        merged = WORK_ROOT / "merged.owl"
        merged.write_text("merged placeholder", encoding="utf-8")
        stub = _stub_run_command(exit_code=1)
        with mock.patch("validation.common.ro1_tools.robot_command", return_value=["robot"]), \
             mock.patch("validation.common.ro1_tools.run_command", side_effect=stub):
            result = run_elk_reasoning(merged=merged, output_dir=WORK_ROOT)
        self.assertEqual(result["status"], "rejected")

    def test_elk_reasoning_restricts_axiom_generation_to_subclassof(self) -> None:
        """Both this run and run_hermit_reason_only must request the same
        restricted axiom generator, or the two outputs would not be directly
        comparable by a single robot diff."""
        merged = WORK_ROOT / "merged.owl"
        merged.write_text("merged placeholder", encoding="utf-8")
        stub = _stub_run_command()
        with mock.patch("validation.common.ro1_tools.robot_command", return_value=["robot"]), \
             mock.patch("validation.common.ro1_tools.run_command", side_effect=stub) as mocked:
            run_elk_reasoning(merged=merged, output_dir=WORK_ROOT)
        command = mocked.call_args[0][0]
        self.assertIn("--axiom-generators", command)
        self.assertEqual(command[command.index("--axiom-generators") + 1], "SubClass")

    def test_run_hermit_reason_only_absent_tool_is_incomplete(self) -> None:
        source = WORK_ROOT / "merged_el.owl"
        source.write_text("merged placeholder", encoding="utf-8")
        with mock.patch("validation.common.ro1_tools.robot_command", return_value=None):
            result = run_hermit_reason_only(source=source, output_path=WORK_ROOT / "reasoned_hermit_el.owl")
        self.assertEqual(result["status"], "incomplete")

    def test_run_hermit_reason_only_completes_with_no_merge_step(self) -> None:
        source = WORK_ROOT / "merged_el.owl"
        source.write_text("merged placeholder", encoding="utf-8")
        stub = _stub_run_command()
        with mock.patch("validation.common.ro1_tools.robot_command", return_value=["robot"]), \
             mock.patch("validation.common.ro1_tools.run_command", side_effect=stub) as mocked:
            result = run_hermit_reason_only(source=source, output_path=WORK_ROOT / "reasoned_hermit_el.owl")
        self.assertEqual(result["status"], "complete")
        self.assertEqual(mocked.call_count, 1, "no separate merge step: exactly one JVM launch")
        command = mocked.call_args[0][0]
        self.assertIn("reason", command)
        self.assertIn("--axiom-generators", command)

    def test_reasoner_agreement_is_decided_by_robot_diff_not_restriction_extraction(self) -> None:
        """W5's registered decision (elk_profile_mismatch) compares the two
        SubClassOf-only materialisations with a literal robot diff; an
        identical diff means agreement, a different diff means disagreement,
        independent of any restriction-shape extraction."""
        left, right = self._left_right()
        identical_stub = _stub_run_command(report_fixture=self.fixtures / "diff_identical.txt")
        with mock.patch("validation.common.ro1_tools.robot_command", return_value=["robot"]), \
             mock.patch("validation.common.ro1_tools.run_command", side_effect=identical_stub):
            identical_diff = run_robot_diff(left=left, right=right, output_path=WORK_ROOT / "diff_a.txt")
        self.assertEqual(identical_diff["status"], "identical")

        different_stub = _stub_run_command(report_fixture=self.fixtures / "diff_merged_vs_reasoned.txt")
        with mock.patch("validation.common.ro1_tools.robot_command", return_value=["robot"]), \
             mock.patch("validation.common.ro1_tools.run_command", side_effect=different_stub):
            different_diff = run_robot_diff(left=left, right=right, output_path=WORK_ROOT / "diff_b.txt")
        self.assertEqual(different_diff["status"], "different")


PCA_RDL = "http://rds.posccaesar.org/ontology/plm/rdl/"


def _term(local_name: str, label: str) -> OntologyTerm:
    return OntologyTerm(uri=f"{PCA_RDL}{local_name}", label=label)


class Ro1TemplateOracleTests(unittest.TestCase):
    """W4: the independent robot-template-oracle logic, with no JVM involved.

    §11.4: a hand-built case where ArrowMapper and the template oracle agree,
    and an injected divergence the comparison must catch.
    """

    def _case(self, case_id: str, *, qualities: int, activities: int) -> TemplateCase:
        return TemplateCase(
            case_id=case_id,
            seed=1,
            class_uri=f"{PCA_RDL}Equip{case_id}",
            class_label=f"Equipment {case_id}",
            qualities=tuple(_term(f"Q{i}", f"quality {i}") for i in range(qualities)),
            activities=tuple(_term(f"A{i}", f"activity {i}") for i in range(activities)),
        )

    def test_build_seed_template_pads_narrower_cases_with_blank_cells(self) -> None:
        cases = [
            self._case("c1", qualities=1, activities=1),
            self._case("c2", qualities=3, activities=2),
        ]
        text = build_seed_template(cases)
        rows = [line.split("\t") for line in text.splitlines()]
        self.assertEqual(rows[0][0], "ID")
        # 3 qualities + 2 activities is the widest case, so every row has 6 columns.
        self.assertEqual(len(rows[0]), 6)
        self.assertEqual(rows[1], ["ID", "SC %", "SC %", "SC %", "SC %", "SC %"])
        narrow_row = rows[2]
        self.assertTrue(narrow_row[1].startswith("(hasQuality some"))
        self.assertEqual(narrow_row[2], "")
        self.assertEqual(narrow_row[3], "")
        self.assertTrue(narrow_row[4].startswith("(participantIn some"))
        self.assertEqual(narrow_row[5], "")
        wide_row = rows[3]
        self.assertTrue(all(cell for cell in wide_row))

    def test_build_seed_template_uses_labels_for_properties_and_curies_for_fillers(self) -> None:
        """Load-bearing per tools.yaml's confirmed finding: properties must be
        referenced by rdfs:label inside a Manchester `some` expression, never
        by CURIE, or the real jar rejects the cell with a parse error."""
        cases = [self._case("c1", qualities=1, activities=1)]
        text = build_seed_template(cases)
        self.assertIn("(hasQuality some rdl:", text)
        self.assertIn("(participantIn some rdl:", text)
        self.assertNotIn("lis:hasQuality", text)
        self.assertNotIn("lis:participantIn", text)

    def test_build_seed_template_rejects_an_empty_case_list(self) -> None:
        with self.assertRaises(ValueError):
            build_seed_template([])

    def test_compare_case_against_template_agrees_on_a_hand_built_match(self) -> None:
        case = self._case("c1", qualities=1, activities=1)
        graph = expected_graph(case)
        result = compare_case_against_template(case, graph, graph)
        self.assertTrue(result["isomorphic"])
        self.assertEqual(result["missing_from_template"], [])
        self.assertEqual(result["missing_from_actual"], [])

    def test_compare_case_against_template_catches_an_injected_divergence(self) -> None:
        """An ArrowMapper graph missing one of the two registered restrictions
        must be caught against the (unmodified) template oracle's graph."""
        from rdflib import BNode, Graph, URIRef
        from rdflib.namespace import OWL, RDF, RDFS

        case = self._case("c1", qualities=1, activities=1)
        template_graph = expected_graph(case)

        divergent_graph = Graph()
        subject = URIRef(case.class_uri)
        restriction = BNode()
        divergent_graph.add((subject, RDFS.subClassOf, restriction))
        divergent_graph.add((restriction, RDF.type, OWL.Restriction))
        divergent_graph.add((restriction, OWL.onProperty, URIRef(HAS_QUALITY)))
        divergent_graph.add((restriction, OWL.someValuesFrom, URIRef(case.qualities[0].uri)))
        # The participantIn restriction is deliberately omitted.

        result = compare_case_against_template(case, divergent_graph, template_graph)
        self.assertFalse(result["isomorphic"])
        self.assertEqual(result["actual_count"], 1)
        self.assertEqual(result["templated_count"], 2)
        self.assertEqual(
            result["missing_from_actual"], [[PARTICIPANT_IN, case.activities[0].uri]]
        )
        self.assertEqual(result["missing_from_template"], [])

#!/usr/bin/env python3
"""Drop the evaluation's own custom graphs from the validation GraphDB.

Each objective that measures what the store offers has to observe a store
containing only its own uploads. The validation stack is wiped once before the
studies run, not between them, so without this teardown RO1's uploads are still
present when RO2 starts, and a study cannot tell a class it installed from a
class a previous objective left behind.

Only graphs the evaluation itself created are dropped: the pinned reference
graphs are declared ontologies, which the application reports as `core`, and
those are never touched. Dropping evidence is not the point and nothing under
`outputs/` is affected -- that is `clear_ro_outputs.py`'s job.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

EVALUATION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EVALUATION_ROOT))

from validation.common.ro1_api import Ro1ApiClient


def custom_graphs(client: Ro1ApiClient) -> list[str]:
    """The evaluation-created graphs currently in the validation repository."""
    return sorted(
        item["named_graph"]
        for item in client.named_graphs()
        if item.get("type") == "custom" and item.get("named_graph")
    )


def clear_custom_graphs(client: Ro1ApiClient) -> list[str]:
    """Drop every evaluation-created graph and return the ones dropped."""
    dropped = []
    for named_graph in custom_graphs(client):
        client.drop_graph(named_graph)
        dropped.append(named_graph)
    return dropped


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--require-empty",
        action="store_true",
        help="report what is present and exit non-zero instead of dropping anything",
    )
    args = parser.parse_args()
    client = Ro1ApiClient.from_environment()
    client.login_fixture_admin()
    if args.require_empty:
        present = custom_graphs(client)
        if present:
            print(
                f"Validation GraphDB already holds {len(present)} custom graph(s): "
                f"{present}",
                file=sys.stderr,
            )
            return 1
        print("Validation GraphDB holds no custom graphs.")
        return 0
    dropped = clear_custom_graphs(client)
    print(f"Dropped {len(dropped)} custom graph(s) from the validation GraphDB.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

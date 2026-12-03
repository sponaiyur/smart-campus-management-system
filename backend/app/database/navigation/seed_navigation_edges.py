
import json
from pathlib import Path

from sqlalchemy import select

from app.database.session import SessionLocal
from app.models import NavigationEdge, NavigationNode


EDGES_FILE = Path(__file__).resolve().parent / "navigation_edges.json"


def load_edges():
    if not EDGES_FILE.exists():
        raise FileNotFoundError(
            f"Navigation edges file not found: {EDGES_FILE}"
        )

    with EDGES_FILE.open("r", encoding="utf-8") as file:
        records = json.load(file)

    if not isinstance(records, list):
        raise ValueError("navigation_edges.json must contain a list.")

    seen_pairs = set()

    for edge in records:
        required = {
            "source_node_id",
            "destination_node_id",
            "distance",
            "is_bidirectional",
            "path_type",
        }

        if not isinstance(edge, dict) or not required.issubset(edge):
            raise ValueError(f"Invalid edge record: {edge}")

        source = edge["source_node_id"]
        destination = edge["destination_node_id"]
        distance = edge["distance"]

        if not isinstance(source, str) or not isinstance(destination, str):
            raise ValueError(f"Invalid node IDs: {edge}")

        if source == destination:
            raise ValueError(f"Self-loop detected: {source}")

        if (
            isinstance(distance, bool)
            or not isinstance(distance, (int, float))
            or distance <= 0
        ):
            raise ValueError(f"Invalid distance: {edge}")

        if not isinstance(edge["is_bidirectional"], bool):
            raise ValueError(f"Invalid bidirectional flag: {edge}")

        if not isinstance(edge["path_type"], str) or not edge["path_type"]:
            raise ValueError(f"Invalid path type: {edge}")

        # Treat connections as undirected for duplicate detection.
        pair = tuple(sorted((source, destination)))

        if pair in seen_pairs:
            raise ValueError(f"Duplicate connection detected: {pair}")

        seen_pairs.add(pair)

    return records


def seed_navigation_edges():
    edges = load_edges()
    db = SessionLocal()

    counts = {"inserted": 0, "updated": 0}

    try:
        for edge_data in edges:
            source = edge_data["source_node_id"]
            destination = edge_data["destination_node_id"]

            # Ensure both referenced nodes exist.
            source_node = db.get(NavigationNode, source)
            destination_node = db.get(NavigationNode, destination)

            if source_node is None or destination_node is None:
                raise ValueError(
                    f"Missing node reference: {source} -> {destination}"
                )

            existing = db.scalar(
                select(NavigationEdge).where(
                    NavigationEdge.source_node_id == source,
                    NavigationEdge.destination_node_id == destination,
                )
            )

            if existing:
                existing.distance = edge_data["distance"]
                existing.is_bidirectional = edge_data["is_bidirectional"]
                existing.path_type = edge_data["path_type"]

                counts["updated"] += 1

            else:
                db.add(NavigationEdge(**edge_data))
                counts["inserted"] += 1

        db.commit()

        print("\nNavigation edges seeded successfully.")
        print(f"Edges inserted: {counts['inserted']}")
        print(f"Edges updated: {counts['updated']}")
        print(f"Total connections processed: {len(edges)}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_navigation_edges()

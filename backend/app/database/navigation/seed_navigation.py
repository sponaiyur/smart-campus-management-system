
import json
import math
from pathlib import Path

from sqlalchemy import select

from app.database.session import SessionLocal
from app.models import CampusLocation, NavigationNode, LocationEntrance


# backend/app/database/navigation/ -> backend/
'''BACKEND_DIR = Path(__file__).resolve().parents[3]

JUNCTIONS_FILE = (
    BACKEND_DIR / "migrations" / "navigation_nodes_junctions.json"
)
ENTRANCES_FILE = (
    BACKEND_DIR / "migrations" / "navigation_nodes_entrances.json"
)'''

JUNCTIONS_FILE = Path(__file__).resolve().parent/"navigation_nodes_junctions.json"
ENTRANCES_FILE=Path(__file__).resolve().parent/"navigation_nodes_entrances.json"


def load_json(path: Path) -> list[dict]:
    if not path.exists():
        raise FileNotFoundError(
            f"Navigation data file not found: {path}"
        )

    with path.open("r", encoding="utf-8") as file:
        records = json.load(file)

    if not isinstance(records, list):
        raise ValueError(
            f"{path.name} must contain a JSON list."
        )

    return records


def validate_node(record: dict, source: str) -> dict:
    required = {"node_id", "name", "x", "y"}

    if not isinstance(record, dict):
        raise ValueError(
            f"Invalid record in {source}: expected an object."
        )

    missing = required - record.keys()

    if missing:
        raise ValueError(
            f"Missing fields in {source}: {sorted(missing)}"
        )

    node_id = record["node_id"]
    name = record["name"]
    x = record["x"]
    y = record["y"]

    if not isinstance(node_id, str) or not node_id.strip():
        raise ValueError(f"Invalid node_id in {source}: {node_id}")

    if not isinstance(name, str) or not name.strip():
        raise ValueError(f"Invalid node name for {node_id}")

    if (
        isinstance(x, bool)
        or isinstance(y, bool)
        or not isinstance(x, (int, float))
        or not isinstance(y, (int, float))
    ):
        raise ValueError(f"Invalid coordinates for {node_id}")

    if not math.isfinite(x) or not math.isfinite(y):
        raise ValueError(f"Non-finite coordinates for {node_id}")

    if not (0 <= x <= 1 and 0 <= y <= 1):
        raise ValueError(
            f"Coordinates outside normalized range for {node_id}: "
            f"({x}, {y})"
        )

    return {
        "node_id": node_id.strip(),
        "name": name.strip(),
        "x": float(x),
        "y": float(y),
    }


def load_navigation_data():
    junction_records = load_json(JUNCTIONS_FILE)
    entrance_records = load_json(ENTRANCES_FILE)

    nodes = []
    entrances = []
    seen_ids = set()

    for record in junction_records:
        node = validate_node(record, JUNCTIONS_FILE.name)

        if node["node_id"] in seen_ids:
            raise ValueError(f"Duplicate node ID: {node['node_id']}")

        seen_ids.add(node["node_id"])

        node["node_type"] = (
            "ENDPOINT"
            if node["name"].casefold() == "college entrance"
            else "JUNCTION"
        )

        nodes.append(node)

    for record in entrance_records:
        node = validate_node(record, ENTRANCES_FILE.name)

        if node["node_id"] in seen_ids:
            raise ValueError(f"Duplicate node ID: {node['node_id']}")

        seen_ids.add(node["node_id"])
        node["node_type"] = "ENTRANCE"

        nodes.append(node)
        entrances.append(node)

    return nodes, entrances


def seed_navigation():
    nodes, entrances = load_navigation_data()

    db = SessionLocal()

    node_counts = {"inserted": 0, "updated": 0}
    location_counts = {"inserted": 0}
    mapping_counts = {"inserted": 0, "already_present": 0}

    try:
        # 1. Insert or update navigation nodes.
        for node_data in nodes:
            existing = db.get(
                NavigationNode,
                node_data["node_id"]
            )

            if existing:
                existing.name = node_data["name"]
                existing.x = node_data["x"]
                existing.y = node_data["y"]
                existing.node_type = node_data["node_type"]

                node_counts["updated"] += 1
            else:
                db.add(NavigationNode(**node_data))
                node_counts["inserted"] += 1

        db.flush()

        # 2. Create campus destinations and associate entrance nodes.
        for entrance in entrances:
            location = db.scalar(
                select(CampusLocation).where(
                    CampusLocation.name == entrance["name"]
                )
            )

            if location is None:
                location = CampusLocation(
                    name=entrance["name"],
                    location_type="CAMPUS_DESTINATION",
                    is_active=True
                )

                db.add(location)
                db.flush()

                location_counts["inserted"] += 1

            # 3. Prevent duplicate location-to-entrance associations.
            existing_mapping = db.scalar(
                select(LocationEntrance).where(
                    LocationEntrance.campus_location_id
                    == location.campus_location_id,
                    LocationEntrance.node_id == entrance["node_id"]
                )
            )

            if existing_mapping:
                mapping_counts["already_present"] += 1
            else:
                db.add(
                    LocationEntrance(
                        campus_location_id=location.campus_location_id,
                        node_id=entrance["node_id"],
                        entrance_label=None
                    )
                )

                mapping_counts["inserted"] += 1

        db.commit()

        print("\nNavigation data seeded successfully.")
        print(f"Nodes inserted: {node_counts['inserted']}")
        print(f"Nodes updated: {node_counts['updated']}")
        print(
            f"Campus locations inserted: "
            f"{location_counts['inserted']}"
        )
        print(
            f"Entrance mappings inserted: "
            f"{mapping_counts['inserted']}"
        )
        print(
            f"Entrance mappings already present: "
            f"{mapping_counts['already_present']}"
        )

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_navigation()

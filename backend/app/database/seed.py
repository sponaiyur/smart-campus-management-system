
from sqlalchemy import select

from app.database.session import SessionLocal
from app.models import (
    ComplaintCategory,
    ComplaintPriority,
    ComplaintStatus,
    Location
)


def seed_data():
    db = SessionLocal()

    try:
        categories = [
            "ELECTRICAL",
            "PLUMBING",
            "CLEANLINESS",
            "NETWORK",
            "INFRASTRUCTURE",
            "EQUIPMENT",
            "OTHER"
        ]

        priorities = [
            ("LOW", 1),
            ("MEDIUM", 2),
            ("HIGH", 3),
            ("CRITICAL", 4)
        ]

        statuses = [
            "OPEN",
            "IN_PROGRESS",
            "RESOLVED"
        ]

        locations = [
            ("Main Block", "BUILDING"),
            ("Computer Lab", "LAB"),
            ("Library", "LIBRARY"),
            ("Cafeteria", "CAFETERIA"),
            ("Washroom", "WASHROOM"),
            ("Other", "OTHER")
        ]

        for name in categories:
            exists = db.scalar(
                select(ComplaintCategory).where(
                    ComplaintCategory.category_name == name
                )
            )
            if not exists:
                db.add(ComplaintCategory(category_name=name))

        for name, rank in priorities:
            exists = db.scalar(
                select(ComplaintPriority).where(
                    ComplaintPriority.priority_name == name
                )
            )
            if not exists:
                db.add(
                    ComplaintPriority(
                        priority_name=name,
                        priority_rank=rank
                    )
                )

        for name in statuses:
            exists = db.scalar(
                select(ComplaintStatus).where(
                    ComplaintStatus.status_name == name
                )
            )
            if not exists:
                db.add(ComplaintStatus(status_name=name))

        for name, location_type in locations:
            exists = db.scalar(
                select(Location).where(
                    Location.location_name == name
                )
            )
            if not exists:
                db.add(
                    Location(
                        location_name=name,
                        location_type=location_type
                    )
                )

        db.commit()
        print("Lookup data seeded successfully.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_data()

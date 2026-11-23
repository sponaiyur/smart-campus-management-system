
import os

from dotenv import load_dotenv
from sqlalchemy import select

from app.database.session import SessionLocal
from app.models import User, Role, Student, Staff
from app.core.security import hash_password

load_dotenv()


def seed_users():
    db = SessionLocal()

    accounts = [
        {
            "email": "admin@smartcampus.local",
            "name": "System Administrator",
            "role": "ADMIN",
            "password_env": "SEED_ADMIN_PASSWORD"
        },
        {
            "email": "student@smartcampus.local",
            "name": "Demo Student",
            "role": "STUDENT",
            "password_env": "SEED_STUDENT_PASSWORD"
        },
        {
            "email": "staff@smartcampus.local",
            "name": "Demo Staff",
            "role": "STAFF",
            "password_env": "SEED_STAFF_PASSWORD"
        }
    ]

    try:
        for account in accounts:
            password = os.getenv(account["password_env"])

            if not password:
                raise RuntimeError(
                    f"Missing {account['password_env']} in .env"
                )

            role = db.scalar(
                select(Role).where(
                    Role.role_name == account["role"]
                )
            )

            if not role:
                role = Role(role_name=account["role"])
                db.add(role)
                db.flush()

            user = db.scalar(
                select(User).where(
                    User.email == account["email"]
                )
            )

            if not user:
                user = User(
                    email=account["email"],
                    full_name=account["name"],
                    password_hash=hash_password(password),
                    is_active=True
                )
                user.roles.append(role)
                db.add(user)
                db.flush()
            elif role not in user.roles:
                user.roles.append(role)

            if account["role"] == "STUDENT":
                if not user.student_profile:
                    db.add(
                        Student(
                            user_id=user.user_id,
                            usn="DEMO001",
                            admission_year=2024
                        )
                    )

            elif account["role"] == "STAFF":
                if not user.staff_profile:
                    db.add(
                        Staff(
                            user_id=user.user_id,
                            employee_no="EMP001",
                            designation="Campus Staff"
                        )
                    )

        db.commit()
        print("Demo accounts seeded successfully.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_users()

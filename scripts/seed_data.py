"""Load the synthetic sample data into the database.

Usage:
    python -m scripts.seed_data
"""

from app.database import SessionLocal, init_db
from app.seed import load_seed


def main() -> None:
    init_db()
    db = SessionLocal()
    try:
        result = load_seed(db)
        if result["skipped"]:
            print("Database already has data — nothing seeded.")
        else:
            print(
                f"Seeded {result['patients']} patients, "
                f"{result['lab_reports']} lab reports, "
                f"{result['prescriptions']} prescriptions."
            )
    finally:
        db.close()


if __name__ == "__main__":
    main()

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from execution_layer.db import database_health, init_db


if __name__ == "__main__":
    health = database_health()
    if not health["configured"]:
        print("DATABASE_URL is not configured")
        sys.exit(1)
    if not health["reachable"]:
        print(f"Database is not reachable: {health['detail']}")
        sys.exit(1)
    init_db()
    print(f"Database initialized ({health['driver']})")

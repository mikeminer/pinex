import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from execution_layer.db import database_health


if __name__ == "__main__":
    health = database_health()
    print(json.dumps(health, indent=2, default=str))
    sys.exit(0 if health["reachable"] else 1)

import sys
from pathlib import Path

# Make each service's source importable from tests/
_root = Path(__file__).parent.parent
for service in ["preprocessing", "indexing", "retrieval", "ranking", "query_refinement"]:
    sys.path.insert(0, str(_root / "services" / service))

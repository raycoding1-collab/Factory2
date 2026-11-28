"""Single-source-of-truth specification loader for the Dark Factory line."""
from pathlib import Path
from functools import lru_cache
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
SPEC_PATH = REPO_ROOT / "spec" / "line_spec.yaml"


@lru_cache(maxsize=4)
def load_spec(path: str | Path | None = None) -> dict:
    """Load and return the line specification dictionary."""
    target = Path(path) if path is not None else SPEC_PATH
    with target.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def get_stage(name_or_id) -> dict:
    """Lookup a stage by integer id or name substring."""
    spec = load_spec()
    for st in spec["stages"]:
        if st["id"] == name_or_id or str(name_or_id).lower() in st["name"].lower():
            return st
    raise KeyError(f"Unknown stage: {name_or_id}")


def get_substation(name: str) -> dict:
    """Lookup a sub-station anywhere in the 7 stages by exact name."""
    spec = load_spec()
    for st in spec["stages"]:
        for sub in st.get("sub_stations", []):
            if sub["name"] == name:
                return sub
    raise KeyError(f"Unknown sub-station: {name}")


def get_shot(shot_id: int) -> dict:
    """Lookup a shot specification by integer id (1..10)."""
    spec = load_spec()
    for sh in spec["shots"]:
        if int(sh["id"]) == int(shot_id):
            return sh
    raise KeyError(f"Unknown shot id: {shot_id}")

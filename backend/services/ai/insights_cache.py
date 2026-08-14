"""Tiny JSON cache for AI insights, keyed by survey/team/round -- so a page
load never blocks on a model call. data_store.py is CSV-only, and a
single small JSON file is a much simpler shape than a table here."""
import json
from datetime import datetime, timezone

from backend.config import DATA_DIR

CACHE_PATH = DATA_DIR / "ai_insights_cache.json"


def read_cache():
    if not CACHE_PATH.exists():
        return {}
    return json.loads(CACHE_PATH.read_text(encoding="utf-8"))


def get_entry(key):
    return read_cache().get(key)


def write_entry(key, bullets):
    cache = read_cache()
    cache[key] = {"bullets": bullets, "generated_at": datetime.now(timezone.utc).isoformat()}
    CACHE_PATH.write_text(json.dumps(cache, indent=2), encoding="utf-8")

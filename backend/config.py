"""Central place for environment loading and the small set of numeric
constants the metrics and chart code will need starting in later phases.
Import this once at app startup so `.env` is loaded before anything reads it."""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Root of the flat-file data store, resolved relative to this file so it
# does not depend on the working directory the app was launched from.
DATA_DIR = Path(__file__).resolve().parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

MIN_N = 4                    # k-anonymity: aggregates need at least this many respondents
MIN_RATERS = 3                # minimum raters before a peer-rated aggregate is shown
DISPARITY_THRESHOLD = 20      # spread (0-100 points) above which a metric is flagged
MAX_SERIES = 12               # cap on how many series a resolved chart can show
CURRENT_ROUND = 1             # round new form submissions are filed under

HCD_SECRET = os.getenv("HCD_SECRET", "change-me")  # signs login tokens
TOKEN_MAX_AGE_SECONDS = 60 * 60 * 8                 # a login session lasts 8 hours

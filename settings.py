"""All numbers and names in one place. Change a value here, not inside the logic."""
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"
LOG_DIR = BASE_DIR / "logs"

ALLOWED_DIFFERENCE = 2        # a difference up to this size is still a MATCH (an item can have its own)
STD_LIMIT = 3                 # a day is unusual if it is more than 3 standard deviations above the other days
MIN_SPREAD = 0.10             # the spread is never less than 10% of the average (when all other days are equal)

WASTE_LIMIT = 0.10            # waste above 10% of (usage + waste) is too high
CURRENCY = "Rs"

OPENING_TIME = datetime(2026, 12, 1, 0, 0)    # entries before this are already inside the opening stock
COUNT_TIME = datetime(2026, 12, 3, 22, 0)     # entries after this are not part of the shelf count

ADD_TYPES = ("IN", "TRANSFER_IN","RETURN")
REMOVE_TYPES = ("OUT", "WASTE", "TRANSFER_OUT")
WHOLE_UNITS = ("pcs",)                        # 2.5 pcs is a typing mistake
UNIT_FACTORS = {("kg", "g"): 1000, ("g", "kg"): 0.001, ("l", "ml"): 1000, ("ml", "l"): 0.001}

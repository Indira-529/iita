"""An independent load source. Restarting TestApp does NOT stop it.
This is the 'no effect' fault: the real culprit is a different process."""
import argparse
import random
import time

from testapp import MAX_LOAD_SECONDS, DUTY, SIDECAR_FLAG, _burn

ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, default=1)
args = ap.parse_args()

seconds = min(random.Random(args.seed).randint(60, 90), MAX_LOAD_SECONDS)
SIDECAR_FLAG.write_text("on")
try:
    _burn(DUTY, seconds)
finally:
    SIDECAR_FLAG.unlink(missing_ok=True)

import os
import sys

RESUME = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "resume")
if RESUME not in sys.path:
    sys.path.insert(0, RESUME)

import json

from foundation.bootstrap import load_demo
from foundation.db import migrate


if __name__ == "__main__":
    migrate()
    print(json.dumps(load_demo(), sort_keys=True))

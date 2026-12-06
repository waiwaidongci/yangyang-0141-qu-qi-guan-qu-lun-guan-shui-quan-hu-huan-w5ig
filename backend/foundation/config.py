import os

DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://workbench:workbench@db:5432/workbench")
REDIS_URL = os.environ.get("REDIS_URL", "redis://redis:6379/0")
JWT_SECRET = os.environ["JWT_SECRET"]
SEED_DEMO = os.environ.get("SEED_DEMO", "false").lower() == "true"

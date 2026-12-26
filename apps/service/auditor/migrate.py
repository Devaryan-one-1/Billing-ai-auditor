import os

from .evidence import migrate

if __name__ == "__main__":
    migrate(os.environ["AUDITOR_MIGRATION_URL"])

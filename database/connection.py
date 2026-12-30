"""Connect only to the Supabase session pooler. Credentials stay in memory."""
from contextlib import contextmanager
from urllib.parse import urlsplit
import re

TABLES = {"users","transactions","budgets","goals","bills","activity","operations"}


def parse_pooler(uri):
    # Supabase includes brackets around the placeholder. Strip the entire
    # password field before parsing, then read the actual password privately.
    address = re.sub(r"^(postgres(?:ql)?://[^:@/]+):.*@", r"\1@", uri.strip())
    url = urlsplit(address)
    if (url.scheme not in ("postgresql","postgres") or url.path != "/postgres"
            or not re.fullmatch(r"[a-z0-9-]+\.pooler\.supabase\.com", url.hostname or "")
            or not re.fullmatch(r"postgres\.[a-z0-9-]+",url.username or "")
            or url.port != 5432):
        raise ValueError("Choose Connect > Session pooler and copy the URI on port 5432.")
    return dict(host=url.hostname, port=5432, user=url.username, dbname="postgres",
                sslmode="require",connect_timeout=20,application_name="SmartSpend")




@contextmanager
def connect(config):
    import psycopg
    from psycopg.rows import dict_row
    with psycopg.connect(**config, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute("SET LOCAL search_path TO pg_catalog, smartspend")
            yield cur


def initialize(config):
    with connect(config) as cur:
        rows = cur.execute("SELECT tablename FROM pg_catalog.pg_tables WHERE schemaname='smartspend'")
        missing = TABLES - {row["tablename"] for row in rows}
        if missing:
            raise ValueError("Check project and schema. Missing tables: " + ", ".join(sorted(missing)))
        for table in sorted(TABLES):
            cur.execute(f"SELECT * FROM smartspend.{table} LIMIT 0")
    print("Supabase connected. All 7 SmartSpend tables are accessible.")

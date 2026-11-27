"""Initialize/migrate PostgreSQL (Supabase / Neon) tables from backend/db/schema.sql."""

from __future__ import annotations

import sys
from pathlib import Path

from app.config import DEFAULT_DIVINA_CV_TEXT, get_settings
from app.storage import PostgresJobStore


def init_database() -> None:
    settings = get_settings()
    if not settings.database_url:
        print(
            "ERREUR : DATABASE_URL est absent ou vide dans .env.\n"
            "Ajoutez votre chaîne PostgreSQL (Supabase ou Neon) puis relancez :\n"
            "  python3 -m app.db_init",
            file=sys.stderr,
        )
        sys.exit(1)

    schema_path = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
    store = PostgresJobStore(
        database_url=settings.database_url,
        default_cv_filename=settings.default_cv_filename,
        default_cv_text=DEFAULT_DIVINA_CV_TEXT,
        schema_path=schema_path,
    )
    store.ensure_schema()
    cv = store.get_cv()
    print(
        f"Base PostgreSQL initialisée avec succès !\n"
        f"- Schéma appliqué : {schema_path}\n"
        f"- CV de référence actif : {cv['filename']}"
    )


if __name__ == "__main__":
    init_database()

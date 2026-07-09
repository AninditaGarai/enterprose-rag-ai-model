# DEVIN NOTES

## Alembic Migration Status
- Created migration 001: add_latency_was_sufficient_token_count_to_evaluation.py
- Created migration 002: add_section_heading_metadata_to_chunks.py
- Migration files are ready but `alembic upgrade head` could not be run due to missing asyncpg dependency and/or database not being available
- Migrations will need to be applied when database is accessible

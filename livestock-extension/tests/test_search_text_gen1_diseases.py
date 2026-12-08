"""0017 replaces the old disease codes 0015 moved in the search_text of health and
vital events, so a migrated event is found by its Gen1 code (openg2p-data PR #94)."""

import asyncio
import os
import pathlib
import re
import uuid

import pytest

REPO = pathlib.Path(__file__).resolve().parents[2]
MIGRATIONS = REPO / "docker" / "db-seed" / "migrations"
M15 = MIGRATIONS / "0015_master_data_gen1_codes.sql"
M17 = MIGRATIONS / "0017_search_text_gen1_diseases.sql"


def disease_moves_0015():
    block = M15.read_text(encoding="utf-8").split("INSERT INTO gen1_codes")[1].split(";")[0]
    return {(o, n) for lst, o, n in re.findall(r"\('([A-Z_]+)', '([^']+)', '([^']+)'\)", block)
            if lst == "LIVESTOCK_DISEASE"}


def disease_moves_0017():
    block = M17.read_text(encoding="utf-8").split("INSERT INTO gen1_disease_codes")[1].split(";")[0]
    return set(re.findall(r"\('(LIVESTOCK_DISEASE_[A-Z_]+)', '([a-z_]+)'\)", block))


def test_0017_replaces_exactly_the_disease_codes_0015_moved():
    assert disease_moves_0017() == disease_moves_0015()
    assert len(disease_moves_0017()) == 17


@pytest.mark.skipif(not os.environ.get("FARMER_TEST_DATABASE_URL"), reason="Requires isolated PostgreSQL")
def test_0017_on_postgres_moves_only_old_codes_and_reruns_cleanly():
    import asyncpg

    async def run():
        url = os.environ["FARMER_TEST_DATABASE_URL"].replace("postgresql+asyncpg://", "postgresql://")
        connection = await asyncpg.connect(url)
        schema = "oan_m17_" + uuid.uuid4().hex
        try:
            await connection.execute(f'CREATE SCHEMA "{schema}"; SET search_path TO "{schema}"')
            for table in ("g2p_register_health_events", "g2p_register_vital_events"):
                await connection.execute(f"CREATE TABLE {table} (id int PRIMARY KEY, disease_type text, search_text text)")
            # A table 0017 does not touch, though it has search_text.
            await connection.execute("CREATE TABLE g2p_register_farmers (id int PRIMARY KEY, search_text text)")
            await connection.execute("""
                INSERT INTO g2p_register_health_events VALUES
                  (1, 'lsd', 'HE-1 ET-0001 CATTLE TREATMENT LIVESTOCK_DISEASE_LSD Penstrep Dr Abebe'),
                  (2, 'fmd', 'HE-2 LIVESTOCK_DISEASE_FMD'),
                  (3, 'LIVESTOCK_DISEASE_RABIES', 'HE-3 LIVESTOCK_DISEASE_RABIES'),
                  (4, NULL, NULL),
                  (5, 'lsd', 'HE-5 LIVESTOCK_DISEASE_LSD_X lsd');
                INSERT INTO g2p_register_vital_events VALUES
                  (1, 'african_horse_sickness', 'VE-1 HORSE DEATH LIVESTOCK_DISEASE_AFRICAN_HORSE_SICKNESS');
                INSERT INTO g2p_register_farmers VALUES (1, 'FR-1 LIVESTOCK_DISEASE_LSD');
            """)
            sql = M17.read_text(encoding="utf-8")
            for _ in range(2):  # apply-migrations.sh runs a file in a transaction; a re-run changes nothing
                async with connection.transaction():
                    await connection.execute(sql)
            health = dict(await connection.fetch("SELECT id, search_text FROM g2p_register_health_events"))
            vital = await connection.fetchval("SELECT search_text FROM g2p_register_vital_events")
            farmer = await connection.fetchval("SELECT search_text FROM g2p_register_farmers")
        finally:
            await connection.execute(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
            await connection.close()
        assert health[1] == "HE-1 ET-0001 CATTLE TREATMENT lsd Penstrep Dr Abebe"
        assert health[2] == "HE-2 fmd"
        # A disease that kept its LIVESTOCK_DISEASE_* code in the merged list is left as it is.
        assert health[3] == "HE-3 LIVESTOCK_DISEASE_RABIES"
        assert health[4] is None
        # Only a whole word is replaced.
        assert health[5] == "HE-5 LIVESTOCK_DISEASE_LSD_X lsd"
        assert vital == "VE-1 HORSE DEATH african_horse_sickness"
        assert farmer == "FR-1 LIVESTOCK_DISEASE_LSD"

    asyncio.run(run())

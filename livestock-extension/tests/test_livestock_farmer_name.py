"""G2R-837: a Livestock record takes its farmer's name, which is its record name in the register list."""
import importlib
import os
import re
import unittest
from pathlib import Path

import pytest
from sqlalchemy import String
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

PACKAGE = "openg2p_registry_livestock_extension"
if os.environ.get("REGISTRY_EXTENSION_MODULE", PACKAGE) != PACKAGE:
    pytest.skip("Livestock register ids", allow_module_level=True)

ROOT = Path(__file__).resolve().parents[2]
MIGRATION = ROOT / "docker" / "db-seed" / "migrations" / "0020_livestock_farmer_name_from_farmer.sql"

link = importlib.import_module(PACKAGE + ".farmer_reference.link")


class Base(DeclarativeBase):
    pass


class Farmer(Base):
    __tablename__ = "farmers"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    functional_record_id: Mapped[str] = mapped_column(String)
    record_status: Mapped[str] = mapped_column(String)
    farmer_name: Mapped[str] = mapped_column(String, nullable=True)
    first_name: Mapped[str] = mapped_column(String, nullable=True)
    middle_name: Mapped[str] = mapped_column(String, nullable=True)
    last_name: Mapped[str] = mapped_column(String, nullable=True)


class Holding(Base):
    __tablename__ = "holdings"
    internal_record_id: Mapped[str] = mapped_column(String, primary_key=True)
    farmer_id: Mapped[str] = mapped_column(String, nullable=True)
    farmer_name: Mapped[str] = mapped_column(String, nullable=True)


class FarmerNameTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine("sqlite+aiosqlite://")
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False, autoflush=False)
        async with self.sessions.begin() as session:
            session.add_all([
                Farmer(internal_record_id="f1", functional_record_id="FR-1", record_status="ACTIVE",
                       farmer_name="Meseret Abebe Berhanu"),
                Farmer(internal_record_id="f2", functional_record_id="FR-2", record_status="ACTIVE",
                       first_name="Simret", middle_name=" ", last_name="Bekele"),
                Farmer(internal_record_id="f3", functional_record_id="FR-3", record_status="ARCHIVED",
                       farmer_name="Archived Farmer"),
                Farmer(internal_record_id="f4", functional_record_id="FR-4", record_status="ACTIVE", farmer_name="A"),
                Farmer(internal_record_id="f5", functional_record_id="FR-4", record_status="ACTIVE", farmer_name="B"),
                Holding(internal_record_id="new", farmer_id="FR-1"),
                Holding(internal_record_id="parts", farmer_id="FR-2", farmer_name="  "),
                Holding(internal_record_id="named", farmer_id="FR-1", farmer_name="Name at intake"),
                Holding(internal_record_id="archived", farmer_id="FR-3"),
                Holding(internal_record_id="ambiguous", farmer_id="FR-4"),
                Holding(internal_record_id="elsewhere", farmer_id="FR-9"),
                Holding(internal_record_id="no-id", farmer_id=None),
            ])

    async def asyncTearDown(self):
        await self.engine.dispose()

    async def filled(self, holding):
        async with self.sessions.begin() as session:
            row = await session.get(Holding, holding)
            changed = await link.fill_farmer_name(session, Farmer, row)
            return changed, row.farmer_name

    async def test_a_new_record_takes_its_farmers_name(self):
        self.assertEqual(await self.filled("new"), (True, "Meseret Abebe Berhanu"))

    async def test_the_name_is_built_from_its_parts_when_the_farmer_has_no_full_name(self):
        self.assertEqual(await self.filled("parts"), (True, "Simret Bekele"))

    async def test_a_name_already_on_the_record_is_kept(self):
        self.assertEqual(await self.filled("named"), (False, "Name at intake"))

    async def test_no_name_from_an_inactive_ambiguous_or_missing_farmer(self):
        for holding in ("archived", "ambiguous", "elsewhere", "no-id"):
            self.assertEqual((await self.filled(holding))[0], False, holding)


def test_the_livestock_service_fills_the_name_when_it_links_the_farmer():
    source = (ROOT / "livestock-extension" / "src" / PACKAGE / "register_domain" / "services"
              / "g2p_register_domain_service_livestock.py").read_text(encoding="utf-8")
    body = source.split("async def _link_local_farmer", 1)[1].split("\n    def ", 1)[0]
    assert "await link_local_farmer(" in body
    assert "await fill_farmer_name(" in body


def test_the_migration_fills_only_blank_names_from_one_active_farmer():
    sql = " ".join(re.sub(r"--.*$", "", MIGRATION.read_text(encoding="utf-8"), flags=re.M).split())
    assert 'UPDATE "public"."g2p_register_livestocks" l' in sql
    assert "SET farmer_name = f.name, record_name = f.name" in sql
    assert "(l.farmer_name IS NULL OR btrim(l.farmer_name) = '')" in sql
    assert "record_status = 'ACTIVE'" in sql
    assert "HAVING count(*) = 1" in sql

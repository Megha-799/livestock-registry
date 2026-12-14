"""The platform's parent link of a Livestock record, when this registry also holds the farmer.

A record names its farmer by farmer_id (the Farmer Registry's Farmer ID), checked at Submit.
Livestock is also a child register of the local Farmer register, so when exactly one active
Farmer here has that Farmer ID the parent link (link_internal_record_id) points at it.
Otherwise the link stays empty; no Farmer is created or changed.

The record's farmer_name (its record name in the register list) is filled from that same Farmer when
it is blank: the intake form names the farmer by Farmer ID only, so nothing else gives a new record
its name (G2R-837).
"""
from sqlalchemy import select


async def link_local_farmer(session, farmer_model, livestock) -> bool:
    """Set livestock.link_internal_record_id; True if it changed."""
    if not livestock.farmer_id:
        return False
    local = (await session.execute(select(farmer_model.internal_record_id).where(
        farmer_model.functional_record_id == livestock.farmer_id,
        farmer_model.record_status == "ACTIVE"))).scalars().all()
    if len(local) != 1 or livestock.link_internal_record_id == local[0]:
        return False
    livestock.link_internal_record_id = local[0]
    return True


def _farmer_name(farmer) -> str | None:
    """The Farmer's full name: its farmer_name, else its first, middle and last names."""
    name = (getattr(farmer, "farmer_name", None) or "").strip()
    if name:
        return name
    parts = [(getattr(farmer, field, None) or "").strip() for field in ("first_name", "middle_name", "last_name")]
    return " ".join(part for part in parts if part) or None


async def fill_farmer_name(session, farmer_model, livestock) -> bool:
    """Give a record with no farmer_name the name of its one active local Farmer; True if it changed.

    A name already on the record is kept. The platform rebuilds record_name from farmer_name when the
    row is saved, so the register list shows the farmer's name.
    """
    if (getattr(livestock, "farmer_name", None) or "").strip() or not livestock.farmer_id:
        return False
    local = (await session.execute(select(farmer_model).where(
        farmer_model.functional_record_id == livestock.farmer_id,
        farmer_model.record_status == "ACTIVE"))).scalars().all()
    name = _farmer_name(local[0]) if len(local) == 1 else None
    if not name:
        return False
    livestock.farmer_name = name
    return True

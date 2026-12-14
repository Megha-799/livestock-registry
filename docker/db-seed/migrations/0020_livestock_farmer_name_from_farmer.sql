-- G2R-837: Livestock records with no farmer name, so the register list shows
-- "-" as their record name.
--
-- The intake form names the farmer by Farmer ID only, and nothing copied the
-- name of that Farmer onto the record. The code now fills farmer_name from the
-- one active local Farmer with that Farmer ID when the record is approved
-- (farmer_reference/link.py fill_farmer_name). This gives records approved
-- before that the same name, and the record name the platform builds from it
-- (construct_record_name of the Livestock service: the farmer name only).
--
-- Only a blank farmer_name is filled, and only from exactly one active Farmer,
-- as the code does; a second run finds nothing to change.

WITH farmer AS (
    SELECT functional_record_id,
           COALESCE(NULLIF(btrim(farmer_name), ''),
                    NULLIF(btrim(concat_ws(' ', NULLIF(btrim(first_name), ''),
                                                NULLIF(btrim(middle_name), ''),
                                                NULLIF(btrim(last_name), ''))), '')) AS name
    FROM "public"."g2p_register_farmers"
    WHERE record_status = 'ACTIVE'
      AND functional_record_id IN (
          SELECT functional_record_id FROM "public"."g2p_register_farmers"
          WHERE record_status = 'ACTIVE'
          GROUP BY functional_record_id HAVING count(*) = 1)
)
UPDATE "public"."g2p_register_livestocks" l
SET farmer_name = f.name,
    record_name = f.name
FROM farmer f
WHERE f.functional_record_id = l.farmer_id
  AND f.name IS NOT NULL
  AND (l.farmer_name IS NULL OR btrim(l.farmer_name) = '');

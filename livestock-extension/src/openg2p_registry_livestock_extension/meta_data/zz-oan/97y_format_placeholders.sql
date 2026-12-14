-- Fields that take a fixed format show an example of it before anything is typed.
--
-- The animal's ear tag, the DA and supervisor mobile numbers and the farmer
-- identity fields were checked against a format but showed no hint of it, so
-- staff found out only from the error. Every editable widget for these fields
-- that has no placeholder gets a short example (the fields are narrow, and the
-- error message states the rule in full); a placeholder that is
-- already set is kept, so the event dialogs' ear tag hints and the Farmer lookup
-- are unchanged. The formats are the ones the checks use
-- (register_domain/services/identifier_rules.py, register-metadata/zzzzzz_field_rules.sql).
--
-- Only placeholders are added; a replay finds nothing to change.

CREATE OR REPLACE FUNCTION pg_temp.oan_format_placeholder(field text)
RETURNS text LANGUAGE sql IMMUTABLE AS $$
  SELECT CASE
    WHEN field IN ('ear_tag_id', 'new_ear_tag_id') THEN 'e.g. ET0000000123'
    WHEN field IN ('mobile_number', 'surveyor_mobile_number', 'supervisor_mobile_number')
      THEN 'e.g. 0911223344 or +251911223344'
    WHEN field = 'farmer_id' THEN 'FR- followed by 10 digits (or 12 for older IDs)'
    WHEN field = 'fayda_fan_id' THEN 'e.g. 1234 5678 9012 3456'
    WHEN field = 'fayda_fin' THEN 'e.g. 123456789012'
  END
$$;

CREATE OR REPLACE FUNCTION pg_temp.oan_add_format_placeholders(node jsonb)
RETURNS jsonb LANGUAGE plpgsql AS $$
DECLARE
  result jsonb;
  field text;
  hint text;
BEGIN
  IF jsonb_typeof(node) = 'array' THEN
    SELECT COALESCE(jsonb_agg(pg_temp.oan_add_format_placeholders(value) ORDER BY ord), '[]'::jsonb)
      INTO result FROM jsonb_array_elements(node) WITH ORDINALITY AS a(value, ord);
  ELSIF jsonb_typeof(node) = 'object' THEN
    SELECT COALESCE(jsonb_object_agg(key, pg_temp.oan_add_format_placeholders(value)), '{}'::jsonb)
      INTO result FROM jsonb_each(node);
    field := COALESCE(node->>'column-key',
                      CASE WHEN jsonb_typeof(node->'widget-data-path') = 'string'
                           THEN regexp_replace(node->>'widget-data-path', '^.*\.', '') END,
                      node->>'widget-id');
    hint := pg_temp.oan_format_placeholder(field);
    IF hint IS NOT NULL
       AND COALESCE(node->>'widget', node->>'widget-type') IS NOT NULL
       AND COALESCE(node->>'widget-readonly', 'false') <> 'true'
       AND NULLIF(btrim(COALESCE(node->>'widget-data-placeholder', '')), '') IS NULL THEN
      result := result || jsonb_build_object('widget-data-placeholder', hint);
    END IF;
  ELSE
    result := node;
  END IF;
  RETURN result;
END $$;

UPDATE public.g2p_register_sections
SET section_ui_schema = pg_temp.oan_add_format_placeholders(section_ui_schema::jsonb)
WHERE section_ui_schema IS NOT NULL
  AND section_id LIKE 'livestock\_%'
  AND pg_temp.oan_add_format_placeholders(section_ui_schema::jsonb) <> section_ui_schema::jsonb;

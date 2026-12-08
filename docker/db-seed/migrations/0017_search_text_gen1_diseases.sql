-- search_text of health and vital events after 0015 (openg2p-data PR #94).
--
-- 0015_master_data_gen1_codes.sql moved disease_type to the Gen1 codes
-- (LIVESTOCK_DISEASE_LSD -> lsd, ...) but left search_text, which the platform
-- built from disease_type when the record was saved (construct_search_text of
-- the health and vital event services). A migrated event was still found by
-- the old code and not by the new one. This replaces the old code in
-- search_text with the one 0015 wrote, as a whole word, so nothing else in the
-- text changes. Farmer and Livestock search_text hold none of the codes 0015
-- moves. Only an old code is ever replaced, so a re-run changes nothing; a
-- table without search_text is skipped.

CREATE TEMP TABLE gen1_disease_codes (old_code text PRIMARY KEY, new_code text) ON COMMIT DROP;
INSERT INTO gen1_disease_codes (old_code, new_code) VALUES
  ('LIVESTOCK_DISEASE_FMD', 'fmd'),
  ('LIVESTOCK_DISEASE_CBPP', 'cbpp'),
  ('LIVESTOCK_DISEASE_LSD', 'lsd'),
  ('LIVESTOCK_DISEASE_ANTHRAX', 'anthrax'),
  ('LIVESTOCK_DISEASE_BLACKLEG', 'blackleg'),
  ('LIVESTOCK_DISEASE_BOVINE_TB', 'bovine_tuberculosis'),
  ('LIVESTOCK_DISEASE_MASTITIS', 'mastitis'),
  ('LIVESTOCK_DISEASE_INTERNAL_PARASITES', 'endoparasitosis'),
  ('LIVESTOCK_DISEASE_EXTERNAL_PARASITES', 'ectoparasitosis'),
  ('LIVESTOCK_DISEASE_PPR', 'ppr'),
  ('LIVESTOCK_DISEASE_SHEEP_GOAT_POX', 'sgp'),
  ('LIVESTOCK_DISEASE_CCPP', 'ccpp'),
  ('LIVESTOCK_DISEASE_FOOT_ROT', 'foot_rot'),
  ('LIVESTOCK_DISEASE_BRUCELLOSIS', 'brucellosis'),
  ('LIVESTOCK_DISEASE_TRYPANOSOMIASIS', 'trypanosomiasis'),
  ('LIVESTOCK_DISEASE_CAMEL_POX', 'camel_pox'),
  ('LIVESTOCK_DISEASE_AFRICAN_HORSE_SICKNESS', 'african_horse_sickness');

DO $$
DECLARE r record;
BEGIN
  FOR r IN
    SELECT c.table_name
    FROM information_schema.columns c
    WHERE c.table_schema = current_schema() AND c.column_name = 'search_text'
      AND c.table_name IN ('g2p_register_health_events', 'g2p_register_vital_events')
  LOOP
    EXECUTE format(
      'UPDATE %1$I t SET search_text = (
         SELECT string_agg(COALESCE(d.new_code, w.word), '' '' ORDER BY w.n)
         FROM regexp_split_to_table(t.search_text, ''\s+'') WITH ORDINALITY AS w(word, n)
         LEFT JOIN gen1_disease_codes d ON d.old_code = w.word)
       WHERE EXISTS (SELECT 1 FROM regexp_split_to_table(t.search_text, ''\s+'') AS x(word)
                     JOIN gen1_disease_codes d ON d.old_code = x.word)',
      r.table_name);
  END LOOP;
END $$;

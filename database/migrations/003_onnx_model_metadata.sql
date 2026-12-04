-- Additive migration; preserves existing mock records and screening history.
BEGIN;
ALTER TABLE public.model_versions
    ADD COLUMN IF NOT EXISTS uncertain_margins TEXT,
    ADD COLUMN IF NOT EXISTS provenance TEXT;
COMMIT;

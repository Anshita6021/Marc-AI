ALTER TABLE companies
    ADD COLUMN business_notes TEXT NULL AFTER target_audience,
    ADD COLUMN brand_palette VARCHAR(255) NULL AFTER business_notes,
    ADD COLUMN visual_notes TEXT NULL AFTER brand_palette;

BEGIN IMMEDIATE;

UPDATE achievements
SET is_demo = 1
WHERE source IN ('seeded', 'simulated')
   OR provider_key LIKE 'SEED_%';

DELETE FROM achievement_unlocks
WHERE achievement_id IN (
    SELECT achievement_id
    FROM achievements
    WHERE is_demo = 1
       OR source IN ('seeded', 'simulated')
       OR provider_key LIKE 'SEED_%'
);

INSERT INTO app_settings(key, value)
VALUES ('achievement_samples_seeded', '1')
ON CONFLICT(key) DO UPDATE SET value = excluded.value;

COMMIT;

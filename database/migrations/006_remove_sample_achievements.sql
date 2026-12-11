DELETE FROM achievement_unlocks
WHERE achievement_id IN (
    SELECT achievement_id FROM achievements
    WHERE is_demo = 1
      AND source NOT IN ('seeded', 'simulated')
      AND (provider_key IS NULL OR provider_key NOT LIKE 'SEED_%')
);

DELETE FROM achievements
WHERE is_demo = 1
  AND source NOT IN ('seeded', 'simulated')
  AND (provider_key IS NULL OR provider_key NOT LIKE 'SEED_%');

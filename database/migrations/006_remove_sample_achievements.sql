DELETE FROM achievement_unlocks
WHERE achievement_id IN (
    SELECT achievement_id FROM achievements WHERE is_demo = 1
);

DELETE FROM achievements WHERE is_demo = 1;

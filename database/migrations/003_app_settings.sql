CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

INSERT OR IGNORE INTO app_settings (key, value) VALUES
('display_name', 'Player'),
('library_view', 'grid'),
('compact_cards', '1'),
('reduce_motion', '0'),
('show_recent_activity', '1');

ALTER TABLE films ADD COLUMN date_changed INTEGER NOT NULL DEFAULT 0;
CREATE TRIGGER mark_rescheduled AFTER UPDATE OF show_date ON films
WHEN OLD.show_date IS NOT NULL AND NEW.show_date IS NOT OLD.show_date
BEGIN
    UPDATE films SET date_changed = 1 WHERE id = NEW.id;
END;

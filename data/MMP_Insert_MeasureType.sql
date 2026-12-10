PRAGMA foreign_keys = ON;

-- ============================================================
-- MEASURETYPE seed data
-- Run this BEFORE MMP_Test_Data.sql (Ingredient and MealIngredient
-- have foreign keys to MeasureType).
-- name = canonical Pint unit name (checked with ureg.parse_units).
-- abbreviation = display text only (not meant to be parsed by Pint).
-- dimension = 'weight', 'volume', or 'count'.
-- 'count' replaces 'each' because Pint has no 'each' unit.
-- ============================================================

INSERT OR IGNORE INTO MeasureType (name, abbreviation, dimension) VALUES
    -- weight
    ('gram',        'g',     'weight'),
    ('kilogram',    'kg',    'weight'),
    ('ounce',       'oz',    'weight'),
    ('pound',       'lb',    'weight'),
    -- volume
    ('milliliter',  'mL',    'volume'),
    ('liter',       'L',     'volume'),
    ('teaspoon',    'tsp',   'volume'),
    ('tablespoon',  'tbsp',  'volume'),
    ('fluid_ounce', 'fl oz', 'volume'),
    ('cup',         'cup',   'volume'),
    ('pint',        'pt',    'volume'),
    ('quart',       'qt',    'volume'),
    ('gallon',      'gal',   'volume'),
    -- countable items
    ('count',       'ct',    'count');

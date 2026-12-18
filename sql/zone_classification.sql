-- CBD (Congestion Relief Zone) taxi-zone classification.
--
-- The toll zone is Manhattan south of and including 60th Street
-- (excluding the FDR Drive, West Side Highway/Route 9A and the Hugh L.
-- Carey Tunnel connections to West Street). TLC trip records only give
-- taxi-zone LocationIDs, not GPS traces, so zones must be classified
-- as in or out of the CBD.
--
-- Method: from the official TLC taxi-zone shapefile (NY State Plane
-- feet), a Manhattan zone is classified CBD if its polygon centroid
-- lies south of a straight line approximating 60th Street across
-- Manhattan. Governor's/Ellis/Liberty Island zones (103-105) are
-- excluded: they are not part of the Manhattan street network.
-- This gives the 38 LocationIDs below.
--
-- Validation against the data itself (January 2025, trips on/after
-- 5 Jan): 93-99.5% of trips picked up in these zones carry a
-- cbd_congestion_fee > 0, versus 3-9% of trips with neither end in
-- the list. Neighbouring zones just north of 60th (Lenox Hill,
-- Lincoln Square, Upper East Side South, Central Park) show
-- 42-68% fee incidence, because many of their trips end inside the
-- CBD -- exactly what a boundary approximation should produce.
--
-- Edge cases / known approximation:
--   * Clinton East/West, Midtown North, Sutton Place/Turtle Bay
--     North and Times Sq/Theatre District straddle 60th St; their
--     centroids are inside, so they are counted as CBD.
--   * Lenox Hill East/West, Lincoln Square East/West and Upper East
--     Side South straddle 60th St from the north; centroids are
--     outside, so they are counted as outside.
--   * Airports (JFK 132, LaGuardia 138, Newark 1) are outside.
--   * A trip that passes *through* the CBD with both ends outside
--     still pays the per-trip fee but is classified "outside" here.
--     That is one reason fee incidence outside is not zero.

CREATE OR REPLACE VIEW cbd_zones AS
SELECT * FROM (VALUES
    (4),   -- Alphabet City
    (12),  -- Battery Park
    (13),  -- Battery Park City
    (45),  -- Chinatown
    (48),  -- Clinton East
    (50),  -- Clinton West
    (68),  -- East Chelsea
    (79),  -- East Village
    (87),  -- Financial District North
    (88),  -- Financial District South
    (90),  -- Flatiron
    (100), -- Garment District
    (107), -- Gramercy
    (113), -- Greenwich Village North
    (114), -- Greenwich Village South
    (125), -- Hudson Sq
    (137), -- Kips Bay
    (144), -- Little Italy/NoLiTa
    (148), -- Lower East Side
    (158), -- Meatpacking/West Village West
    (161), -- Midtown Center
    (162), -- Midtown East
    (163), -- Midtown North
    (164), -- Midtown South
    (170), -- Murray Hill
    (186), -- Penn Station/Madison Sq West
    (209), -- Seaport
    (211), -- SoHo
    (224), -- Stuy Town/Peter Cooper Village
    (229), -- Sutton Place/Turtle Bay North
    (230), -- Times Sq/Theatre District
    (231), -- TriBeCa/Civic Center
    (232), -- Two Bridges/Seward Park
    (233), -- UN/Turtle Bay South
    (234), -- Union Sq
    (246), -- West Chelsea/Hudson Yards
    (249), -- West Village
    (261)  -- World Trade Center
) AS t(location_id);

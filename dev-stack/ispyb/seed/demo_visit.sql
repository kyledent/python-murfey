-- One visit with grids registered the way sample shipping (SCAUP) pushes them to ISPyB:
--   Shipping -> Dewar (Dewar.firstExperimentId = visit) -> Puck -> Grid Box -> BLSample.
-- SCAUP sets Container.sessionId on every container it pushes, and records each grid's
-- autoloader cassette slot in BLSample.subLocation and its grid-box position in
-- BLSample.location. Container.code only ever holds a registered barcode, which pucks can
-- have and grid boxes cannot. BLSample.support holds the grid's material, foil, mesh and
-- hole size (needs the proposed widening of the column to 255 characters).

INSERT INTO Person (givenName, familyName, login)
VALUES ('Demo', 'User', 'demo');
SET @person = LAST_INSERT_ID();

INSERT INTO Proposal (personId, title, proposalCode, proposalNumber, proposalType)
VALUES (@person, 'Cassette layout demonstration', 'cm', '40001', 'em');
SET @proposal = LAST_INSERT_ID();

INSERT INTO BLSession (proposalId, beamLineName, visit_number, startDate, endDate)
VALUES (@proposal, 'm12', 1, NOW() - INTERVAL 1 DAY, NOW() + INTERVAL 2 DAY);
SET @visit = LAST_INSERT_ID();

INSERT INTO Shipping (proposalId, shippingName, source)
VALUES (@proposal, 'cm40001-1 grids', 'eBIC-Scaup');
SET @shipping = LAST_INSERT_ID();

INSERT INTO Dewar (shippingId, code, firstExperimentId, source)
VALUES (@shipping, 'DEWAR-01', @visit, 'eBIC-Scaup');
SET @dewar = LAST_INSERT_ID();

INSERT INTO Container (dewarId, containerType, code, capacity, sessionId, source)
VALUES (@dewar, 'Puck', 'PUCK-01', 12, @visit, 'eBIC-Scaup');
SET @puck = LAST_INSERT_ID();

INSERT INTO Container (containerType, code, capacity, sessionId, parentContainerId, source)
VALUES ('Grid Box', NULL, 4, @visit, @puck, 'eBIC-Scaup');
SET @grid_box_1 = LAST_INSERT_ID();

INSERT INTO Container (containerType, code, capacity, sessionId, parentContainerId, source)
VALUES ('Grid Box', NULL, 4, @visit, @puck, 'eBIC-Scaup');
SET @grid_box_2 = LAST_INSERT_ID();

-- A grid box shipped on its own, outside any puck
INSERT INTO Container (containerType, code, capacity, sessionId, source)
VALUES ('Grid Box', NULL, 4, @visit, 'eBIC-Scaup');
SET @grid_box_3 = LAST_INSERT_ID();

INSERT INTO BLSample (containerId, name, location, subLocation, support, comments, source) VALUES
    (@grid_box_1, 'apoferritin-1', '1', 1, 'Quantifoil gold, Holey carbon, 300 mesh, R 1.2/1.3', 'reference grid', 'eBIC-Scaup'),
    (@grid_box_1, 'apoferritin-2', '2', 2, 'Quantifoil gold, Holey carbon, 300 mesh, R 1.2/1.3', NULL, 'eBIC-Scaup'),
    (@grid_box_1, 'ribosome-70S-a', '3', 3, 'Quantifoil copper, Holey carbon + 2nm C, 400 mesh, R 2/1', 'thin ice expected', 'eBIC-Scaup'),
    (@grid_box_1, 'ribosome-70S-b', '4', NULL, 'Quantifoil copper, Holey carbon + 2nm C, 400 mesh, R 2/1', 'spare, not loaded', 'eBIC-Scaup'),
    (@grid_box_2, 'proteasome-20S', '1', 4, 'Chameleon quantifoil active, Holey carbon + graphene oxide, 200 mesh, R 1.2/1.3', NULL, 'eBIC-Scaup'),
    (@grid_box_2, 'aldolase-1', '2', 5, 'UltrAuFoil, Gold foil on gold mesh, 300 mesh, R 1.2/1.3', NULL, 'eBIC-Scaup'),
    -- Same slot as aldolase-1, assigned in a different sample collection; no grid details given
    (@grid_box_3, 'GroEL-1', '1', 5, NULL, 'clashes with aldolase-1', 'eBIC-Scaup');

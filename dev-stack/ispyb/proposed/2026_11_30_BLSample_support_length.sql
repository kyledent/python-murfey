INSERT IGNORE INTO SchemaStatus (scriptName, schemaStatus) VALUES ('2026_11_30_BLSample_support_length.sql', 'ONGOING');

ALTER TABLE BLSample MODIFY support varchar(255) DEFAULT NULL COMMENT 'Sample support material, e.g. grid material, foil, mesh and hole size';

UPDATE SchemaStatus SET schemaStatus = 'DONE' WHERE scriptName = '2026_11_30_BLSample_support_length.sql';

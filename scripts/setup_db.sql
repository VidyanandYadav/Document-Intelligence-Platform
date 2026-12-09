-- =============================================================
-- EKIS Database Setup Script
-- Run once to create the database and application user.
-- =============================================================

-- Create the database with full Unicode support
CREATE DATABASE IF NOT EXISTS ekis_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

-- Create a dedicated application user
-- Using a named user (not root) limits blast radius if credentials leak
CREATE USER IF NOT EXISTS 'ekis_user'@'localhost'
  IDENTIFIED BY 'EkisPass2024!';

-- Grant only what the application needs on the ekis_db schema
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, DROP, INDEX, ALTER, REFERENCES
  ON ekis_db.*
  TO 'ekis_user'@'localhost';

FLUSH PRIVILEGES;

-- Verify setup
SELECT SCHEMA_NAME, DEFAULT_CHARACTER_SET_NAME, DEFAULT_COLLATION_NAME
  FROM information_schema.SCHEMATA
  WHERE SCHEMA_NAME = 'ekis_db';

SELECT User, Host FROM mysql.user WHERE User = 'ekis_user';

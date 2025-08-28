-- =============================================
-- SIBS Database Schema - Full Schema Master Script
-- Created: August 27, 2025
-- Purpose: Complete schema for SIBS, mapping, processed data, relationships, and deployment
-- =============================================

-- Step 1: SIBS Fields Reference Table
SOURCE 01_sibs_reference_table.sql;

-- Step 2: Customer Mapping Tables
SOURCE 02_mapping_tables.sql;

-- Step 3: Data Storage Schema
SOURCE 03_data_storage_schema.sql;

-- Step 4: Relationships, Constraints, Indexes, Triggers, Views, Procedures
SOURCE 04_relationships_constraints.sql;

-- Step 5: Sample SIBS Field Initialization
INSERT INTO sibs_fields_reference (field_id, field_name, field_category, data_type, max_length, is_nullable, description)
VALUES
  ('F20', 'External Material Group', 'Product', 'VARCHAR', 50, TRUE, 'Material group for external reference'),
  ('F2', 'Customer Style Number', 'Product', 'VARCHAR', 100, TRUE, 'Customer style number'),
  ('F2_1', 'Cust Style_1', 'Product', 'VARCHAR', 100, TRUE, 'Alternate customer style'),
  ('F5', 'Style Description', 'Product', 'TEXT', NULL, TRUE, 'Description of style'),
  ('F6', 'Color Code', 'Product', 'VARCHAR', 50, TRUE, 'Primary color code'),
  ('F7', 'Color Description', 'Product', 'VARCHAR', 255, TRUE, 'Color description'),
  ('C1', 'Season', 'Customer', 'VARCHAR', 20, TRUE, 'Season'),
  ('O9', 'Customer Purchase Order', 'Order', 'VARCHAR', 100, TRUE, 'Customer PO'),
  ('O10', 'Vendor Purchase Order', 'Order', 'VARCHAR', 100, TRUE, 'Vendor PO'),
  ('P1', 'FG Price (FOB)', 'Price', 'DECIMAL', NULL, TRUE, 'FOB price'),
  ('S1', 'QTY', 'Sales', 'DECIMAL', NULL, TRUE, 'Quantity'),
  ('B1', 'Booking Form Number', 'Booking', 'VARCHAR', 100, TRUE, 'Booking form number'),
  ('Z1', 'Ref Number / Buy Reference', 'Reference', 'VARCHAR', 100, TRUE, 'Reference number'),
  ('TBD', 'Buy Type (Bulk/Rapid/Sample)', 'Misc', 'ENUM', NULL, TRUE, 'Buy type');
-- Add more fields as needed for full initialization

-- Step 5: Sample Brand Initialization
INSERT INTO brands (brand_code, brand_name) VALUES
  ('LULU', 'Lululemon'),
  ('NIKE', 'Nike'),
  ('HAD', 'Haddad'),
  ('LAC', 'Lacoste'),
  ('VSI', 'VSI'),
  ('CK', 'Calvin Klein');

-- Step 5: Sample Mapping Session Initialization
INSERT INTO mapping_sessions (brand_id, session_name, file_name, started_by)
SELECT brand_id, CONCAT(brand_code, ' Initial Mapping'), NULL, 'admin' FROM brands;

-- Step 5: Sample Data Validation Rule
INSERT INTO data_validation_rules (sibs_field_id, rule_type, rule_expression, error_message, severity)
VALUES ('F2', 'required', 'NOT NULL', 'Customer Style Number is required', 'error');

-- Step 5: Sample Processed Data Row
INSERT INTO processed_buy_data (brand_id, source_file_name, F2_Customer_Style_Number, F5_Style_Description, O9_Customer_Purchase_Order, P1_FG_Price_FOB, S1_QTY)
VALUES (1, 'SampleSheet.xlsx', 'STY123', 'Yoga Pant', 'PO456', 25.50, 1000);

-- End of Full Schema Master Script

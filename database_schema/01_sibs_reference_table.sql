-- =============================================
-- SIBS Database Schema - Step 1: SIBS Fields Reference Table
-- Created: August 27, 2025
-- Purpose: Core SIBS field definitions and metadata
-- =============================================

-- SIBS Fields Reference Table
CREATE TABLE sibs_fields_reference (
    field_id VARCHAR(10) PRIMARY KEY,
    field_name VARCHAR(255) NOT NULL,
    field_category ENUM('Product', 'Order', 'Customer', 'Location', 'Price', 'Sales', 'Booking', 'Reference', 'Misc') NOT NULL,
    data_type ENUM('VARCHAR', 'TEXT', 'DECIMAL', 'INTEGER', 'DATE', 'DATETIME', 'ENUM', 'BOOLEAN') NOT NULL,
    max_length INT DEFAULT NULL,
    decimal_precision INT DEFAULT NULL,
    decimal_scale INT DEFAULT NULL,
    is_nullable BOOLEAN DEFAULT TRUE,
    default_value VARCHAR(255) DEFAULT NULL,
    validation_pattern VARCHAR(500) DEFAULT NULL,
    description TEXT DEFAULT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_category (field_category),
    INDEX idx_data_type (data_type),
    INDEX idx_field_name (field_name)
);

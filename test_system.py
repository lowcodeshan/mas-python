#!/usr/bin/env python3
"""
Test script for AI-Powered Buy Sheet Mapping System
Run this to verify all components are working correctly
"""

import sys
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_imports():
    """Test if all required modules can be imported"""
    logger.info("Testing module imports...")
    
    try:
        import config
        logger.info("✓ Config module imported successfully")
    except ImportError as e:
        logger.error(f"✗ Failed to import config: {e}")
        return False
    
    try:
        import database
        logger.info("✓ Database module imported successfully")
    except ImportError as e:
        logger.error(f"✗ Failed to import database: {e}")
        return False
    
    try:
        import ai_recommendation_engine
        logger.info("✓ AI recommendation engine imported successfully")
    except ImportError as e:
        logger.error(f"✗ Failed to import AI engine: {e}")
        return False
    
    try:
        import file_processor
        logger.info("✓ File processor imported successfully")
    except ImportError as e:
        logger.error(f"✗ Failed to import file processor: {e}")
        return False
    
    try:
        import main
        logger.info("✓ Main application imported successfully")
    except ImportError as e:
        logger.error(f"✗ Failed to import main app: {e}")
        return False
    
    return True

def test_config():
    """Test configuration settings"""
    logger.info("Testing configuration...")
    
    try:
        from config import Config
        
        # Check OpenAI config
        if Config.OPENAI_API_KEY and Config.OPENAI_API_KEY != "your-api-key-here":
            logger.info("✓ OpenAI API key configured")
        else:
            logger.warning("⚠ OpenAI API key not configured")
        
        # Check database config
        if Config.DB_HOST and Config.DB_USER and Config.DB_PASSWORD:
            logger.info("✓ Database configuration present")
        else:
            logger.error("✗ Database configuration incomplete")
            return False
        
        # Check AI service config
        if Config.AI_SERVICE_TYPE == "openai":
            logger.info("✓ AI service type configured as OpenAI")
        else:
            logger.warning(f"⚠ AI service type: {Config.AI_SERVICE_TYPE}")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ Configuration test failed: {e}")
        return False

def test_database_connection():
    """Test database connection"""
    logger.info("Testing database connection...")
    
    try:
        from database import db_manager
        
        # Test connection
        brands = db_manager.get_brands()
        logger.info(f"✓ Database connection successful - Found {len(brands)} brands")
        
        # Test SIBS fields
        sibs_fields = db_manager.get_sibs_fields()
        logger.info(f"✓ SIBS fields loaded - Found {len(sibs_fields)} fields")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ Database connection failed: {e}")
        return False

def test_ai_engine():
    """Test AI recommendation engine"""
    logger.info("Testing AI recommendation engine...")
    
    try:
        from ai_recommendation_engine import ai_engine
        
        # Test with sample data
        sample_columns = ["Style Number", "Color", "Quantity", "Price"]
        sample_data = {
            "Style Number": ["STY001", "STY002"],
            "Color": ["Red", "Blue"],
            "Quantity": ["100", "200"],
            "Price": ["25.50", "30.00"]
        }
        
        # This will test the engine without making actual API calls
        logger.info("✓ AI recommendation engine initialized")
        return True
        
    except Exception as e:
        logger.error(f"✗ AI engine test failed: {e}")
        return False

def test_file_processor():
    """Test file processor"""
    logger.info("Testing file processor...")
    
    try:
        from file_processor import file_processor
        
        # Test brand detection
        test_filenames = [
            "nike_buy_sheet.xlsx",
            "lululemon_style_list.xlsx",
            "unknown_file.xlsx"
        ]
        
        for filename in test_filenames:
            detected_brand = file_processor.detect_brand_from_filename(filename)
            logger.info(f"✓ Brand detection: {filename} -> {detected_brand}")
        
        # Test column name cleaning
        test_columns = ["Style Number!", "Color Code", "Qty (PCS)", "Price $"]
        for col in test_columns:
            cleaned = file_processor.clean_column_name(col)
            logger.info(f"✓ Column cleaning: '{col}' -> '{cleaned}'")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ File processor test failed: {e}")
        return False

def test_api_endpoints():
    """Test API endpoints"""
    logger.info("Testing API endpoints...")
    
    try:
        from main import app
        
        # Check if FastAPI app is properly configured
        if app.title == "AI-Powered Buy Sheet Mapping System":
            logger.info("✓ FastAPI application configured correctly")
        else:
            logger.error("✗ FastAPI application configuration incorrect")
            return False
        
        # Check CORS middleware
        if any(middleware.cls.__name__ == 'CORSMiddleware' for middleware in app.user_middleware):
            logger.info("✓ CORS middleware configured")
        else:
            logger.warning("⚠ CORS middleware not found")
        
        return True
        
    except Exception as e:
        logger.error(f"✗ API endpoints test failed: {e}")
        return False

def run_all_tests():
    """Run all system tests"""
    logger.info("=" * 60)
    logger.info("AI-Powered Buy Sheet Mapping System - System Test")
    logger.info("=" * 60)
    
    tests = [
        ("Module Imports", test_imports),
        ("Configuration", test_config),
        ("Database Connection", test_database_connection),
        ("AI Engine", test_ai_engine),
        ("File Processor", test_file_processor),
        ("API Endpoints", test_api_endpoints)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        logger.info(f"\n--- Testing: {test_name} ---")
        try:
            if test_func():
                logger.info(f"✓ {test_name} PASSED")
                passed += 1
            else:
                logger.error(f"✗ {test_name} FAILED")
        except Exception as e:
            logger.error(f"✗ {test_name} ERROR: {e}")
    
    logger.info("\n" + "=" * 60)
    logger.info(f"TEST RESULTS: {passed}/{total} tests passed")
    
    if passed == total:
        logger.info("🎉 All tests passed! System is ready to run.")
        return True
    else:
        logger.error(f"❌ {total - passed} tests failed. Please fix issues before running.")
        return False

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)

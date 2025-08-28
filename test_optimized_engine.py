#!/usr/bin/env python3
"""
Test the Optimized AI Recommendation Engine
"""
import logging
from ai_recommendation_engine_v2 import optimized_ai_engine

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_optimized_engine():
    """Test the optimized AI engine"""
    print("🧪 Testing Optimized AI Recommendation Engine")
    print("=" * 50)
    
    # Test data
    test_columns = [
        "Brand",
        "Style Number", 
        "Color Code",
        "Size",
        "Quantity",
        "Price",
        "Season",
        "Department",
        "Vendor Reference",
        "Customer PO",
        "Ship Date",
        "Notes",
        "Material Type",
        "Gender",
        "Age Group"
    ]
    
    brand_id = 1  # Nike
    brand_name = "Nike"
    
    print(f"📊 Testing with {len(test_columns)} columns")
    print(f"🏷️  Brand: {brand_name}")
    print(f"🔢 Brand ID: {brand_id}")
    print()
    
    try:
        # Test the optimized engine
        print("🚀 Generating recommendations...")
        recommendations = optimized_ai_engine.generate_recommendations_optimized(
            columns=test_columns,
            brand_id=brand_id,
            brand_name=brand_name
        )
        
        print(f"✅ Successfully generated {len(recommendations)} recommendations")
        print()
        
        # Display results
        print("📋 RECOMMENDATIONS:")
        print("-" * 50)
        
        for i, rec in enumerate(recommendations, 1):
            print(f"{i:2d}. {rec['source_column']:<20} → {rec['suggested_sibs_name'] or 'No Match':<30} (Confidence: {rec['confidence_score']:.2f})")
            print(f"    Type: {rec['recommendation_type']:<15} | SIBS Field: {rec['suggested_sibs_field'] or 'None'}")
            if rec['ai_model_version']:
                print(f"    AI Model: {rec['ai_model_version']}")
            print()
        
        # Summary statistics
        ai_suggestions = sum(1 for r in recommendations if r['recommendation_type'] == 'ai_suggestion')
        rule_based = sum(1 for r in recommendations if r['recommendation_type'] in ['exact', 'fuzzy', 'pattern_based'])
        no_match = sum(1 for r in recommendations if r['recommendation_type'] == 'no_match')
        
        print("📊 SUMMARY:")
        print(f"   • Total Columns: {len(test_columns)}")
        print(f"   • Rule-based Matches: {rule_based}")
        print(f"   • AI Suggestions: {ai_suggestions}")
        print(f"   • No Matches: {no_match}")
        print(f"   • AI Calls Made: {ai_suggestions} (vs {len(test_columns)} in old system)")
        
        if ai_suggestions > 0:
            reduction = ((len(test_columns) - ai_suggestions) / len(test_columns)) * 100
            print(f"   • AI Call Reduction: {reduction:.1f}%")
        
        print()
        print("🎉 Test completed successfully!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        logger.error(f"Test error: {e}")
        return False
    
    return True

if __name__ == "__main__":
    test_optimized_engine()

import openai
import logging
from typing import List, Dict, Any, Optional
from difflib import SequenceMatcher
import re
from config import Config
from database import db_manager
from rate_limiter import openai_rate_limiter

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AIRecommendationEngine:
    def __init__(self):
        self.config = Config()
        self.client = openai.OpenAI(api_key=self.config.OPENAI_API_KEY)
        self.sibs_fields = None
        self.brand_patterns = {}
    
    def _load_sibs_fields(self):
        """Load SIBS fields from database"""
        if self.sibs_fields is None:
            try:
                self.sibs_fields = db_manager.get_sibs_fields()
                logger.info(f"Loaded {len(self.sibs_fields)} SIBS fields")
            except Exception as e:
                logger.error(f"Failed to load SIBS fields: {e}")
                raise
    
    def _load_brand_patterns(self, brand_id: int):
        """Load brand-specific learning patterns"""
        if brand_id not in self.brand_patterns:
            try:
                patterns = db_manager.get_brand_mappings(brand_id)
                self.brand_patterns[brand_id] = patterns
                logger.info(f"Loaded {len(patterns)} patterns for brand {brand_id}")
            except Exception as e:
                logger.error(f"Failed to load brand patterns: {e}")
                self.brand_patterns[brand_id] = []
    
    def _calculate_similarity(self, str1: str, str2: str) -> float:
        """Calculate string similarity using SequenceMatcher"""
        return SequenceMatcher(None, str1.lower(), str2.lower()).ratio()
    
    def _find_exact_matches(self, column_name: str) -> List[Dict[str, Any]]:
        """Find exact matches in SIBS fields"""
        matches = []
        column_lower = column_name.lower()
        
        for field in self.sibs_fields:
            field_name_lower = field['field_name'].lower()
            if column_lower == field_name_lower:
                matches.append({
                    'field': field,
                    'confidence': 1.0,
                    'match_type': 'exact'
                })
        
        return matches
    
    def _find_fuzzy_matches(self, column_name: str, threshold: float = 0.8) -> List[Dict[str, Any]]:
        """Find fuzzy matches in SIBS fields"""
        matches = []
        column_lower = column_name.lower()
        
        for field in self.sibs_fields:
            field_name_lower = field['field_name'].lower()
            similarity = self._calculate_similarity(column_lower, field_name_lower)
            
            if similarity >= threshold:
                matches.append({
                    'field': field,
                    'confidence': similarity,
                    'match_type': 'fuzzy'
                })
        
        # Sort by confidence (highest first)
        matches.sort(key=lambda x: x['confidence'], reverse=True)
        return matches
    
    def _find_brand_pattern_matches(self, column_name: str, brand_id: int) -> List[Dict[str, Any]]:
        """Find matches based on brand-specific learning patterns"""
        matches = []
        self._load_brand_patterns(brand_id)
        
        for pattern in self.brand_patterns.get(brand_id, []):
            similarity = self._calculate_similarity(column_name, pattern['source_pattern'])
            if similarity >= 0.7:  # Lower threshold for pattern matching
                # Find the corresponding SIBS field
                for field in self.sibs_fields:
                    if field['field_id'] == pattern['target_sibs_field']:
                        # Calculate confidence based on success rate and similarity
                        total_attempts = pattern['success_count'] + pattern['failure_count']
                        success_rate = pattern['success_count'] / total_attempts if total_attempts > 0 else 0
                        confidence = (similarity * 0.6) + (success_rate * 0.4)
                        
                        matches.append({
                            'field': field,
                            'confidence': confidence,
                            'match_type': 'pattern_based',
                            'success_rate': success_rate,
                            'total_attempts': total_attempts
                        })
                        break
        
        return matches
    
    def _get_ai_suggestions(self, column_name: str, column_context: str, brand_name: str) -> List[Dict[str, Any]]:
        """Get AI-powered suggestions using OpenAI"""
        try:
            # Apply rate limiting
            openai_rate_limiter.wait_if_needed()
            logger.info(f"Rate limiter status: {openai_rate_limiter.get_status()}")
            # Prepare context for AI
            sibs_context = "\n".join([
                f"- {field['field_id']}: {field['field_name']} ({field['field_category']})"
                for field in self.sibs_fields[:20]  # Limit context size
            ])
            
            prompt = f"""
            You are an expert in mapping customer buy sheet columns to standardized SIBS (Standardized Inventory and Buy Sheets) fields.
            
            Brand: {brand_name}
            Column Name: {column_name}
            Column Context: {column_context}
            
            Available SIBS Fields:
            {sibs_context}
            
            Based on the column name and context, suggest the most appropriate SIBS field mapping.
            Return your response in this exact format:
            FIELD_ID|CONFIDENCE_SCORE|REASONING
            
            Example: F2|0.95|This column contains customer style numbers which matches the Customer Style Number field
            """
            
            response = self.client.chat.completions.create(
                model=self.config.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=150,
                temperature=0.1
            )
            
            ai_response = response.choices[0].message.content.strip()
            
            # Parse AI response
            if '|' in ai_response:
                parts = ai_response.split('|')
                if len(parts) >= 2:
                    field_id = parts[0].strip()
                    confidence_str = parts[1].strip()
                    
                    try:
                        confidence = float(confidence_str)
                        # Find the corresponding SIBS field
                        for field in self.sibs_fields:
                            if field['field_id'] == field_id:
                                return [{
                                    'field': field,
                                    'confidence': confidence,
                                    'match_type': 'ai_suggestion',
                                    'ai_reasoning': parts[2] if len(parts) > 2 else 'AI suggested mapping'
                                }]
                    except ValueError:
                        logger.warning(f"Invalid confidence score from AI: {confidence_str}")
            
            return []
            
        except Exception as e:
            if "insufficient_quota" in str(e) or "quota" in str(e).lower():
                logger.warning("OpenAI quota exceeded. Using rule-based suggestions only.")
            else:
                logger.error(f"AI suggestion error: {e}")
            return []
    
    def generate_recommendations(self, columns: List[str], brand_id: int, 
                               brand_name: str, sample_data: Dict[str, List[str]] = None) -> List[Dict[str, Any]]:
        """Generate mapping recommendations for all columns"""
        self._load_sibs_fields()
        
        recommendations = []
        ai_calls_made = 0  # Track AI calls to respect rate limits
        
        for i, column_name in enumerate(columns):
            column_recommendations = []
            
            # 1. Check for exact matches
            exact_matches = self._find_exact_matches(column_name)
            column_recommendations.extend(exact_matches)
            
            # 2. Check for fuzzy matches
            fuzzy_matches = self._find_fuzzy_matches(column_name, self.config.FUZZY_MATCH_THRESHOLD)
            column_recommendations.extend(fuzzy_matches)
            
            # 3. Check brand-specific patterns
            pattern_matches = self._find_brand_pattern_matches(column_name, brand_id)
            column_recommendations.extend(pattern_matches)
            
            # 4. Get AI suggestions (if no good matches found and within rate limits)
            if (not column_recommendations or max(r['confidence'] for r in column_recommendations) < 0.8) and ai_calls_made < self.config.MAX_AI_CALLS_PER_FILE:
                try:
                    column_context = ""
                    if sample_data and column_name in sample_data:
                        # Get first few sample values for context
                        sample_values = sample_data[column_name][:3]
                        column_context = f"Sample values: {', '.join(str(v) for v in sample_values)}"
                    
                    ai_suggestions = self._get_ai_suggestions(column_name, column_context, brand_name)
                    column_recommendations.extend(ai_suggestions)
                    ai_calls_made += 1
                    logger.info(f"AI suggestion made for column '{column_name}'. AI calls: {ai_calls_made}/{self.config.MAX_AI_CALLS_PER_FILE}")
                except Exception as e:
                    if "insufficient_quota" in str(e) or "quota" in str(e).lower():
                        logger.warning(f"OpenAI quota exceeded for column '{column_name}'. Skipping AI suggestions.")
                    elif "429" in str(e) or "too many requests" in str(e).lower():
                        logger.warning(f"Rate limit hit for column '{column_name}'. Skipping remaining AI suggestions.")
                        ai_calls_made = self.config.MAX_AI_CALLS_PER_FILE  # Stop making AI calls
                    else:
                        logger.error(f"AI suggestion failed for column '{column_name}': {e}")
                    # Continue with rule-based suggestions only
            
            # Sort by confidence and take top 3
            column_recommendations.sort(key=lambda x: x['confidence'], reverse=True)
            top_recommendations = column_recommendations[:3]
            
            # Create recommendation object
            if top_recommendations:
                best_match = top_recommendations[0]
                recommendation = {
                    'source_column': column_name,
                    'column_index': i,
                    'suggested_sibs_field': best_match['field']['field_id'],
                    'suggested_sibs_name': best_match['field']['field_name'],
                    'confidence_score': best_match['confidence'],
                    'recommendation_type': best_match['match_type'],
                    'ai_model_version': self.config.OPENAI_MODEL if best_match['match_type'] == 'ai_suggestion' else None,
                    'all_suggestions': [
                        {
                            'sibs_field': r['field']['field_id'],
                            'sibs_name': r['field']['field_name'],
                            'confidence': r['confidence'],
                            'match_type': r['match_type']
                        }
                        for r in top_recommendations
                    ]
                }
                
                # Add additional context
                if best_match['match_type'] == 'pattern_based':
                    recommendation['success_rate'] = best_match.get('success_rate', 0)
                    recommendation['total_attempts'] = best_match.get('total_attempts', 0)
                elif best_match['match_type'] == 'ai_suggestion':
                    recommendation['ai_reasoning'] = best_match.get('ai_reasoning', 'AI suggested mapping')
                
                recommendations.append(recommendation)
            else:
                # No recommendations found
                recommendations.append({
                    'source_column': column_name,
                    'column_index': i,
                    'suggested_sibs_field': None,
                    'suggested_sibs_name': None,
                    'confidence_score': 0.0,
                    'recommendation_type': 'no_match',
                    'ai_model_version': None,
                    'all_suggestions': []
                })
        
        return recommendations
    
    def learn_from_feedback(self, brand_id: int, source_column: str, 
                           target_sibs_field: str, success: bool) -> None:
        """Learn from user feedback to improve future recommendations"""
        try:
            db_manager.update_learning_pattern(brand_id, source_column, target_sibs_field, success)
            
            # Update local cache
            if brand_id in self.brand_patterns:
                # Refresh patterns for this brand
                del self.brand_patterns[brand_id]
            
            logger.info(f"Updated learning pattern for brand {brand_id}: {source_column} -> {target_sibs_field} (success: {success})")
            
        except Exception as e:
            logger.error(f"Failed to update learning pattern: {e}")

# Global AI engine instance
ai_engine = AIRecommendationEngine()

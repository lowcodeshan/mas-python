import openai
import logging
from typing import List, Dict, Any, Optional, Tuple
from difflib import SequenceMatcher
import re
from config import Config
from database import db_manager
from rate_limiter import openai_rate_limiter

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OptimizedAIRecommendationEngine:
    """
    Optimized AI engine that minimizes API calls through:
    1. Batch processing of multiple columns
    2. Smart prioritization of which columns need AI
    3. Hierarchical mapping strategies
    """
    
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
    
    def _get_rule_based_matches(self, column_name: str, brand_id: int) -> List[Dict[str, Any]]:
        """Get all rule-based matches for a column (no AI)"""
        matches = []
        
        # 1. Exact matches
        for field in self.sibs_fields:
            field_name_lower = field['field_name'].lower()
            if column_name.lower() == field_name_lower:
                matches.append({
                    'field': field,
                    'confidence': 1.0,
                    'match_type': 'exact'
                })
        
        # 2. Fuzzy matches
        for field in self.sibs_fields:
            field_name_lower = field['field_name'].lower()
            similarity = self._calculate_similarity(column_name, field_name_lower)
            if similarity >= self.config.FUZZY_MATCH_THRESHOLD:
                matches.append({
                    'field': field,
                    'confidence': similarity,
                    'match_type': 'fuzzy'
                })
        
        # 3. Brand pattern matches
        for pattern in self.brand_patterns.get(brand_id, []):
            similarity = self._calculate_similarity(column_name, pattern['source_pattern'])
            if similarity >= 0.7:
                for field in self.sibs_fields:
                    if field['field_id'] == pattern['target_sibs_field']:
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
        
        # Sort by confidence
        matches.sort(key=lambda x: x['confidence'], reverse=True)
        return matches
    
    def _identify_columns_needing_ai(self, all_columns: List[str], rule_based_results: Dict[str, List[Dict]]) -> List[Dict[str, Any]]:
        """Identify which columns actually need AI help"""
        columns_needing_ai = []
        
        for column_name in all_columns:
            column_matches = rule_based_results.get(column_name, [])
            
            # Column needs AI if:
            # 1. No matches found, OR
            # 2. Best match has low confidence (< 0.6), OR
            # 3. Column name is ambiguous (contains common words)
            
            needs_ai = False
            confidence = 0.0
            
            if column_matches:
                confidence = column_matches[0]['confidence']
                needs_ai = confidence < 0.6
            else:
                needs_ai = True
            
            # Check if column name is ambiguous
            ambiguous_words = ['code', 'number', 'id', 'reference', 'description', 'name', 'type', 'category']
            is_ambiguous = any(word in column_name.lower() for word in ambiguous_words)
            
            if needs_ai or (is_ambiguous and confidence < 0.8):
                columns_needing_ai.append({
                    'column_name': column_name,
                    'current_confidence': confidence,
                    'is_ambiguous': is_ambiguous,
                    'priority': 'high' if confidence < 0.4 else 'medium'
                })
        
        # Sort by priority and limit to reasonable number
        columns_needing_ai.sort(key=lambda x: (x['priority'] == 'high', x['current_confidence']))
        max_ai_columns = min(len(columns_needing_ai), 8)  # Limit to 8 columns max
        
        logger.info(f"Identified {len(columns_needing_ai)} columns needing AI, processing top {max_ai_columns}")
        return columns_needing_ai[:max_ai_columns]
    
    def _get_batch_ai_suggestions(self, columns_needing_ai: List[Dict], brand_name: str, sample_data: Dict[str, List[str]] = None) -> Dict[str, List[Dict[str, Any]]]:
        """Get AI suggestions for multiple columns in one call"""
        try:
            # Apply rate limiting
            openai_rate_limiter.wait_if_needed()
            logger.info(f"Rate limiter status: {openai_rate_limiter.get_status()}")
            
            # Prepare context for AI
            sibs_context = "\n".join([
                f"- {field['field_id']}: {field['field_name']} ({field['field_category']})"
                for field in self.sibs_fields[:30]  # More context for batch processing
            ])
            
            # Format columns for batch processing
            columns_info = []
            for col_info in columns_needing_ai:
                column_name = col_info['column_name']
                context = ""
                if sample_data and column_name in sample_data:
                    sample_values = sample_data[column_name][:2]
                    context = f"Sample values: {', '.join(str(v) for v in sample_values)}"
                
                columns_info.append(f"Column: {column_name} | Context: {context}")
            
            columns_text = "\n".join(columns_info)
            
            prompt = f"""
            You are an expert in mapping customer buy sheet columns to standardized SIBS (Standardized Inventory and Buy Sheets) fields.
            
            Brand: {brand_name}
            
            Please map these columns to the most appropriate SIBS fields:
            {columns_text}
            
            Available SIBS Fields:
            {sibs_context}
            
            Return your response in this exact format (one mapping per line):
            COLUMN_NAME|FIELD_ID|CONFIDENCE_SCORE|REASONING
            
            Example:
            Brand|F30|0.95|Brand column maps to Product Family field
            Style Number|F2|0.98|Style number maps to Customer Style Number field
            
            Important: Only return the mappings, no other text.
            """
            
            response = self.client.chat.completions.create(
                model=self.config.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=300,
                temperature=0.1
            )
            
            ai_response = response.choices[0].message.content.strip()
            logger.info(f"AI batch response received for {len(columns_needing_ai)} columns")
            
            # Parse batch response
            return self._parse_batch_ai_response(ai_response, columns_needing_ai)
            
        except Exception as e:
            if "insufficient_quota" in str(e) or "quota" in str(e).lower():
                logger.warning("OpenAI quota exceeded. Using rule-based suggestions only.")
            elif "429" in str(e) or "too many requests" in str(e).lower():
                logger.warning("Rate limit hit. Using rule-based suggestions only.")
            else:
                logger.error(f"AI batch suggestion error: {e}")
            return {}
    
    def _parse_batch_ai_response(self, ai_response: str, columns_needing_ai: List[Dict]) -> Dict[str, List[Dict[str, Any]]]:
        """Parse the batch AI response"""
        results = {}
        
        try:
            lines = ai_response.strip().split('\n')
            
            for line in lines:
                if '|' in line:
                    parts = line.split('|')
                    if len(parts) >= 3:
                        column_name = parts[0].strip()
                        field_id = parts[1].strip()
                        confidence_str = parts[2].strip()
                        reasoning = parts[3].strip() if len(parts) > 3 else 'AI suggested mapping'
                        
                        try:
                            confidence = float(confidence_str)
                            
                            # Find the corresponding SIBS field
                            for field in self.sibs_fields:
                                if field['field_id'] == field_id:
                                    results[column_name] = [{
                                        'field': field,
                                        'confidence': confidence,
                                        'match_type': 'ai_suggestion',
                                        'ai_reasoning': reasoning
                                    }]
                                    break
                        except ValueError:
                            logger.warning(f"Invalid confidence score from AI: {confidence_str}")
                            
        except Exception as e:
            logger.error(f"Error parsing batch AI response: {e}")
        
        logger.info(f"Successfully parsed AI suggestions for {len(results)} columns")
        return results
    
    def _merge_ai_suggestions(self, rule_based_results: Dict[str, List[Dict]], ai_suggestions: Dict[str, List[Dict]]):
        """Merge AI suggestions with rule-based results"""
        for column_name, ai_matches in ai_suggestions.items():
            if column_name in rule_based_results:
                # Add AI suggestions to existing results
                rule_based_results[column_name].extend(ai_matches)
                # Re-sort by confidence
                rule_based_results[column_name].sort(key=lambda x: x['confidence'], reverse=True)
            else:
                # Create new entry for this column
                rule_based_results[column_name] = ai_matches
    
    def _apply_fallback_mappings(self, rule_based_results: Dict[str, List[Dict]], all_columns: List[str]):
        """Apply fallback mappings for columns with no suggestions"""
        for column_name in all_columns:
            if column_name not in rule_based_results or not rule_based_results[column_name]:
                # No suggestions found - create fallback
                rule_based_results[column_name] = [{
                    'field': None,
                    'confidence': 0.0,
                    'match_type': 'no_match'
                }]
    
    def generate_recommendations_optimized(self, columns: List[str], brand_id: int, 
                                         brand_name: str, sample_data: Dict[str, List[str]] = None) -> List[Dict[str, Any]]:
        """Generate mapping recommendations with minimal AI calls"""
        self._load_sibs_fields()
        self._load_brand_patterns(brand_id)
        
        logger.info(f"Starting optimized recommendation generation for {len(columns)} columns")
        
        # Phase 1: Get all rule-based matches (no AI calls)
        rule_based_results = {}
        for column_name in columns:
            rule_based_results[column_name] = self._get_rule_based_matches(column_name, brand_id)
        
        # Phase 2: Identify columns that need AI help
        columns_needing_ai = self._identify_columns_needing_ai(columns, rule_based_results)
        
        # Phase 3: Single AI call for all problematic columns
        if columns_needing_ai:
            logger.info(f"Making single AI call for {len(columns_needing_ai)} columns")
            ai_suggestions = self._get_batch_ai_suggestions(columns_needing_ai, brand_name, sample_data)
            self._merge_ai_suggestions(rule_based_results, ai_suggestions)
        else:
            logger.info("No columns need AI assistance - using rule-based suggestions only")
        
        # Phase 4: Apply fallback mappings
        self._apply_fallback_mappings(rule_based_results, columns)
        
        # Phase 5: Convert to final format
        final_recommendations = []
        for i, column_name in enumerate(columns):
            column_matches = rule_based_results.get(column_name, [])
            
            if column_matches and column_matches[0]['field']:
                best_match = column_matches[0]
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
                            'sibs_field': r['field']['field_id'] if r['field'] else None,
                            'sibs_name': r['field']['field_name'] if r['field'] else None,
                            'confidence': r['confidence'],
                            'match_type': r['match_type']
                        }
                        for r in column_matches[:3]  # Top 3 suggestions
                    ]
                }
                
                # Add additional context
                if best_match['match_type'] == 'pattern_based':
                    recommendation['success_rate'] = best_match.get('success_rate', 0)
                    recommendation['total_attempts'] = best_match.get('total_attempts', 0)
                elif best_match['match_type'] == 'ai_suggestion':
                    recommendation['ai_reasoning'] = best_match.get('ai_reasoning', 'AI suggested mapping')
                
                # Ensure we have multiple suggestions for the dropdown
                if len(column_matches) < 3:
                    # Add more suggestions from SIBS fields if we don't have enough
                    additional_suggestions = self._get_additional_suggestions(column_name, column_matches)
                    recommendation['all_suggestions'].extend(additional_suggestions)
                    logger.info(f"Added {len(additional_suggestions)} additional suggestions for column '{column_name}'")
                
                # Always ensure we have at least 3 suggestions total
                if len(recommendation['all_suggestions']) < 3:
                    logger.info(f"Column '{column_name}' has only {len(recommendation['all_suggestions'])} suggestions, adding more...")
                    more_suggestions = self._get_additional_suggestions(column_name, column_matches)
                    recommendation['all_suggestions'].extend(more_suggestions[:3 - len(recommendation['all_suggestions'])])
                
                final_recommendations.append(recommendation)
            else:
                # No recommendations found - generate fallback suggestions
                logger.info(f"Column '{column_name}' has no matches, generating fallback suggestions...")
                fallback_suggestions = self._get_additional_suggestions(column_name, [])
                fallback_suggestions = fallback_suggestions[:3]  # Limit to 3 suggestions
                logger.info(f"Generated {len(fallback_suggestions)} fallback suggestions for '{column_name}': {[s['sibs_name'] for s in fallback_suggestions]}")
                
                final_recommendations.append({
                    'source_column': column_name,
                    'column_index': i,
                    'suggested_sibs_field': None,
                    'suggested_sibs_name': None,
                    'confidence_score': 0.0,
                    'recommendation_type': 'no_match',
                    'ai_model_version': None,
                    'all_suggestions': fallback_suggestions
                })
        
        logger.info(f"Generated {len(final_recommendations)} recommendations with minimal AI usage")
        return final_recommendations
    
    def _get_additional_suggestions(self, column_name: str, existing_matches: List[Dict]) -> List[Dict[str, Any]]:
        """Generate additional SIBS field suggestions for the dropdown"""
        additional_suggestions = []
        
        # Get existing field IDs to avoid duplicates
        existing_field_ids = {match['field']['field_id'] for match in existing_matches if match['field']}
        
        # Strategy 1: Look for similar field names
        for field in self.sibs_fields:
            if field['field_id'] not in existing_field_ids:
                similarity = self._calculate_similarity(column_name, field['field_name'])
                if 0.3 <= similarity < 0.8:  # Lower threshold for additional suggestions
                    additional_suggestions.append({
                        'sibs_field': field['field_id'],
                        'sibs_name': field['field_name'],
                        'confidence': similarity,
                        'match_type': 'similar_field'
                    })
        
        # Strategy 2: Look for fields in the same category
        column_words = set(column_name.lower().split())
        for field in self.sibs_fields:
            if field['field_id'] not in existing_field_ids:
                field_words = set(field['field_name'].lower().split())
                # Check if there's any word overlap
                if column_words & field_words:  # Intersection
                    similarity = len(column_words & field_words) / len(column_words | field_words)
                    if similarity >= 0.2:
                        additional_suggestions.append({
                            'sibs_field': field['field_id'],
                            'sibs_name': field['field_name'],
                            'confidence': similarity,
                            'match_type': 'category_match'
                        })
        
        # Strategy 3: Add some common SIBS fields as fallbacks
        common_fields = ['F1', 'F2', 'F6', 'F9', 'S1', 'O1', 'O2', 'C1']  # Common field IDs
        for field_id in common_fields:
            if field_id not in existing_field_ids:
                field = next((f for f in self.sibs_fields if f['field_id'] == field_id), None)
                if field:
                    additional_suggestions.append({
                        'sibs_field': field['field_id'],
                        'sibs_name': field['field_name'],
                        'confidence': 0.1,  # Low confidence for fallback
                        'match_type': 'common_field'
                    })
        
        # Sort by confidence and limit to reasonable number
        additional_suggestions.sort(key=lambda x: x['confidence'], reverse=True)
        return additional_suggestions[:5]  # Return top 5 additional suggestions
    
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

# Global optimized AI engine instance
optimized_ai_engine = OptimizedAIRecommendationEngine()

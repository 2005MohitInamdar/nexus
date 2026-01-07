"""
ATS System Configuration
"""
import os
from typing import Dict, Any

class ATSConfig:
    """Configuration for the ATS system"""
    
    # OpenRouter API Configuration
    OPENROUTER_API_KEY = os.getenv('OPENROUTER_API_KEY', '')
    OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1/chat/completions"
    
    # DeepSeek Model Configuration
    DEEPSEEK_MODEL = "deepseek/deepseek-r1"
    DEEPSEEK_TEMPERATURE = 0.3
    DEEPSEEK_MAX_TOKENS = 2000
    DEEPSEEK_TOP_P = 0.9
    
    # ATS Processing Configuration
    ATS_BATCH_SIZE = 5  # Number of candidates to process in parallel
    ATS_RATE_LIMIT_DELAY = 1.0  # Seconds between batches
    ATS_TIMEOUT = 300  # Maximum processing time in seconds
    
    # Scoring Weights
    NUMERIC_WEIGHT = 0.3  # 30% weight for numeric/hard-coded criteria (reduced)
    AI_WEIGHT = 0.7       # 70% weight for AI analysis (increased)
    
    # Numeric Filter Weights (only 3 criteria now)
    CGPA_WEIGHT = 0.50        # Increased since department moved to AI
    YEAR_WEIGHT = 0.30        # Increased
    ACADEMIC_WEIGHT = 0.20    # Same
    
    # AI Analysis Weights (now includes department)
    DEPARTMENT_WEIGHT = 0.25  # NEW - Department eligibility
    SKILLS_WEIGHT = 0.35      # Reduced from 0.40
    EXPERIENCE_WEIGHT = 0.25  # Reduced from 0.35
    CULTURAL_FIT_WEIGHT = 0.15  # Reduced from 0.25
    
    # Status Thresholds
    SHORTLIST_THRESHOLD = 85.0  # Minimum score for automatic shortlisting
    QUALIFIED_THRESHOLD = 70.0  # Minimum score for qualification
    CONFIDENCE_THRESHOLD = 80.0  # Minimum AI confidence for high-confidence decisions
    
    # Cache Configuration
    RESULTS_CACHE_TTL = 3600  # Cache results for 1 hour
    MAX_CACHE_SIZE = 100      # Maximum number of cached results
    
    @classmethod
    def validate_config(cls) -> Dict[str, Any]:
        """Validate ATS configuration and return status"""
        
        validation_results = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        # Check required API key
        if not cls.OPENROUTER_API_KEY:
            validation_results['valid'] = False
            validation_results['errors'].append('OPENROUTER_API_KEY environment variable not set')
        
        # Validate weights sum to 1.0
        numeric_weights_sum = cls.CGPA_WEIGHT + cls.YEAR_WEIGHT + cls.ACADEMIC_WEIGHT
        if abs(numeric_weights_sum - 1.0) > 0.01:
            validation_results['warnings'].append(f'Numeric filter weights sum to {numeric_weights_sum:.2f}, not 1.0')
        
        ai_weights_sum = cls.DEPARTMENT_WEIGHT + cls.SKILLS_WEIGHT + cls.EXPERIENCE_WEIGHT + cls.CULTURAL_FIT_WEIGHT
        if abs(ai_weights_sum - 1.0) > 0.01:
            validation_results['warnings'].append(f'AI analysis weights sum to {ai_weights_sum:.2f}, not 1.0')
        
        overall_weights_sum = cls.NUMERIC_WEIGHT + cls.AI_WEIGHT
        if abs(overall_weights_sum - 1.0) > 0.01:
            validation_results['warnings'].append(f'Overall weights sum to {overall_weights_sum:.2f}, not 1.0')
        
        # Validate thresholds
        if cls.SHORTLIST_THRESHOLD <= cls.QUALIFIED_THRESHOLD:
            validation_results['warnings'].append('Shortlist threshold should be higher than qualified threshold')
        
        return validation_results
    
    @classmethod
    def get_config_summary(cls) -> Dict[str, Any]:
        """Get a summary of current configuration"""
        
        return {
            'api_configured': bool(cls.OPENROUTER_API_KEY),
            'model': cls.DEEPSEEK_MODEL,
            'processing': {
                'batch_size': cls.ATS_BATCH_SIZE,
                'rate_limit_delay': cls.ATS_RATE_LIMIT_DELAY,
                'timeout': cls.ATS_TIMEOUT
            },
            'weights': {
                'numeric_vs_ai': {
                    'numeric': cls.NUMERIC_WEIGHT,
                    'ai': cls.AI_WEIGHT
                },
                'numeric_breakdown': {
                    'cgpa': cls.CGPA_WEIGHT,
                    'year': cls.YEAR_WEIGHT,
                    'academic': cls.ACADEMIC_WEIGHT
                },
                'ai_breakdown': {
                    'department': cls.DEPARTMENT_WEIGHT,
                    'skills': cls.SKILLS_WEIGHT,
                    'experience': cls.EXPERIENCE_WEIGHT,
                    'cultural_fit': cls.CULTURAL_FIT_WEIGHT
                }
            },
            'thresholds': {
                'shortlist': cls.SHORTLIST_THRESHOLD,
                'qualified': cls.QUALIFIED_THRESHOLD,
                'confidence': cls.CONFIDENCE_THRESHOLD
            }
        }

# Environment-specific configurations
class DevelopmentATSConfig(ATSConfig):
    """Development environment ATS configuration"""
    ATS_BATCH_SIZE = 3
    ATS_RATE_LIMIT_DELAY = 2.0
    RESULTS_CACHE_TTL = 1800  # 30 minutes

class ProductionATSConfig(ATSConfig):
    """Production environment ATS configuration"""
    ATS_BATCH_SIZE = 10
    ATS_RATE_LIMIT_DELAY = 0.5
    RESULTS_CACHE_TTL = 7200  # 2 hours

# Select configuration based on environment
def get_ats_config():
    """Get ATS configuration based on environment"""
    env = os.getenv('FLASK_ENV', 'development')
    
    if env == 'production':
        return ProductionATSConfig
    else:
        return DevelopmentATSConfig
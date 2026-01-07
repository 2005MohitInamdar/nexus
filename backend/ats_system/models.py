"""
ATS System Data Models
"""
from dataclasses import dataclass
from typing import List, Dict, Optional, Any
from enum import Enum

class ATSStatus(Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    QUALIFIED = "qualified"
    REJECTED = "rejected"
    SHORTLISTED = "shortlisted"
    SELECTED = "selected"

class FilterStage(Enum):
    NUMERIC_FILTER = "numeric_filter"
    AI_ANALYSIS = "ai_analysis"
    SCORING = "scoring"
    RANKING = "ranking"
    COMPLETED = "completed"

@dataclass
class JobCriteria:
    """Job posting criteria for ATS evaluation"""
    job_id: int
    title: str
    company_name: str
    
    # Numeric criteria (hard-coded filtering)
    minimum_cgpa: float
    eligible_departments: List[str]
    passing_year: int
    backlogs_allowed: bool
    job_type: str  # internship, full-time
    
    # Qualitative criteria (AI analysis)
    required_skills: List[str]
    job_description: str
    preferred_experience: str
    company_culture: str
    selection_rounds: List[str]

@dataclass
class StudentProfile:
    """Student profile data for ATS evaluation"""
    student_id: int
    application_id: int
    prn: str
    student_name: str
    email: str
    
    # Numeric data
    cgpa: float
    department: str
    passing_year: int
    year: int
    semester: int
    
    # Qualitative data
    skills: List[str]
    resume_url: str
    projects: List[str]
    experience: str
    achievements: str
    certifications: List[str]
    
    # Application data
    application_status: str
    applied_at: str

@dataclass
class NumericScore:
    """Results from numeric/hard-coded filtering"""
    passed: bool
    cgpa_score: float
    department_match: bool
    year_eligible: bool
    backlogs_check: bool
    overall_numeric_score: float
    rejection_reasons: List[str]

@dataclass
class AIAnalysis:
    """Results from AI qualitative analysis"""
    skills_match_score: float
    experience_relevance: float
    cultural_fit_score: float
    overall_ai_score: float
    strengths: List[str]
    weaknesses: List[str]
    recommendation: str
    confidence_level: float

@dataclass
class ATSResult:
    """Final ATS evaluation result"""
    student_id: int
    application_id: int
    student_name: str
    
    # Scores
    numeric_score: NumericScore
    ai_analysis: AIAnalysis
    final_score: float
    
    # Status and ranking
    ats_status: ATSStatus
    rank: int
    recommendation: str
    
    # Processing metadata
    processed_at: str
    processing_time: float
    stage_completed: FilterStage

@dataclass
class ATSBatch:
    """Batch processing container for ATS"""
    job_id: int
    job_criteria: JobCriteria
    candidates: List[StudentProfile]
    results: List[ATSResult]
    
    # Batch metadata
    batch_id: str
    started_at: str
    completed_at: Optional[str]
    total_candidates: int
    qualified_candidates: int
    processing_status: str
    
    # Statistics
    stats: Dict[str, Any]
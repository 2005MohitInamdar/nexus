"""
Numeric/Hard-coded filtering for ATS system
ONLY handles pure numeric/quantitative criteria - NO string processing
"""
import logging
from typing import List, Tuple
from .models import JobCriteria, StudentProfile, NumericScore

logger = logging.getLogger(__name__)

class NumericFilter:
    """Hard-coded numeric filtering for ONLY quantitative criteria"""
    
    def __init__(self):
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def evaluate_candidate(self, candidate: StudentProfile, criteria: JobCriteria) -> NumericScore:
        """
        Evaluate a single candidate against ONLY numeric criteria
        
        Args:
            candidate: Student profile data
            criteria: Job posting criteria
            
        Returns:
            NumericScore with detailed evaluation results
        """
        self.logger.info(f"🔢 [NUMERIC-FILTER] Evaluating {candidate.student_name} (PRN: {candidate.prn})")
        
        rejection_reasons = []
        scores = {}
        
        # 1. CGPA Check (50% weight) - Pure numeric comparison
        cgpa_passed, cgpa_score = self._evaluate_cgpa(candidate.cgpa, criteria.minimum_cgpa)
        scores['cgpa'] = cgpa_score
        if not cgpa_passed:
            rejection_reasons.append(f"CGPA {candidate.cgpa} below minimum {criteria.minimum_cgpa}")
        
        # 2. Passing Year Eligibility (30% weight) - Pure numeric comparison
        year_passed, year_score = self._evaluate_passing_year(candidate.passing_year, criteria.passing_year)
        scores['year'] = year_score
        if not year_passed:
            rejection_reasons.append(f"Passing year {candidate.passing_year} doesn't match requirement {criteria.passing_year}")
        
        # 3. Academic Standing (20% weight) - Based on current year/semester numbers
        academic_passed, academic_score = self._evaluate_academic_standing(candidate)
        scores['academic'] = academic_score
        if not academic_passed:
            rejection_reasons.append(f"Academic progression issue: Year {candidate.year}, Semester {candidate.semester}")
        
        # Calculate overall numeric score (weighted average)
        # NOTE: Department eligibility moved to AI analysis (string processing)
        overall_score = (
            scores['cgpa'] * 0.50 +      # Increased weight since fewer criteria
            scores['year'] * 0.30 +      # Increased weight
            scores['academic'] * 0.20    # Same weight
        )
        
        # Determine if candidate passes numeric filter
        passed = (cgpa_passed and year_passed and academic_passed)
        
        result = NumericScore(
            passed=passed,
            cgpa_score=cgpa_score,
            department_match=True,  # Will be evaluated by AI, assume pass for numeric filter
            year_eligible=year_passed,
            backlogs_check=academic_passed,
            overall_numeric_score=overall_score,
            rejection_reasons=rejection_reasons
        )
        
        status = "✅ PASSED" if passed else "❌ REJECTED"
        self.logger.info(f"🔢 [NUMERIC-FILTER] {candidate.student_name}: {status} (Score: {overall_score:.2f})")
        
        return result
    
    def _evaluate_cgpa(self, student_cgpa: float, min_cgpa: float) -> Tuple[bool, float]:
        """Evaluate CGPA against minimum requirement - PURE NUMERIC"""
        if not student_cgpa or not min_cgpa:
            return False, 0
            
        if student_cgpa >= min_cgpa:
            # Score based on how much above minimum (max 100)
            excess = student_cgpa - min_cgpa
            score = min(100, 70 + (excess * 30))  # Base 70 + bonus for higher CGPA
            return True, score
        else:
            # Score based on how close to minimum
            deficit = min_cgpa - student_cgpa
            score = max(0, 50 - (deficit * 25))  # Penalty for being below minimum
            return False, score
    
    def _evaluate_passing_year(self, student_year: int, required_year: int) -> Tuple[bool, float]:
        """Evaluate passing year eligibility - PURE NUMERIC"""
        if not student_year or not required_year:
            return True, 50  # Neutral score if data missing
        
        year_diff = abs(student_year - required_year)
        
        if year_diff == 0:
            return True, 100  # Exact match
        elif year_diff == 1:
            return True, 80   # 1 year difference allowed
        elif year_diff == 2:
            return True, 60   # 2 year difference with penalty
        else:
            return False, 0   # Too far off
    
    def _evaluate_academic_standing(self, candidate: StudentProfile) -> Tuple[bool, float]:
        """Evaluate academic standing - PURE NUMERIC (year/semester progression)"""
        current_year = candidate.year
        current_semester = candidate.semester
        
        if not current_year or not current_semester:
            return True, 70  # Neutral score if data missing
        
        # Basic validation - semester should align with year
        # Year 1: Semesters 1-2, Year 2: Semesters 3-4, etc.
        expected_min_semester = (current_year - 1) * 2 + 1
        expected_max_semester = current_year * 2
        
        if expected_min_semester <= current_semester <= expected_max_semester:
            return True, 100  # Normal progression
        elif current_semester >= expected_min_semester - 2:
            return True, 80   # Slight delay acceptable
        elif current_semester >= expected_min_semester - 4:
            return True, 60   # Moderate delay with penalty
        else:
            return False, 30  # Significant academic delay
    
    def batch_filter(self, candidates: List[StudentProfile], criteria: JobCriteria) -> List[Tuple[StudentProfile, NumericScore]]:
        """
        Filter a batch of candidates using ONLY numeric criteria
        
        Args:
            candidates: List of student profiles
            criteria: Job criteria
            
        Returns:
            List of tuples (candidate, numeric_score)
        """
        self.logger.info(f"🔢 [NUMERIC-FILTER] Starting batch evaluation for {len(candidates)} candidates")
        self.logger.info(f"🔢 [NUMERIC-FILTER] Numeric criteria: CGPA≥{criteria.minimum_cgpa}, Year={criteria.passing_year}")
        
        results = []
        passed_count = 0
        
        for candidate in candidates:
            score = self.evaluate_candidate(candidate, criteria)
            results.append((candidate, score))
            
            if score.passed:
                passed_count += 1
        
        self.logger.info(f"🔢 [NUMERIC-FILTER] Batch complete: {passed_count}/{len(candidates)} candidates passed numeric filter")
        
        return results
    
    def get_filter_statistics(self, results: List[Tuple[StudentProfile, NumericScore]]) -> dict:
        """Generate statistics from numeric filtering results"""
        total = len(results)
        passed = sum(1 for _, score in results if score.passed)
        
        # Breakdown by rejection reasons
        rejection_stats = {}
        for _, score in results:
            for reason in score.rejection_reasons:
                rejection_stats[reason] = rejection_stats.get(reason, 0) + 1
        
        # Score distribution
        scores = [score.overall_numeric_score for _, score in results]
        avg_score = sum(scores) / len(scores) if scores else 0
        
        return {
            'total_candidates': total,
            'passed_candidates': passed,
            'rejection_rate': (total - passed) / total * 100 if total > 0 else 0,
            'average_score': avg_score,
            'rejection_breakdown': rejection_stats,
            'score_distribution': {
                'min': min(scores) if scores else 0,
                'max': max(scores) if scores else 0,
                'avg': avg_score
            },
            'criteria_applied': [
                'CGPA threshold check',
                'Passing year validation', 
                'Academic progression check'
            ]
        }
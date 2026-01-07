"""
ATS Service - Main interface for the hybrid ATS system
Integrates with the existing Flask application
"""
import asyncio
import logging
import json
import os
import pickle
from datetime import datetime
from typing import List, Dict, Any, Optional
from dataclasses import asdict

from .models import JobCriteria, StudentProfile, ATSBatch, ATSResult
from .ats_workflow import ATSWorkflow

logger = logging.getLogger(__name__)

class ATSService:
    """Main ATS service for integration with Flask application"""
    
    def __init__(self, openrouter_api_key: str):
        self.workflow = ATSWorkflow(openrouter_api_key)
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Cache directory for storing ATS results
        self.cache_dir = os.path.join(os.path.dirname(__file__), 'cache')
        os.makedirs(self.cache_dir, exist_ok=True)
    
    async def process_job_applications_async(
        self, 
        job_data: Dict[str, Any], 
        applicants_data: List[Dict[str, Any]]
    ) -> ATSBatch:
        """
        Process job applications using the hybrid ATS system
        
        Args:
            job_data: Job posting data from database
            applicants_data: List of applicant data from database
            
        Returns:
            ATSBatch with complete ATS results
        """
        self.logger.info(f"🚀 [ATS-SERVICE] Starting ATS processing for job {job_data.get('id')}")
        
        try:
            # Convert database data to ATS models
            job_criteria = self._convert_job_data(job_data)
            candidates = self._convert_applicants_data(applicants_data)
            
            self.logger.info(f"📊 [ATS-SERVICE] Converted {len(candidates)} candidates for processing")
            
            # Execute ATS workflow
            batch_result = await self.workflow.process_job_applications(job_criteria, candidates)
            
            # Cache results to file
            self._cache_results(batch_result)
            
            self.logger.info(f"✅ [ATS-SERVICE] ATS processing completed for job {job_data.get('id')}")
            
            return batch_result
            
        except Exception as e:
            self.logger.error(f"❌ [ATS-SERVICE] Error processing job applications: {e}")
            raise
    
    def process_job_applications_sync(
        self, 
        job_data: Dict[str, Any], 
        applicants_data: List[Dict[str, Any]]
    ) -> ATSBatch:
        """
        Synchronous wrapper for ATS processing (for Flask integration)
        
        Args:
            job_data: Job posting data from database
            applicants_data: List of applicant data from database
            
        Returns:
            ATSBatch with complete ATS results
        """
        # Run async function in event loop
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        return loop.run_until_complete(
            self.process_job_applications_async(job_data, applicants_data)
        )
    
    def _convert_job_data(self, job_data: Dict[str, Any]) -> JobCriteria:
        """Convert database job data to JobCriteria model"""
        
        # Parse JSON fields
        eligible_departments = job_data.get('eligible_departments', [])
        if isinstance(eligible_departments, str):
            try:
                eligible_departments = json.loads(eligible_departments)
            except json.JSONDecodeError:
                eligible_departments = []
        
        required_skills = job_data.get('required_skills', [])
        if isinstance(required_skills, str):
            try:
                required_skills = json.loads(required_skills)
            except json.JSONDecodeError:
                required_skills = []
        
        selection_rounds = job_data.get('selection_rounds', [])
        if isinstance(selection_rounds, str):
            try:
                selection_rounds = json.loads(selection_rounds)
            except json.JSONDecodeError:
                selection_rounds = ['Interview']
        
        return JobCriteria(
            job_id=job_data.get('id'),
            title=job_data.get('title', ''),
            company_name=job_data.get('company_name', ''),
            minimum_cgpa=float(job_data.get('minimum_cgpa', 0)),
            eligible_departments=eligible_departments,
            passing_year=int(job_data.get('passing_year', datetime.now().year)),
            backlogs_allowed=bool(job_data.get('backlogs_allowed', False)),
            job_type=job_data.get('job_type', 'full-time'),
            required_skills=required_skills,
            job_description=job_data.get('description', ''),
            preferred_experience='',  # Not in current schema
            company_culture='',       # Not in current schema
            selection_rounds=selection_rounds
        )
    
    def _convert_applicants_data(self, applicants_data: List[Dict[str, Any]]) -> List[StudentProfile]:
        """Convert database applicant data to StudentProfile models"""
        
        candidates = []
        
        for applicant in applicants_data:
            # Parse skills
            skills = applicant.get('skills', [])
            if isinstance(skills, str):
                try:
                    # Try JSON parsing first
                    skills = json.loads(skills)
                except json.JSONDecodeError:
                    # Fall back to comma-separated parsing
                    skills = [skill.strip() for skill in skills.split(',') if skill.strip()]
            elif skills is None:
                skills = []
            
            # Extract projects and experience (if available in resume or other fields)
            projects = []  # Would need to parse from resume or separate field
            experience = ''  # Would need to parse from resume or separate field
            achievements = ''  # Would need to parse from resume or separate field
            certifications = []  # Would need to parse from resume or separate field
            
            candidate = StudentProfile(
                student_id=applicant.get('student_id'),
                application_id=applicant.get('application_id'),
                prn=applicant.get('prn', ''),
                student_name=applicant.get('student_name', ''),
                email=applicant.get('email', ''),
                cgpa=float(applicant.get('cgpa', 0)),
                department=applicant.get('department', ''),
                passing_year=int(applicant.get('passing_year', datetime.now().year)) if applicant.get('passing_year') else datetime.now().year,
                year=int(applicant.get('year', 4)) if applicant.get('year') else 4,
                semester=int(applicant.get('semester', 8)) if applicant.get('semester') else 8,
                skills=skills,
                resume_url=applicant.get('resume_url', ''),
                projects=projects,
                experience=experience,
                achievements=achievements,
                certifications=certifications,
                application_status=applicant.get('application_status', 'applied'),
                applied_at=applicant.get('applied_at', '')
            )
            
            candidates.append(candidate)
        
        return candidates
    
    def get_ats_results(self, batch_id: str) -> Optional[ATSBatch]:
        """Retrieve ATS results by batch ID"""
        return self._load_cached_results(batch_id)
    
    def _cache_results(self, batch_result: ATSBatch) -> None:
        """Cache ATS results to file"""
        try:
            cache_file = os.path.join(self.cache_dir, f"{batch_result.batch_id}.pkl")
            with open(cache_file, 'wb') as f:
                pickle.dump(batch_result, f)
            self.logger.info(f"✅ [ATS-SERVICE] Results cached to {cache_file}")
        except Exception as e:
            self.logger.error(f"❌ [ATS-SERVICE] Error caching results: {e}")
    
    def _load_cached_results(self, batch_id: str) -> Optional[ATSBatch]:
        """Load ATS results from cache file"""
        try:
            cache_file = os.path.join(self.cache_dir, f"{batch_id}.pkl")
            if os.path.exists(cache_file):
                with open(cache_file, 'rb') as f:
                    batch_result = pickle.load(f)
                self.logger.info(f"✅ [ATS-SERVICE] Results loaded from cache: {cache_file}")
                return batch_result
            else:
                self.logger.warning(f"⚠️ [ATS-SERVICE] Cache file not found: {cache_file}")
                return None
        except Exception as e:
            self.logger.error(f"❌ [ATS-SERVICE] Error loading cached results: {e}")
            return None
    
    def cleanup_old_cache(self, days_old: int = 7) -> None:
        """Clean up cache files older than specified days"""
        try:
            import time
            current_time = time.time()
            cutoff_time = current_time - (days_old * 24 * 60 * 60)
            
            for filename in os.listdir(self.cache_dir):
                if filename.endswith('.pkl'):
                    file_path = os.path.join(self.cache_dir, filename)
                    if os.path.getctime(file_path) < cutoff_time:
                        os.remove(file_path)
                        self.logger.info(f"🗑️ [ATS-SERVICE] Cleaned up old cache file: {filename}")
        except Exception as e:
            self.logger.error(f"❌ [ATS-SERVICE] Error cleaning up cache: {e}")
    
    def get_ats_summary(self, batch_result: ATSBatch) -> Dict[str, Any]:
        """Generate a summary of ATS results for API response"""
        
        if not batch_result:
            return {}
        
        # Status distribution
        status_counts = {}
        for result in batch_result.results:
            status = result.ats_status.value
            status_counts[status] = status_counts.get(status, 0) + 1
        
        # Top candidates
        top_candidates = sorted(batch_result.results, key=lambda x: x.final_score, reverse=True)[:10]
        
        # Score distribution
        scores = [r.final_score for r in batch_result.results]
        
        return {
            'batch_id': batch_result.batch_id,
            'job_id': batch_result.job_id,
            'job_title': batch_result.job_criteria.title,
            'company_name': batch_result.job_criteria.company_name,
            'processing_summary': {
                'total_candidates': batch_result.total_candidates,
                'qualified_candidates': batch_result.qualified_candidates,
                'processing_time': batch_result.stats.get('final', {}).get('total_processing_time', 0),
                'processing_status': batch_result.processing_status
            },
            'status_distribution': status_counts,
            'score_statistics': {
                'min_score': min(scores) if scores else 0,
                'max_score': max(scores) if scores else 0,
                'avg_score': sum(scores) / len(scores) if scores else 0
            },
            'top_candidates': [
                {
                    'student_id': c.student_id,
                    'student_name': c.student_name,
                    'final_score': c.final_score,
                    'rank': c.rank,
                    'ats_status': c.ats_status.value,
                    'recommendation': c.recommendation
                }
                for c in top_candidates
            ],
            'pipeline_stats': batch_result.stats.get('final', {}).get('pipeline_efficiency', {}),
            'completed_at': batch_result.completed_at
        }
    
    def get_detailed_results(self, batch_result: ATSBatch) -> List[Dict[str, Any]]:
        """Get detailed ATS results for all candidates"""
        
        detailed_results = []
        
        for result in batch_result.results:
            # Convert to dictionary format
            result_dict = {
                'student_id': result.student_id,
                'application_id': result.application_id,
                'student_name': result.student_name,
                'final_score': result.final_score,
                'rank': result.rank,
                'ats_status': result.ats_status.value,
                'recommendation': result.recommendation,
                'processed_at': result.processed_at,
                
                # Numeric scores
                'numeric_evaluation': {
                    'passed': result.numeric_score.passed,
                    'cgpa_score': result.numeric_score.cgpa_score,
                    'department_match': result.numeric_score.department_match,
                    'year_eligible': result.numeric_score.year_eligible,
                    'overall_numeric_score': result.numeric_score.overall_numeric_score,
                    'rejection_reasons': result.numeric_score.rejection_reasons
                } if result.numeric_score else None,
                
                # AI analysis
                'ai_evaluation': {
                    'skills_match_score': result.ai_analysis.skills_match_score,
                    'experience_relevance': result.ai_analysis.experience_relevance,
                    'cultural_fit_score': result.ai_analysis.cultural_fit_score,
                    'overall_ai_score': result.ai_analysis.overall_ai_score,
                    'strengths': result.ai_analysis.strengths,
                    'weaknesses': result.ai_analysis.weaknesses,
                    'confidence_level': result.ai_analysis.confidence_level
                } if result.ai_analysis else None
            }
            
            detailed_results.append(result_dict)
        
        return detailed_results
    
    def update_application_statuses(self, batch_result: ATSBatch, db_connection) -> bool:
        """
        Update application statuses in database based on ATS results
        
        Args:
            batch_result: ATS batch results
            db_connection: Database connection
            
        Returns:
            bool: Success status
        """
        try:
            cursor = db_connection.cursor()
            
            updated_count = 0
            
            for result in batch_result.results:
                # Map ATS status to application status
                new_status = self._map_ats_status_to_db_status(result.ats_status)
                
                # Update application status
                cursor.execute("""
                    UPDATE job_applications 
                    SET status = %s, updated_at = %s, notes = %s
                    WHERE id = %s
                """, (
                    new_status,
                    datetime.utcnow(),
                    f"ATS Score: {result.final_score:.1f} | {result.recommendation}",
                    result.application_id
                ))
                
                if cursor.rowcount > 0:
                    updated_count += 1
            
            db_connection.commit()
            cursor.close()
            
            self.logger.info(f"✅ [ATS-SERVICE] Updated {updated_count} application statuses")
            return True
            
        except Exception as e:
            self.logger.error(f"❌ [ATS-SERVICE] Error updating application statuses: {e}")
            db_connection.rollback()
            return False
    
    def _map_ats_status_to_db_status(self, ats_status) -> str:
        """Map ATS status to database application status"""
        
        mapping = {
            'qualified': 'applied',
            'shortlisted': 'shortlisted',
            'selected': 'selected',
            'rejected': 'rejected',
            'pending': 'applied',
            'processing': 'applied'
        }
        
        return mapping.get(ats_status.value, 'applied')
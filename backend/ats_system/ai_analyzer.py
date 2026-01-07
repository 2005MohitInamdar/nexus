"""
AI-powered qualitative analysis using DeepSeek R1 via OpenRouter
Handles skills matching, experience evaluation, and cultural fit assessment
"""
import json
import logging
import asyncio
import aiohttp
from typing import List, Dict, Any
from .models import JobCriteria, StudentProfile, AIAnalysis

logger = logging.getLogger(__name__)

class AIAnalyzer:
    """AI-powered qualitative analysis using DeepSeek R1"""
    
    def __init__(self, openrouter_api_key: str):
        self.api_key = openrouter_api_key
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"
        self.model = "deepseek/deepseek-r1"
        self.logger = logging.getLogger(self.__class__.__name__)
    
    async def analyze_candidate(self, candidate: StudentProfile, criteria: JobCriteria) -> AIAnalysis:
        """
        Perform AI analysis of candidate against job criteria
        
        Args:
            candidate: Student profile data
            criteria: Job posting criteria
            
        Returns:
            AIAnalysis with detailed qualitative evaluation
        """
        self.logger.info(f"🤖 [AI-ANALYZER] Analyzing {candidate.student_name} for {criteria.title}")
        
        try:
            # Prepare analysis prompt
            prompt = self._create_analysis_prompt(candidate, criteria)
            
            # Call DeepSeek R1 API
            analysis_result = await self._call_deepseek_api(prompt)
            
            # Parse and structure the response
            ai_analysis = self._parse_ai_response(analysis_result, candidate, criteria)
            
            self.logger.info(f"🤖 [AI-ANALYZER] Completed analysis for {candidate.student_name} - Score: {ai_analysis.overall_ai_score:.2f}")
            
            return ai_analysis
            
        except Exception as e:
            self.logger.error(f"❌ [AI-ANALYZER] Error analyzing {candidate.student_name}: {e}")
            # Return default analysis on error
            return self._create_fallback_analysis(candidate, criteria)
    
    def _create_analysis_prompt(self, candidate: StudentProfile, criteria: JobCriteria) -> str:
        """Create structured prompt for DeepSeek R1 analysis - handles ALL string-based evaluation"""
        
        prompt = f"""
You are an expert ATS (Applicant Tracking System) analyzer. Evaluate this candidate for the given job position using advanced reasoning.

JOB DETAILS:
- Position: {criteria.title}
- Company: {criteria.company_name}
- Job Type: {criteria.job_type}
- Eligible Departments: {', '.join(criteria.eligible_departments)}
- Required Skills: {', '.join(criteria.required_skills)}
- Job Description: {criteria.job_description}
- Selection Process: {', '.join(criteria.selection_rounds)}
- Backlogs Allowed: {criteria.backlogs_allowed}

CANDIDATE PROFILE:
- Name: {candidate.student_name}
- Department: {candidate.department}
- CGPA: {candidate.cgpa}
- Skills: {', '.join(candidate.skills)}
- Experience: {candidate.experience or 'Not specified'}
- Projects: {', '.join(candidate.projects) if candidate.projects else 'Not specified'}
- Achievements: {candidate.achievements or 'Not specified'}
- Certifications: {', '.join(candidate.certifications) if candidate.certifications else 'Not specified'}

ANALYSIS REQUIREMENTS:
Provide a comprehensive evaluation covering ALL string-based criteria:

1. DEPARTMENT ELIGIBILITY (0-100 score):
   - Determine if candidate's department matches job requirements
   - Consider department synonyms, abbreviations, and related fields
   - Examples: "Computer Science" = "CS" = "CSE" = "Computer Engineering"
   - Account for interdisciplinary relevance (e.g., IT for Software roles)

2. SKILLS MATCHING (0-100 score):
   - Analyze technical skill alignment with job requirements
   - Consider skill transferability and learning potential
   - Account for emerging technologies and adaptability
   - Evaluate skill depth vs breadth

3. EXPERIENCE RELEVANCE (0-100 score):
   - Evaluate project experience relevance to the role
   - Assess internship/work experience quality
   - Consider academic projects and practical applications
   - Weight real-world vs academic experience

4. CULTURAL FIT (0-100 score):
   - Match candidate profile with company culture
   - Evaluate communication and collaboration indicators
   - Assess leadership potential and team dynamics
   - Consider soft skills and personality fit

5. OVERALL ASSESSMENT:
   - Provide 3-5 key strengths
   - Identify 2-3 areas for improvement
   - Give hiring recommendation (Strong Hire/Hire/Maybe/No Hire)
   - Confidence level (0-100)

RESPONSE FORMAT (JSON):
{{
    "department_eligibility": {{
        "score": <0-100>,
        "is_eligible": true/false,
        "department_match_type": "exact|synonym|related|unrelated",
        "reasoning": "detailed explanation of department compatibility"
    }},
    "skills_analysis": {{
        "score": <0-100>,
        "matching_skills": ["skill1", "skill2"],
        "missing_skills": ["skill1", "skill2"],
        "transferable_skills": ["skill1", "skill2"],
        "reasoning": "detailed explanation"
    }},
    "experience_analysis": {{
        "score": <0-100>,
        "relevant_projects": ["project1", "project2"],
        "experience_quality": "assessment",
        "practical_application": "evaluation",
        "reasoning": "detailed explanation"
    }},
    "cultural_fit": {{
        "score": <0-100>,
        "fit_indicators": ["indicator1", "indicator2"],
        "concerns": ["concern1", "concern2"],
        "reasoning": "detailed explanation"
    }},
    "overall_assessment": {{
        "strengths": ["strength1", "strength2", "strength3"],
        "weaknesses": ["weakness1", "weakness2"],
        "recommendation": "Strong Hire|Hire|Maybe|No Hire",
        "confidence": <0-100>,
        "summary": "brief overall assessment"
    }}
}}

IMPORTANT: 
- Department eligibility is CRITICAL - if department doesn't match, candidate should be rejected
- Use semantic understanding for department matching (CS = Computer Science, etc.)
- Consider interdisciplinary fields and related departments
- Provide detailed reasoning for all scores

Provide only the JSON response, no additional text.
"""
        return prompt
    
    async def _call_deepseek_api(self, prompt: str) -> Dict[str, Any]:
        """Make API call to DeepSeek R1 via OpenRouter"""
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://nexus-ats.local",
            "X-Title": "Nexus ATS System"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are an expert ATS analyzer. Provide detailed, accurate candidate evaluations in the requested JSON format."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3,
            "max_tokens": 2000,
            "top_p": 0.9
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(self.base_url, headers=headers, json=payload) as response:
                if response.status == 200:
                    result = await response.json()
                    return result
                else:
                    error_text = await response.text()
                    raise Exception(f"API call failed: {response.status} - {error_text}")
    
    def _parse_ai_response(self, api_response: Dict[str, Any], candidate: StudentProfile, criteria: JobCriteria) -> AIAnalysis:
        """Parse DeepSeek R1 response into structured AIAnalysis"""
        
        try:
            # Extract content from API response
            content = api_response['choices'][0]['message']['content']
            
            # Parse JSON response
            analysis_data = json.loads(content)
            
            # Extract department eligibility (NEW)
            dept_eligibility = analysis_data.get('department_eligibility', {})
            dept_eligible = dept_eligibility.get('is_eligible', True)
            dept_score = dept_eligibility.get('score', 50)
            
            # Extract other scores
            skills_score = analysis_data['skills_analysis']['score']
            experience_score = analysis_data['experience_analysis']['score']
            cultural_score = analysis_data['cultural_fit']['score']
            
            # Calculate overall AI score (weighted average)
            # Include department eligibility in the calculation
            overall_score = (
                dept_score * 0.25 +        # 25% weight on department eligibility
                skills_score * 0.35 +      # 35% weight on skills (reduced from 40%)
                experience_score * 0.25 +  # 25% weight on experience (reduced from 35%)
                cultural_score * 0.15      # 15% weight on cultural fit (reduced from 25%)
            )
            
            # If department is not eligible, significantly reduce overall score
            if not dept_eligible:
                overall_score = min(overall_score * 0.3, 30)  # Cap at 30 if dept not eligible
            
            # Extract qualitative insights
            strengths = analysis_data['overall_assessment']['strengths']
            weaknesses = analysis_data['overall_assessment']['weaknesses']
            recommendation = analysis_data['overall_assessment']['recommendation']
            confidence = analysis_data['overall_assessment']['confidence']
            
            # Add department eligibility to strengths/weaknesses
            if dept_eligible:
                dept_reasoning = dept_eligibility.get('reasoning', 'Department matches job requirements')
                strengths.insert(0, f"Department Eligible: {dept_reasoning}")
            else:
                dept_reasoning = dept_eligibility.get('reasoning', 'Department does not match job requirements')
                weaknesses.insert(0, f"Department Ineligible: {dept_reasoning}")
                recommendation = "No Hire"  # Override recommendation if department ineligible
            
            return AIAnalysis(
                skills_match_score=skills_score,
                experience_relevance=experience_score,
                cultural_fit_score=cultural_score,
                overall_ai_score=overall_score,
                strengths=strengths,
                weaknesses=weaknesses,
                recommendation=recommendation,
                confidence_level=confidence
            )
            
        except (KeyError, json.JSONDecodeError, ValueError) as e:
            self.logger.error(f"❌ [AI-ANALYZER] Error parsing AI response: {e}")
            return self._create_fallback_analysis(candidate, criteria)
    
    def _create_fallback_analysis(self, candidate: StudentProfile, criteria: JobCriteria) -> AIAnalysis:
        """Create fallback analysis when AI fails - includes basic department check"""
        
        # Simple rule-based fallback for department eligibility
        dept_eligible = False
        if candidate.department and criteria.eligible_departments:
            candidate_dept = candidate.department.lower().strip()
            for eligible_dept in criteria.eligible_departments:
                if (candidate_dept in eligible_dept.lower() or 
                    eligible_dept.lower() in candidate_dept):
                    dept_eligible = True
                    break
        
        # Simple rule-based fallback for skills
        skills_match = 0
        if candidate.skills and criteria.required_skills:
            candidate_skills_lower = [skill.lower().strip() for skill in candidate.skills]
            required_skills_lower = [skill.lower().strip() for skill in criteria.required_skills]
            skills_match = len(set(candidate_skills_lower) & set(required_skills_lower))
        
        skills_score = min(100, (skills_match / len(criteria.required_skills)) * 100) if criteria.required_skills else 50
        dept_score = 80 if dept_eligible else 20
        
        # Calculate overall score with department consideration
        overall_score = (dept_score * 0.25 + skills_score * 0.35 + 50 * 0.25 + 50 * 0.15)
        if not dept_eligible:
            overall_score = min(overall_score * 0.3, 30)
        
        return AIAnalysis(
            skills_match_score=skills_score,
            experience_relevance=50.0,  # Neutral score
            cultural_fit_score=50.0,    # Neutral score
            overall_ai_score=overall_score,
            strengths=["Profile under review"] if dept_eligible else ["Profile under review", "Department eligibility needs verification"],
            weaknesses=["Requires manual evaluation"] if dept_eligible else ["Department may not match requirements", "Requires manual evaluation"],
            recommendation="Manual Review Required" if dept_eligible else "No Hire - Department Mismatch",
            confidence_level=30.0
        )
    
    async def batch_analyze(self, candidates_with_scores: List[tuple], criteria: JobCriteria) -> List[tuple]:
        """
        Perform batch AI analysis on candidates who passed numeric filter
        
        Args:
            candidates_with_scores: List of (candidate, numeric_score) tuples
            criteria: Job criteria
            
        Returns:
            List of (candidate, numeric_score, ai_analysis) tuples
        """
        self.logger.info(f"🤖 [AI-ANALYZER] Starting batch analysis for {len(candidates_with_scores)} candidates")
        
        # Filter only candidates who passed numeric filter
        qualified_candidates = [(candidate, score) for candidate, score in candidates_with_scores if score.passed]
        
        self.logger.info(f"🤖 [AI-ANALYZER] Analyzing {len(qualified_candidates)} qualified candidates")
        
        # Create analysis tasks
        tasks = []
        for candidate, numeric_score in qualified_candidates:
            task = self.analyze_candidate(candidate, criteria)
            tasks.append((candidate, numeric_score, task))
        
        # Execute AI analysis in parallel (with rate limiting)
        results = []
        batch_size = 5  # Process 5 candidates at a time to avoid rate limits
        
        for i in range(0, len(tasks), batch_size):
            batch = tasks[i:i + batch_size]
            
            # Execute batch
            batch_results = await asyncio.gather(
                *[task for _, _, task in batch],
                return_exceptions=True
            )
            
            # Combine results
            for j, (candidate, numeric_score, _) in enumerate(batch):
                ai_analysis = batch_results[j]
                if isinstance(ai_analysis, Exception):
                    self.logger.error(f"❌ [AI-ANALYZER] Error for {candidate.student_name}: {ai_analysis}")
                    ai_analysis = self._create_fallback_analysis(candidate, criteria)
                
                results.append((candidate, numeric_score, ai_analysis))
            
            # Rate limiting delay between batches
            if i + batch_size < len(tasks):
                await asyncio.sleep(1)
        
        # Add back candidates who didn't pass numeric filter (with null AI analysis)
        for candidate, score in candidates_with_scores:
            if not score.passed:
                results.append((candidate, score, None))
        
        self.logger.info(f"🤖 [AI-ANALYZER] Batch analysis complete: {len(qualified_candidates)} analyzed")
        
        return results
    
    def get_analysis_statistics(self, results: List[tuple]) -> dict:
        """Generate statistics from AI analysis results"""
        
        analyzed_results = [(c, n, a) for c, n, a in results if a is not None]
        
        if not analyzed_results:
            return {'total_analyzed': 0}
        
        # Score statistics
        ai_scores = [ai.overall_ai_score for _, _, ai in analyzed_results]
        skills_scores = [ai.skills_match_score for _, _, ai in analyzed_results]
        experience_scores = [ai.experience_relevance for _, _, ai in analyzed_results]
        cultural_scores = [ai.cultural_fit_score for _, _, ai in analyzed_results]
        
        # Recommendation distribution
        recommendations = {}
        for _, _, ai in analyzed_results:
            rec = ai.recommendation
            recommendations[rec] = recommendations.get(rec, 0) + 1
        
        return {
            'total_analyzed': len(analyzed_results),
            'average_scores': {
                'overall_ai': sum(ai_scores) / len(ai_scores),
                'skills_match': sum(skills_scores) / len(skills_scores),
                'experience': sum(experience_scores) / len(experience_scores),
                'cultural_fit': sum(cultural_scores) / len(cultural_scores)
            },
            'score_ranges': {
                'ai_score_min': min(ai_scores),
                'ai_score_max': max(ai_scores),
                'skills_score_min': min(skills_scores),
                'skills_score_max': max(skills_scores)
            },
            'recommendation_distribution': recommendations,
            'high_confidence_count': sum(1 for _, _, ai in analyzed_results if ai.confidence_level >= 80)
        }
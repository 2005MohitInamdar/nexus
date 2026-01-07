"""
LangGraph-based ATS Workflow Orchestration
Manages the hybrid filtering pipeline with state management
"""
import asyncio
import logging
import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import asdict

# LangGraph imports
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from typing_extensions import Annotated, TypedDict

from .models import (
    JobCriteria, StudentProfile, ATSResult, ATSBatch, 
    ATSStatus, FilterStage, NumericScore, AIAnalysis
)
from .numeric_filter import NumericFilter
from .ai_analyzer import AIAnalyzer

logger = logging.getLogger(__name__)

class ATSState(TypedDict):
    """State management for ATS workflow"""
    # Input data
    job_criteria: JobCriteria
    candidates: List[StudentProfile]
    
    # Processing state
    batch_id: str
    current_stage: FilterStage
    started_at: str
    
    # Results at each stage
    numeric_results: List[tuple]  # (candidate, numeric_score)
    ai_results: List[tuple]       # (candidate, numeric_score, ai_analysis)
    final_results: List[ATSResult]
    
    # Statistics and metadata
    stats: Dict[str, Any]
    errors: List[str]
    processing_time: float

class ATSWorkflow:
    """LangGraph-based ATS workflow orchestrator"""
    
    def __init__(self, openrouter_api_key: str):
        self.numeric_filter = NumericFilter()
        self.ai_analyzer = AIAnalyzer(openrouter_api_key)
        self.logger = logging.getLogger(self.__class__.__name__)
        
        # Build the workflow graph
        self.workflow = self._build_workflow()
    
    def _build_workflow(self) -> StateGraph:
        """Build the LangGraph workflow"""
        
        # Define the workflow graph
        workflow = StateGraph(ATSState)
        
        # Add nodes for each processing stage
        workflow.add_node("initialize", self._initialize_batch)
        workflow.add_node("numeric_filter", self._numeric_filtering_stage)
        workflow.add_node("ai_analysis", self._ai_analysis_stage)
        workflow.add_node("scoring_ranking", self._scoring_and_ranking_stage)
        workflow.add_node("finalize", self._finalize_batch)
        
        # Define the workflow edges
        workflow.add_edge("initialize", "numeric_filter")
        workflow.add_edge("numeric_filter", "ai_analysis")
        workflow.add_edge("ai_analysis", "scoring_ranking")
        workflow.add_edge("scoring_ranking", "finalize")
        workflow.add_edge("finalize", END)
        
        # Set entry point
        workflow.set_entry_point("initialize")
        
        return workflow.compile()
    
    async def process_job_applications(
        self, 
        job_criteria: JobCriteria, 
        candidates: List[StudentProfile]
    ) -> ATSBatch:
        """
        Main entry point for processing job applications
        
        Args:
            job_criteria: Job posting criteria
            candidates: List of candidate profiles
            
        Returns:
            ATSBatch with complete results
        """
        self.logger.info(f"🚀 [ATS-WORKFLOW] Starting ATS processing for job {job_criteria.job_id}")
        self.logger.info(f"📊 [ATS-WORKFLOW] Processing {len(candidates)} candidates for {job_criteria.title}")
        
        # Initialize state
        initial_state = ATSState(
            job_criteria=job_criteria,
            candidates=candidates,
            batch_id=str(uuid.uuid4()),
            current_stage=FilterStage.NUMERIC_FILTER,
            started_at=datetime.utcnow().isoformat(),
            numeric_results=[],
            ai_results=[],
            final_results=[],
            stats={},
            errors=[],
            processing_time=0.0
        )
        
        try:
            # Execute the workflow
            start_time = datetime.utcnow()
            final_state = await self.workflow.ainvoke(initial_state)
            end_time = datetime.utcnow()
            
            # Calculate processing time
            processing_time = (end_time - start_time).total_seconds()
            final_state['processing_time'] = processing_time
            
            # Create final batch result
            batch_result = self._create_batch_result(final_state, end_time.isoformat())
            
            self.logger.info(f"✅ [ATS-WORKFLOW] Completed processing in {processing_time:.2f}s")
            self.logger.info(f"📈 [ATS-WORKFLOW] Results: {len(batch_result.results)} candidates processed")
            
            return batch_result
            
        except Exception as e:
            self.logger.error(f"❌ [ATS-WORKFLOW] Error in workflow execution: {e}")
            raise
    
    async def _initialize_batch(self, state: ATSState) -> ATSState:
        """Initialize the ATS batch processing"""
        self.logger.info(f"🔄 [ATS-WORKFLOW] Initializing batch {state['batch_id']}")
        
        state['current_stage'] = FilterStage.NUMERIC_FILTER
        state['stats']['total_candidates'] = len(state['candidates'])
        state['stats']['job_title'] = state['job_criteria'].title
        
        return state
    
    async def _numeric_filtering_stage(self, state: ATSState) -> ATSState:
        """Execute numeric/hard-coded filtering"""
        self.logger.info(f"🔢 [ATS-WORKFLOW] Starting numeric filtering stage")
        
        try:
            state['current_stage'] = FilterStage.NUMERIC_FILTER
            
            # Execute numeric filtering
            numeric_results = self.numeric_filter.batch_filter(
                state['candidates'], 
                state['job_criteria']
            )
            
            state['numeric_results'] = numeric_results
            
            # Generate statistics
            numeric_stats = self.numeric_filter.get_filter_statistics(numeric_results)
            state['stats']['numeric_filter'] = numeric_stats
            
            qualified_count = sum(1 for _, score in numeric_results if score.passed)
            self.logger.info(f"🔢 [ATS-WORKFLOW] Numeric filtering complete: {qualified_count}/{len(numeric_results)} qualified")
            
        except Exception as e:
            error_msg = f"Numeric filtering error: {str(e)}"
            state['errors'].append(error_msg)
            self.logger.error(f"❌ [ATS-WORKFLOW] {error_msg}")
        
        return state
    
    async def _ai_analysis_stage(self, state: ATSState) -> ATSState:
        """Execute AI-powered qualitative analysis"""
        self.logger.info(f"🤖 [ATS-WORKFLOW] Starting AI analysis stage")
        
        try:
            state['current_stage'] = FilterStage.AI_ANALYSIS
            
            # Execute AI analysis on qualified candidates
            ai_results = await self.ai_analyzer.batch_analyze(
                state['numeric_results'],
                state['job_criteria']
            )
            
            state['ai_results'] = ai_results
            
            # Generate AI statistics
            ai_stats = self.ai_analyzer.get_analysis_statistics(ai_results)
            state['stats']['ai_analysis'] = ai_stats
            
            analyzed_count = ai_stats.get('total_analyzed', 0)
            self.logger.info(f"🤖 [ATS-WORKFLOW] AI analysis complete: {analyzed_count} candidates analyzed")
            
        except Exception as e:
            error_msg = f"AI analysis error: {str(e)}"
            state['errors'].append(error_msg)
            self.logger.error(f"❌ [ATS-WORKFLOW] {error_msg}")
        
        return state
    
    async def _scoring_and_ranking_stage(self, state: ATSState) -> ATSState:
        """Combine scores and rank candidates"""
        self.logger.info(f"📊 [ATS-WORKFLOW] Starting scoring and ranking stage")
        
        try:
            state['current_stage'] = FilterStage.SCORING
            
            final_results = []
            
            for i, (candidate, numeric_score, ai_analysis) in enumerate(state['ai_results']):
                # Calculate final score
                if numeric_score.passed and ai_analysis:
                    # Updated weighted combination: 30% numeric, 70% AI (AI now handles department)
                    final_score = (numeric_score.overall_numeric_score * 0.3) + (ai_analysis.overall_ai_score * 0.7)
                    
                    # Determine ATS status based on scores and AI recommendation
                    ats_status = self._determine_ats_status(numeric_score, ai_analysis, final_score)
                    
                    recommendation = f"{ai_analysis.recommendation} (Confidence: {ai_analysis.confidence_level:.1f}%)"
                else:
                    # Candidate failed numeric filter
                    final_score = numeric_score.overall_numeric_score
                    ats_status = ATSStatus.REJECTED
                    recommendation = f"Failed numeric criteria: {', '.join(numeric_score.rejection_reasons)}"
                
                # Create ATS result
                ats_result = ATSResult(
                    student_id=candidate.student_id,
                    application_id=candidate.application_id,
                    student_name=candidate.student_name,
                    numeric_score=numeric_score,
                    ai_analysis=ai_analysis,
                    final_score=final_score,
                    ats_status=ats_status,
                    rank=0,  # Will be set after sorting
                    recommendation=recommendation,
                    processed_at=datetime.utcnow().isoformat(),
                    processing_time=0.0,  # Will be calculated
                    stage_completed=FilterStage.SCORING
                )
                
                final_results.append(ats_result)
            
            # Sort by final score (descending) and assign ranks
            final_results.sort(key=lambda x: x.final_score, reverse=True)
            for i, result in enumerate(final_results):
                result.rank = i + 1
            
            state['final_results'] = final_results
            
            # Generate ranking statistics
            ranking_stats = self._generate_ranking_statistics(final_results)
            state['stats']['ranking'] = ranking_stats
            
            self.logger.info(f"📊 [ATS-WORKFLOW] Scoring complete: {len(final_results)} candidates ranked")
            
        except Exception as e:
            error_msg = f"Scoring and ranking error: {str(e)}"
            state['errors'].append(error_msg)
            self.logger.error(f"❌ [ATS-WORKFLOW] {error_msg}")
        
        return state
    
    async def _finalize_batch(self, state: ATSState) -> ATSState:
        """Finalize the batch processing"""
        self.logger.info(f"🏁 [ATS-WORKFLOW] Finalizing batch {state['batch_id']}")
        
        state['current_stage'] = FilterStage.COMPLETED
        
        # Generate final statistics
        final_stats = self._generate_final_statistics(state)
        state['stats']['final'] = final_stats
        
        return state
    
    def _determine_ats_status(self, numeric_score: NumericScore, ai_analysis: AIAnalysis, final_score: float) -> ATSStatus:
        """Determine final ATS status based on scores and AI recommendation"""
        
        if not numeric_score.passed:
            return ATSStatus.REJECTED
        
        # High-performing candidates
        if final_score >= 85 and ai_analysis.confidence_level >= 80:
            if ai_analysis.recommendation in ["Strong Hire", "Hire"]:
                return ATSStatus.SHORTLISTED
        
        # Good candidates
        if final_score >= 70 and ai_analysis.confidence_level >= 60:
            if ai_analysis.recommendation in ["Strong Hire", "Hire", "Maybe"]:
                return ATSStatus.QUALIFIED
        
        # Borderline candidates
        if final_score >= 50:
            return ATSStatus.QUALIFIED
        
        # Low-performing candidates
        return ATSStatus.REJECTED
    
    def _generate_ranking_statistics(self, results: List[ATSResult]) -> Dict[str, Any]:
        """Generate statistics from ranking results"""
        
        if not results:
            return {}
        
        # Status distribution
        status_counts = {}
        for result in results:
            status = result.ats_status.value
            status_counts[status] = status_counts.get(status, 0) + 1
        
        # Score statistics
        scores = [r.final_score for r in results]
        
        return {
            'total_candidates': len(results),
            'status_distribution': status_counts,
            'score_statistics': {
                'min_score': min(scores),
                'max_score': max(scores),
                'avg_score': sum(scores) / len(scores),
                'top_10_percent_threshold': scores[max(0, len(scores) // 10 - 1)] if len(scores) >= 10 else scores[0]
            },
            'top_candidates': [
                {
                    'name': r.student_name,
                    'score': r.final_score,
                    'rank': r.rank,
                    'status': r.ats_status.value
                }
                for r in results[:5]  # Top 5 candidates
            ]
        }
    
    def _generate_final_statistics(self, state: ATSState) -> Dict[str, Any]:
        """Generate comprehensive final statistics"""
        
        return {
            'batch_id': state['batch_id'],
            'processing_stages_completed': state['current_stage'].value,
            'total_processing_time': state.get('processing_time', 0),
            'error_count': len(state['errors']),
            'success_rate': (len(state['final_results']) / len(state['candidates'])) * 100 if state['candidates'] else 0,
            'pipeline_efficiency': {
                'input_candidates': len(state['candidates']),
                'numeric_qualified': len([r for r in state.get('numeric_results', []) if r[1].passed]),
                'ai_analyzed': state['stats'].get('ai_analysis', {}).get('total_analyzed', 0),
                'final_ranked': len(state['final_results'])
            }
        }
    
    def _create_batch_result(self, final_state: ATSState, completed_at: str) -> ATSBatch:
        """Create final ATSBatch result from workflow state"""
        
        # Calculate qualified candidates
        qualified_count = len([r for r in final_state['final_results'] if r.ats_status != ATSStatus.REJECTED])
        
        return ATSBatch(
            job_id=final_state['job_criteria'].job_id,
            job_criteria=final_state['job_criteria'],
            candidates=final_state['candidates'],
            results=final_state['final_results'],
            batch_id=final_state['batch_id'],
            started_at=final_state['started_at'],
            completed_at=completed_at,
            total_candidates=len(final_state['candidates']),
            qualified_candidates=qualified_count,
            processing_status='completed' if not final_state['errors'] else 'completed_with_errors',
            stats=final_state['stats']
        )
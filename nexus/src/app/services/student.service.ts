import { Injectable, Inject, PLATFORM_ID } from '@angular/core';
import { isPlatformBrowser } from '@angular/common';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable } from 'rxjs';
import { tap } from 'rxjs/operators';
import { environment } from '../../environments/environment';

// Enhanced Interfaces for Student Dashboard
export interface StudentProfile {
  id: number;
  full_name: string;
  prn: string;
  email: string;
  phone: string;
  department: string;
  year: string;
  semester: string;
  cgpa: number;
  passing_year: number;
  skills: string[];
  resume_url?: string;
  profile_picture_url?: string;
  date_of_birth?: string;
  address?: string;
  profile_completeness: number;
  is_placement_eligible: boolean;
}

export interface CompanyOpportunity {
  id: number;
  company_name: string;
  company_id?: string;
  company_logo?: string;
  title: string;
  description: string;
  job_type: 'internship' | 'full-time';
  location: string;
  ctc_stipend: number;
  eligible_departments: string[];
  minimum_cgpa: number;
  passing_year: number;
  required_skills: string[];
  backlogs_allowed: boolean;
  selection_rounds: string[];
  deadline: string;
  status: 'active' | 'closed' | 'draft';
  eligibility_status: 'eligible' | 'not_eligible' | 'applied';
  application_status?: 'applied' | 'shortlisted' | 'rejected' | 'selected';
  created_at: string;
  updated_at: string;
}

export interface ResumeData {
  id?: number;
  name: string;
  email: string;
  phone: string;
  education: EducationItem[];
  skills: string[];
  projects: ProjectItem[];
  experience: ExperienceItem[];
  certifications?: CertificationItem[];
  achievements?: string[];
  raw_text: string;
  extracted_at?: string;
  version?: number;
  parsing_method?: string;
  parsing_note?: string;
}

export interface EducationItem {
  institution: string;
  degree: string;
  field_of_study: string;
  start_date: string;
  end_date: string;
  grade?: string;
  cgpa?: number;
}

export interface ProjectItem {
  title: string;
  description: string;
  technologies: string[];
  start_date?: string;
  end_date?: string;
  github_url?: string;
  live_url?: string;
}

export interface ExperienceItem {
  company: string;
  position: string;
  description: string;
  start_date: string;
  end_date: string;
  location?: string;
  is_current?: boolean;
}

export interface CertificationItem {
  name: string;
  issuer: string;
  issue_date: string;
  expiry_date?: string;
  credential_id?: string;
  url?: string;
}

export interface AIRoadmap {
  id: number;
  target_skill: string;
  target_company?: string;
  duration: string;
  difficulty_level?: 'beginner' | 'intermediate' | 'advanced';
  roadmap_data: {
    skill_breakdown: SkillBreakdown[];
    learning_phases: LearningPhase[];
    weekly_plan: WeeklyPlan[];
    practice_suggestions: PracticeSuggestion[];
    resources: ResourceItem[];
    milestones: MilestoneItem[];
  };
  progress?: {
    completed_phases: number;
    total_phases: number;
    completion_percentage: number;
  };
  created_at: string;
  updated_at: string;
}

export interface SkillBreakdown {
  skill: string;
  importance: 'high' | 'medium' | 'low';
  estimated_time: string;
  prerequisites?: string[];
}

export interface LearningPhase {
  phase_number: number;
  title: string;
  description: string;
  duration: string;
  topics: string[];
  deliverables: string[];
}

export interface WeeklyPlan {
  week: number;
  focus_areas: string[];
  tasks: TaskItem[];
  estimated_hours: number;
}

export interface TaskItem {
  task: string;
  type: 'theory' | 'practice' | 'project' | 'assessment';
  estimated_time: string;
  priority: 'high' | 'medium' | 'low';
}

export interface PracticeSuggestion {
  category: string;
  suggestions: string[];
  platforms?: string[];
}

export interface ResourceItem {
  title: string;
  type: 'course' | 'book' | 'article' | 'video' | 'documentation';
  url?: string;
  description: string;
  difficulty: 'beginner' | 'intermediate' | 'advanced';
}

export interface MilestoneItem {
  milestone: string;
  target_date: string;
  criteria: string[];
}

export interface MockInterview {
  id: number;
  interview_type: 'hr' | 'technical' | 'dsa' | 'role_based';
  difficulty: 'easy' | 'medium' | 'hard';
  duration_minutes: number;
  questions: InterviewQuestion[];
  responses: InterviewResponse[];
  score: number;
  feedback: InterviewFeedback;
  status: 'in_progress' | 'completed' | 'abandoned';
  started_at: string;
  completed_at?: string;
}

export interface InterviewQuestion {
  id: number;
  question: string;
  type: 'behavioral' | 'technical' | 'coding' | 'situational';
  expected_duration: number;
  hints?: string[];
}

export interface InterviewResponse {
  question_id: number;
  response: string;
  time_taken: number;
  confidence_level?: number;
}

export interface InterviewFeedback {
  overall_score: number;
  category_scores: {
    communication: number;
    technical_knowledge: number;
    problem_solving: number;
    confidence: number;
  };
  strengths: string[];
  weaknesses: string[];
  improvement_suggestions: string[];
  detailed_feedback: string;
}

export interface DashboardStats {
  total_opportunities: number;
  eligible_opportunities: number;
  applications_sent: number;
  interviews_taken: number;
  roadmaps_generated: number;
  profile_completeness: number;
  recent_activities: ActivityItem[];
  upcoming_deadlines: DeadlineItem[];
  placement_status: {
    is_placed: boolean;
    company_name?: string;
    offer_details?: OfferDetails;
  };
}

export interface ActivityItem {
  id: number;
  type: 'application' | 'interview' | 'roadmap' | 'profile_update';
  title: string;
  description: string;
  timestamp: string;
  status?: 'success' | 'pending' | 'failed';
}

export interface DeadlineItem {
  id: number;
  company_name: string;
  job_title: string;
  deadline: string;
  days_remaining: number;
  is_eligible: boolean;
}

export interface OfferDetails {
  position: string;
  ctc: number;
  joining_date: string;
  location: string;
  offer_letter_url?: string;
}

@Injectable({
  providedIn: 'root'
})
export class StudentService {
  private apiUrl = environment.apiUrl;

  constructor(
    private http: HttpClient,
    @Inject(PLATFORM_ID) private platformId: Object
  ) {}

  private getAuthHeaders() {
    let token = '';
    if (isPlatformBrowser(this.platformId)) {
      token = localStorage.getItem('token') || '';
      console.log('🔵 [STUDENT-SERVICE] Token from localStorage:', token ? 'Present' : 'Missing');
    }
    
    return {
      headers: new HttpHeaders({
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      })
    };
  }

  // Dashboard Stats
  getDashboardStats(): Observable<{ stats: DashboardStats }> {
    console.log('🔵 [STUDENT-SERVICE] Fetching dashboard stats');
    return this.http.get<{ stats: DashboardStats }>(`${this.apiUrl}/student/dashboard/stats`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Dashboard stats response:', response);
        })
      );
  }

  // Profile Management
  getProfile(): Observable<{ profile: StudentProfile }> {
    console.log('🔵 [STUDENT-SERVICE] Fetching student profile');
    return this.http.get<{ profile: StudentProfile }>(`${this.apiUrl}/student/profile`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Profile response:', response);
        })
      );
  }

  updateProfile(profileData: Partial<StudentProfile>): Observable<{ profile: StudentProfile }> {
    console.log('🔵 [STUDENT-SERVICE] Updating student profile:', profileData);
    return this.http.put<{ profile: StudentProfile }>(`${this.apiUrl}/student/profile`, profileData, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Profile updated:', response);
        })
      );
  }

  // Placement Opportunities
  getOpportunities(): Observable<{ opportunities: CompanyOpportunity[] }> {
    console.log('🔵 [STUDENT-SERVICE] Fetching placement opportunities');
    return this.http.get<{ opportunities: CompanyOpportunity[] }>(`${this.apiUrl}/student/opportunities`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Opportunities response:', response);
        })
      );
  }

  getOpportunityDetails(opportunityId: number): Observable<{ opportunity: CompanyOpportunity }> {
    console.log('🔵 [STUDENT-SERVICE] Fetching opportunity details:', opportunityId);
    return this.http.get<{ opportunity: CompanyOpportunity }>(`${this.apiUrl}/student/opportunity/${opportunityId}`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Opportunity details:', response);
        })
      );
  }

  applyToOpportunity(opportunityId: number): Observable<any> {
    console.log('🔵 [STUDENT-SERVICE] Applying to opportunity:', opportunityId);
    return this.http.post<any>(`${this.apiUrl}/student/opportunity/${opportunityId}/apply`, {}, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Application submitted:', response);
        })
      );
  }

  // Resume Management
  uploadResume(file: File): Observable<{ resume_data: ResumeData }> {
    console.log('🔵 [STUDENT-SERVICE] Uploading resume');
    const formData = new FormData();
    formData.append('resume', file);
    
    let token = '';
    if (isPlatformBrowser(this.platformId)) {
      token = localStorage.getItem('token') || '';
    }
    
    const headers = new HttpHeaders({
      'Authorization': `Bearer ${token}`
    });

    return this.http.post<{ resume_data: ResumeData }>(`${this.apiUrl}/student/resume/upload`, formData, { headers })
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Resume uploaded:', response);
        })
      );
  }

  getExistingResumeData(): Observable<{ resume_data: ResumeData | null, has_existing_data: boolean }> {
    console.log('🔵 [STUDENT-SERVICE] Fetching existing resume data');
    
    return this.http.get<{ resume_data: ResumeData | null, has_existing_data: boolean }>(`${this.apiUrl}/student/resume/get`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Existing resume data response:', response);
        })
      );
  }

  saveResumeData(resumeData: ResumeData): Observable<any> {
    console.log('🔵 [STUDENT-SERVICE] Saving resume data:', resumeData);
    return this.http.post<any>(`${this.apiUrl}/student/resume/save`, resumeData, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Resume data saved:', response);
        })
      );
  }

  // AI Roadmap Generator
  generateRoadmap(targetSkill: string, targetCompany?: string, duration?: string): Observable<{ roadmap: AIRoadmap }> {
    console.log('🔵 [STUDENT-SERVICE] Generating AI roadmap');
    const payload = { target_skill: targetSkill, target_company: targetCompany, duration };
    return this.http.post<{ roadmap: AIRoadmap }>(`${this.apiUrl}/student/ai/roadmap`, payload, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Roadmap generated:', response);
        })
      );
  }

  getRoadmaps(): Observable<{ roadmaps: AIRoadmap[] }> {
    console.log('🔵 [STUDENT-SERVICE] Fetching roadmaps');
    return this.http.get<{ roadmaps: AIRoadmap[] }>(`${this.apiUrl}/student/roadmaps`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Roadmaps response:', response);
        })
      );
  }

  // Mock Interview Module
  startMockInterview(interviewType: string, difficulty: string): Observable<{ interview: MockInterview }> {
    console.log('🔵 [STUDENT-SERVICE] Starting mock interview');
    const payload = { interview_type: interviewType, difficulty };
    return this.http.post<{ interview: MockInterview }>(`${this.apiUrl}/student/mock-interview/start`, payload, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Mock interview started:', response);
        })
      );
  }

  submitInterviewResponse(interviewId: number, questionId: number, response: string): Observable<any> {
    console.log('🔵 [STUDENT-SERVICE] Submitting interview response');
    const payload = { question_id: questionId, response };
    return this.http.post<any>(`${this.apiUrl}/student/mock-interview/${interviewId}/respond`, payload, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Response submitted:', response);
        })
      );
  }

  completeInterview(interviewId: number): Observable<{ feedback: any }> {
    console.log('🔵 [STUDENT-SERVICE] Completing interview');
    return this.http.post<{ feedback: any }>(`${this.apiUrl}/student/mock-interview/${interviewId}/complete`, {}, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Interview completed:', response);
        })
      );
  }

  getInterviewHistory(): Observable<{ interviews: MockInterview[] }> {
    console.log('🔵 [STUDENT-SERVICE] Fetching interview history');
    return this.http.get<{ interviews: MockInterview[] }>(`${this.apiUrl}/student/mock-interviews`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Interview history:', response);
        })
      );
  }

  // Application Management
  getApplications(): Observable<{ applications: any[] }> {
    console.log('🔵 [STUDENT-SERVICE] Fetching applications');
    return this.http.get<{ applications: any[] }>(`${this.apiUrl}/student/applications`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Applications response:', response);
        })
      );
  }

  withdrawApplication(opportunityId: number): Observable<any> {
    console.log('🔵 [STUDENT-SERVICE] Withdrawing application:', opportunityId);
    return this.http.delete<any>(`${this.apiUrl}/student/opportunity/${opportunityId}/withdraw`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Application withdrawn:', response);
        })
      );
  }

  // Roadmap Progress Management
  updateRoadmapProgress(roadmapId: number, phaseId: number, completed: boolean): Observable<any> {
    console.log('🔵 [STUDENT-SERVICE] Updating roadmap progress');
    const payload = { phase_id: phaseId, completed };
    return this.http.patch<any>(`${this.apiUrl}/student/roadmap/${roadmapId}/progress`, payload, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Progress updated:', response);
        })
      );
  }

  deleteRoadmap(roadmapId: number): Observable<any> {
    console.log('🔵 [STUDENT-SERVICE] Deleting roadmap:', roadmapId);
    return this.http.delete<any>(`${this.apiUrl}/student/roadmap/${roadmapId}`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Roadmap deleted:', response);
        })
      );
  }

  // Interview Management
  getInterviewDetails(interviewId: number): Observable<{ interview: MockInterview }> {
    console.log('🔵 [STUDENT-SERVICE] Fetching interview details:', interviewId);
    return this.http.get<{ interview: MockInterview }>(`${this.apiUrl}/student/mock-interview/${interviewId}`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Interview details:', response);
        })
      );
  }

  retakeInterview(interviewId: number): Observable<{ interview: MockInterview }> {
    console.log('🔵 [STUDENT-SERVICE] Retaking interview:', interviewId);
    return this.http.post<{ interview: MockInterview }>(`${this.apiUrl}/student/mock-interview/${interviewId}/retake`, {}, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Interview retaken:', response);
        })
      );
  }

  // Analytics and Insights
  getPlacementInsights(): Observable<{ insights: any }> {
    console.log('🔵 [STUDENT-SERVICE] Fetching placement insights');
    return this.http.get<{ insights: any }>(`${this.apiUrl}/student/insights`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Insights response:', response);
        })
      );
  }

  // Notifications
  getNotifications(): Observable<{ notifications: any[] }> {
    console.log('🔵 [STUDENT-SERVICE] Fetching notifications');
    return this.http.get<{ notifications: any[] }>(`${this.apiUrl}/student/notifications`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Notifications response:', response);
        })
      );
  }

  markNotificationAsRead(notificationId: number): Observable<any> {
    console.log('🔵 [STUDENT-SERVICE] Marking notification as read:', notificationId);
    return this.http.patch<any>(`${this.apiUrl}/student/notification/${notificationId}/read`, {}, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [STUDENT-SERVICE] Notification marked as read:', response);
        })
      );
  }
}
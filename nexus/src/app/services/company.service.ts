import { Injectable, Inject, PLATFORM_ID } from '@angular/core';
import { isPlatformBrowser } from '@angular/common';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable } from 'rxjs';
import { tap } from 'rxjs/operators';
import { environment } from '../../environments/environment';

export interface DashboardStats {
  active_job_drives: number;
  total_applicants: number;
  shortlisted_students: number;
  upcoming_deadlines: number;
}

export interface JobPosting {
  id: number;
  title: string;
  location: string;
  deadline: string;
  applicants_count: number;
  status: 'draft' | 'active' | 'closed';
  job_type: 'internship' | 'full-time';
  created_at: string;
}

export interface JobCreateRequest {
  title: string;
  description: string;
  location: string;
  job_type: 'internship' | 'full-time';
  ctc_stipend: number;
  eligible_departments: string[];
  minimum_cgpa: number;
  passing_year: number;
  required_skills: string[];
  backlogs_allowed: boolean;
  selection_rounds: string[];
  deadline: string;
  status: 'draft' | 'active';
}

export interface JobApplicant {
  id: number;
  student_id: number;
  full_name: string;
  prn: string;
  email: string;
  department: string;
  cgpa: number;
  skills: string[];
  resume_url: string;
  status: 'applied' | 'shortlisted' | 'rejected';
  applied_at: string;
}

export interface Application {
  id: number;
  student_id: number;
  student_name: string;
  student_prn: string;
  email: string;
  department: string;
  cgpa: number;
  status: 'applied' | 'shortlisted' | 'rejected' | 'selected';
  applied_at: string;
  resume_url?: string;
}

export interface JobWithApplications {
  id: number;
  title: string;
  job_type: 'internship' | 'full-time';
  location: string;
  deadline: string;
  status: 'active' | 'closed';
  created_at: string;
  applications_count: number;
  latest_application: string;
  pending_count: number;
  shortlisted_count: number;
  rejected_count: number;
  selected_count: number;
}

export interface CompanyProfile {
  company_name: string;
  industry: string;
  description: string;
  contact_person_name: string;
  contact_email: string;
  phone: string;
  website: string;
  address: string;
  city: string;
  state: string;
  pincode: string;
  established_year: number;
  employee_count: string;
  logo_url?: string;
}

export interface ATSResult {
  student_id: number;
  application_id: number;
  student_name: string;
  final_score: number;
  rank: number;
  ats_status: string;
  recommendation: string;
  processed_at: string;
  numeric_evaluation?: {
    passed: boolean;
    cgpa_score: number;
    department_match: boolean;
    year_eligible: boolean;
    overall_numeric_score: number;
    rejection_reasons: string[];
  };
  ai_evaluation?: {
    skills_match_score: number;
    experience_relevance: number;
    cultural_fit_score: number;
    overall_ai_score: number;
    strengths: string[];
    weaknesses: string[];
    confidence_level: number;
  };
}

export interface ATSBatchResult {
  batch_id: string;
  job_id: number;
  job_title: string;
  company_name: string;
  processing_summary: {
    total_candidates: number;
    qualified_candidates: number;
    processing_time: number;
    processing_status: string;
  };
  status_distribution: { [key: string]: number };
  score_statistics: {
    min_score: number;
    max_score: number;
    avg_score: number;
  };
  top_candidates: Array<{
    student_id: number;
    student_name: string;
    final_score: number;
    rank: number;
    ats_status: string;
    recommendation: string;
  }>;
  pipeline_stats: any;
  completed_at: string;
}

@Injectable({
  providedIn: 'root'
})
export class CompanyService {
  private apiUrl = environment.apiUrl;

  constructor(
    private http: HttpClient,
    @Inject(PLATFORM_ID) private platformId: Object
  ) {}

  private getAuthHeaders() {
    let token = '';
    if (isPlatformBrowser(this.platformId)) {
      token = localStorage.getItem('token') || '';
      console.log('🔵 [COMPANY-SERVICE] Token from localStorage:', token ? 'Present' : 'Missing');
      
      if (!token) {
        console.error('❌ [COMPANY-SERVICE] No token found in localStorage');
      }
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
    console.log('🔵 [COMPANY-SERVICE] Fetching dashboard stats');
    console.log('🔵 [COMPANY-SERVICE] API URL:', `${this.apiUrl}/company/dashboard/stats`);
    
    return this.http.get<{ stats: DashboardStats }>(`${this.apiUrl}/company/dashboard/stats`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [COMPANY-SERVICE] Dashboard stats response:', response);
        })
      );
  }

  // Job Management
  getJobs(): Observable<{ jobs: JobPosting[] }> {
    console.log('🔵 [COMPANY-SERVICE] Fetching company jobs');
    console.log('🔵 [COMPANY-SERVICE] API URL:', `${this.apiUrl}/company/jobs`);
    
    return this.http.get<{ jobs: JobPosting[] }>(`${this.apiUrl}/company/jobs`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [COMPANY-SERVICE] Jobs response:', response);
        })
      );
  }

  createJob(jobData: JobCreateRequest): Observable<any> {
    console.log('🔵 [COMPANY-SERVICE] Creating new job:', jobData);
    return this.http.post<any>(`${this.apiUrl}/company/job/create`, jobData, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [COMPANY-SERVICE] Job created response:', response);
        })
      );
  }

  getJobDetails(jobId: number): Observable<{ job: any }> {
    console.log('🔵 [COMPANY-SERVICE] Fetching job details for ID:', jobId);
    return this.http.get<{ job: any }>(`${this.apiUrl}/company/job/${jobId}`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [COMPANY-SERVICE] Job details response:', response);
        })
      );
  }

  updateJob(jobId: number, jobData: JobCreateRequest): Observable<any> {
    console.log('🔵 [COMPANY-SERVICE] Updating job:', jobId, jobData);
    return this.http.put<any>(`${this.apiUrl}/company/job/${jobId}`, jobData, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [COMPANY-SERVICE] Job updated response:', response);
        })
      );
  }

  deleteJob(jobId: number): Observable<any> {
    console.log('🔵 [COMPANY-SERVICE] Deleting job:', jobId);
    return this.http.delete<any>(`${this.apiUrl}/company/job/${jobId}`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [COMPANY-SERVICE] Job deleted response:', response);
        })
      );
  }

  updateJobStatus(jobId: number, status: string): Observable<any> {
    console.log('🔵 [COMPANY-SERVICE] Updating job status:', jobId, status);
    return this.http.patch<any>(`${this.apiUrl}/company/job/${jobId}/status`, { status }, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [COMPANY-SERVICE] Job status updated:', response);
        })
      );
  }

  // Applications Management
  getJobApplicants(jobId: number): Observable<{ applicants: JobApplicant[], job_title: string }> {
    console.log('🔵 [COMPANY-SERVICE] Fetching job applicants for job:', jobId);
    return this.http.get<{ applicants: JobApplicant[], job_title: string }>(`${this.apiUrl}/company/job/${jobId}/applicants`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [COMPANY-SERVICE] Applicants response:', response);
        })
      );
  }

  updateApplicantStatus(jobId: number, applicantId: number, status: 'shortlisted' | 'rejected'): Observable<any> {
    console.log('🔵 [COMPANY-SERVICE] Updating applicant status:', jobId, applicantId, status);
    const payload = { status };
    return this.http.patch<any>(`${this.apiUrl}/company/job/${jobId}/applicant/${applicantId}/status`, payload, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [COMPANY-SERVICE] Applicant status updated:', response);
        })
      );
  }

  // Profile Management
  getProfile(): Observable<{ profile: CompanyProfile }> {
    console.log('🔵 [COMPANY-SERVICE] Fetching company profile');
    return this.http.get<{ profile: CompanyProfile }>(`${this.apiUrl}/company/profile`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [COMPANY-SERVICE] Profile response:', response);
        })
      );
  }

  updateProfile(profileData: Partial<CompanyProfile>): Observable<{ profile: CompanyProfile }> {
    console.log('🔵 [COMPANY-SERVICE] Updating company profile:', profileData);
    return this.http.put<{ profile: CompanyProfile }>(`${this.apiUrl}/company/profile`, profileData, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [COMPANY-SERVICE] Profile updated:', response);
        })
      );
  }

  // Applications Management
  getAllApplications(): Observable<{ jobs: JobWithApplications[] }> {
    console.log('🔵 [COMPANY-SERVICE] Getting all job postings with applications');
    return this.http.get<{ jobs: JobWithApplications[] }>(`${this.apiUrl}/company/applications`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [COMPANY-SERVICE] Job postings with applications loaded:', response);
        })
      );
  }

  getJobApplications(jobId: number): Observable<{ applications: Application[], job: { id: number, title: string } }> {
    console.log('🔵 [COMPANY-SERVICE] Getting applications for job:', jobId);
    return this.http.get<{ applications: Application[], job: { id: number, title: string } }>(`${this.apiUrl}/company/job/${jobId}/applications`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [COMPANY-SERVICE] Job applications loaded:', response);
        })
      );
  }

  updateApplicationStatus(applicationId: number, status: string): Observable<{ message: string }> {
    console.log('🔵 [COMPANY-SERVICE] Updating application status:', applicationId, status);
    return this.http.put<{ message: string }>(`${this.apiUrl}/company/application/${applicationId}/status`, 
      { status }, 
      this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [COMPANY-SERVICE] Application status updated:', response);
        })
      );
  }

  // ATS Management
  startATSProcessing(jobId: number): Observable<{ batch_id: string; message: string; summary: ATSBatchResult }> {
    console.log('🔵 [COMPANY-SERVICE] Starting ATS processing for job:', jobId);
    return this.http.post<{ batch_id: string; message: string; summary: ATSBatchResult }>(`${this.apiUrl}/tnp/job/${jobId}/ats/start`, {}, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [COMPANY-SERVICE] ATS processing started:', response);
        })
      );
  }

  getATSResults(jobId: number, batchId: string): Observable<{ summary: ATSBatchResult; detailed_results: ATSResult[] }> {
    console.log('🔵 [COMPANY-SERVICE] Getting ATS results for job:', jobId, 'batch:', batchId);
    return this.http.get<{ summary: ATSBatchResult; detailed_results: ATSResult[] }>(`${this.apiUrl}/tnp/job/${jobId}/ats/results/${batchId}`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [COMPANY-SERVICE] ATS results retrieved:', response);
        })
      );
  }
}
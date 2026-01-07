import { Injectable } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../environments/environment';

// T&P Dashboard Interfaces
export interface TnpDashboardStats {
  total_companies: number;
  total_students: number;
  total_job_postings: number;
  active_job_postings: number;
  total_applications: number;
  placed_students: number;
  upcoming_deadlines: number;
  recent_registrations: number;
}

export interface JobPosting {
  id: number;
  title: string;
  company_name: string;
  company_id: number;
  description: string;
  location: string;
  job_type: 'internship' | 'full-time' | 'part-time';
  ctc_stipend: string;
  eligible_departments: string[];
  minimum_cgpa: number;
  passing_year: number;
  deadline: string;
  status: 'draft' | 'active' | 'closed';
  created_at: string;
  updated_at: string;
  applicants_count: number;
  shortlisted_count: number;
  selected_count: number;
  rejected_count: number;
}

export interface Company {
  id: number;
  company_name: string;
  industry: string;
  website: string;
  contact_person_name: string;
  contact_email: string;
  contact_phone: string;
  address: string;
  created_at: string;
  job_postings_count: number;
  active_postings_count: number;
}

export interface Student {
  id: number;
  full_name: string;
  prn: string;
  email: string;
  department: string;
  cgpa: number;
  passing_year: number;
  skills: string[];
  resume_url: string;
  applications_count: number;
  placement_status: 'not_placed' | 'placed' | 'offer_received';
}

export interface JobApplicant {
  application_id: number;
  student_id: number;
  prn: string;
  student_name: string;
  email: string;
  department: string;
  cgpa: number;
  passing_year: number;
  skills: string[];
  resume_url: string;
  phone_number: string;
  address: string;
  application_status: 'applied' | 'shortlisted' | 'rejected' | 'selected';
  applied_at: string;
}

export interface JobApplicantsResponse {
  job: {
    id: number;
    title: string;
    company_name: string;
  };
  applicants: JobApplicant[];
  total_applicants: number;
}

export interface ATSProcessingResponse {
  message: string;
  batch_id: string;
  summary: ATSSummary;
}

export interface ATSSummary {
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
  status_distribution: {
    [key: string]: number;
  };
  score_statistics: {
    min_score: number;
    max_score: number;
    avg_score: number;
  };
  top_candidates: ATSCandidate[];
  pipeline_stats: {
    input_candidates: number;
    numeric_qualified: number;
    ai_analyzed: number;
    final_ranked: number;
  };
  completed_at: string;
}

export interface ATSCandidate {
  student_id: number;
  student_name: string;
  final_score: number;
  rank: number;
  ats_status: string;
  recommendation: string;
}

export interface ATSResultsResponse {
  batch_id: string;
  job_id: number;
  summary: ATSSummary;
  detailed_results: ATSDetailedResult[];
}

export interface ATSDetailedResult {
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

export interface PlacementDrive {
  id: number;
  job_id: number;
  job_title: string;
  company_name: string;
  drive_date: string;
  location: string;
  status: 'scheduled' | 'ongoing' | 'completed' | 'cancelled';
  registered_students: number;
  selected_students: number;
}

@Injectable({
  providedIn: 'root'
})
export class TnpService {
  private apiUrl = environment.apiUrl;

  constructor(private http: HttpClient) {}

  private getAuthHeaders(): { headers: HttpHeaders } {
    const token = localStorage.getItem('token');
    return {
      headers: new HttpHeaders({
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
      })
    };
  }

  // Dashboard Statistics
  getDashboardStats(): Observable<{ stats: TnpDashboardStats }> {
    console.log('🔵 [TNP-SERVICE] Getting dashboard statistics');
    return this.http.get<{ stats: TnpDashboardStats }>(`${this.apiUrl}/tnp/dashboard/stats`, this.getAuthHeaders());
  }

  // Job Postings Management
  getAllJobPostings(): Observable<{ jobs: JobPosting[] }> {
    console.log('🔵 [TNP-SERVICE] Getting all job postings');
    return this.http.get<{ jobs: JobPosting[] }>(`${this.apiUrl}/tnp/jobs`, this.getAuthHeaders());
  }

  getJobPostingById(jobId: number): Observable<{ job: JobPosting }> {
    console.log('🔵 [TNP-SERVICE] Getting job posting:', jobId);
    return this.http.get<{ job: JobPosting }>(`${this.apiUrl}/tnp/job/${jobId}`, this.getAuthHeaders());
  }

  updateJobStatus(jobId: number, status: string): Observable<{ message: string }> {
    console.log('🔵 [TNP-SERVICE] Updating job status:', jobId, status);
    return this.http.patch<{ message: string }>(`${this.apiUrl}/tnp/job/${jobId}/status`, { status }, this.getAuthHeaders());
  }

  getJobApplicants(jobId: number): Observable<JobApplicantsResponse> {
    console.log('🔵 [TNP-SERVICE] Getting job applicants for job:', jobId);
    return this.http.get<JobApplicantsResponse>(`${this.apiUrl}/tnp/job/${jobId}/applicants`, this.getAuthHeaders());
  }

  startATSProcessing(jobId: number): Observable<ATSProcessingResponse> {
    console.log('🚀 [TNP-SERVICE] Starting ATS processing for job:', jobId);
    return this.http.post<ATSProcessingResponse>(`${this.apiUrl}/tnp/job/${jobId}/ats/start`, {}, this.getAuthHeaders());
  }

  getATSResults(jobId: number, batchId: string): Observable<ATSResultsResponse> {
    console.log('📊 [TNP-SERVICE] Getting ATS results for batch:', batchId);
    return this.http.get<ATSResultsResponse>(`${this.apiUrl}/tnp/job/${jobId}/ats/results/${batchId}`, this.getAuthHeaders());
  }

  // Company Management
  getAllCompanies(): Observable<{ companies: Company[] }> {
    console.log('🔵 [TNP-SERVICE] Getting all companies');
    return this.http.get<{ companies: Company[] }>(`${this.apiUrl}/tnp/companies`, this.getAuthHeaders());
  }

  getCompanyById(companyId: number): Observable<{ company: Company }> {
    console.log('🔵 [TNP-SERVICE] Getting company:', companyId);
    return this.http.get<{ company: Company }>(`${this.apiUrl}/tnp/company/${companyId}`, this.getAuthHeaders());
  }

  // Student Management
  getAllStudents(): Observable<{ students: Student[] }> {
    console.log('🔵 [TNP-SERVICE] Getting all students');
    return this.http.get<{ students: Student[] }>(`${this.apiUrl}/tnp/students`, this.getAuthHeaders());
  }

  getStudentById(studentId: number): Observable<{ student: Student }> {
    console.log('🔵 [TNP-SERVICE] Getting student:', studentId);
    return this.http.get<{ student: Student }>(`${this.apiUrl}/tnp/student/${studentId}`, this.getAuthHeaders());
  }

  // Placement Drives
  getPlacementDrives(): Observable<{ drives: PlacementDrive[] }> {
    console.log('🔵 [TNP-SERVICE] Getting placement drives');
    return this.http.get<{ drives: PlacementDrive[] }>(`${this.apiUrl}/tnp/placement-drives`, this.getAuthHeaders());
  }

  // Reports and Analytics
  getPlacementReport(): Observable<any> {
    console.log('🔵 [TNP-SERVICE] Getting placement report');
    return this.http.get(`${this.apiUrl}/tnp/reports/placement`, this.getAuthHeaders());
  }

  getCompanyReport(): Observable<any> {
    console.log('🔵 [TNP-SERVICE] Getting company report');
    return this.http.get(`${this.apiUrl}/tnp/reports/companies`, this.getAuthHeaders());
  }

  getStudentReport(): Observable<any> {
    console.log('🔵 [TNP-SERVICE] Getting student report');
    return this.http.get(`${this.apiUrl}/tnp/reports/students`, this.getAuthHeaders());
  }
}
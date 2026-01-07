import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router, RouterModule } from '@angular/router';
import { AuthService, User } from '../../services/auth.service';
import { TnpService, TnpDashboardStats, JobPosting, JobApplicant, JobApplicantsResponse } from '../../services/tnp.service';
import { NotificationPanelComponent } from '../../components/shared/notification-panel/notification-panel.component';

@Component({
  selector: 'app-tnp-dashboard',
  standalone: true,
  imports: [CommonModule, RouterModule, NotificationPanelComponent],
  templateUrl: './tnp-dashboard.html',
  styleUrl: './tnp-dashboard.scss',
})
export class TnpDashboard implements OnInit {
  currentUser = signal<User | null>(null);
  dashboardStats = signal<TnpDashboardStats | null>(null);
  jobPostings = signal<JobPosting[]>([]);
  isLoadingStats = signal(true);
  isLoadingJobs = signal(true);
  errorMessage = signal('');
  selectedJobStatus = signal<'all' | 'active' | 'closed' | 'draft'>('all');
  
  // Job Applicants View
  showApplicantsView = signal(false);
  selectedJobApplicants = signal<JobApplicantsResponse | null>(null);
  isLoadingApplicants = signal(false);
  
  // ATS Processing
  isATSProcessing = signal(false);

  constructor(
    private authService: AuthService,
    private tnpService: TnpService,
    private router: Router
  ) {}

  ngOnInit(): void {
    // Get current user
    this.authService.currentUser$.subscribe(user => {
      this.currentUser.set(user);
    });

    // Load job postings first, then stats
    this.loadJobPostings();
  }

  loadDashboardStats(): void {
    this.isLoadingStats.set(true);
    this.tnpService.getDashboardStats().subscribe({
      next: (response) => {
        this.dashboardStats.set(response.stats);
        this.isLoadingStats.set(false);
      },
      error: (error) => {
        console.error('Error loading dashboard stats:', error);
        // Don't show error for stats, just use calculated values from jobs
        this.isLoadingStats.set(false);
      }
    });
  }

  loadJobPostings(): void {
    this.isLoadingJobs.set(true);
    this.tnpService.getAllJobPostings().subscribe({
      next: (response) => {
        this.jobPostings.set(response.jobs);
        this.isLoadingJobs.set(false);
        // Load stats after jobs are loaded
        this.loadDashboardStats();
      },
      error: (error) => {
        console.error('Error loading job postings:', error);
        this.errorMessage.set('Failed to load job postings');
        this.isLoadingJobs.set(false);
      }
    });
  }

  onLogout(): void {
    this.authService.logout();
    this.router.navigate(['/']);
  }

  getTnpName(): string {
    return this.currentUser()?.profile?.fullName || 'T&P Officer';
  }

  navigateToProfile(): void {
    this.router.navigate(['/tnp/profile']);
  }

  setJobStatusFilter(status: 'all' | 'active' | 'closed' | 'draft'): void {
    this.selectedJobStatus.set(status);
  }

  getFilteredJobs(): JobPosting[] {
    const allJobs = this.jobPostings();
    const statusFilter = this.selectedJobStatus();
    
    if (statusFilter === 'all') {
      return allJobs;
    }
    
    return allJobs.filter(job => job.status === statusFilter);
  }

  formatDate(dateString: string): string {
    if (!dateString) return 'N/A';
    return new Date(dateString).toLocaleDateString();
  }

  getStatusBadgeClass(status: string): string {
    switch (status) {
      case 'active':
        return 'status-active';
      case 'closed':
        return 'status-closed';
      case 'draft':
        return 'status-draft';
      default:
        return 'status-default';
    }
  }

  getJobTypeClass(jobType: string): string {
    switch (jobType) {
      case 'internship':
        return 'job-type-internship';
      case 'full-time':
        return 'job-type-fulltime';
      case 'part-time':
        return 'job-type-parttime';
      default:
        return 'job-type-default';
    }
  }

  isDeadlineNear(deadline: string): boolean {
    if (!deadline) return false;
    const deadlineDate = new Date(deadline);
    const today = new Date();
    const diffTime = deadlineDate.getTime() - today.getTime();
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
    return diffDays <= 7 && diffDays >= 0;
  }

  viewJobDetails(jobId: number): void {
    this.loadJobApplicants(jobId);
  }

  loadJobApplicants(jobId: number): void {
    this.isLoadingApplicants.set(true);
    this.showApplicantsView.set(true);
    
    this.tnpService.getJobApplicants(jobId).subscribe({
      next: (response) => {
        this.selectedJobApplicants.set(response);
        this.isLoadingApplicants.set(false);
      },
      error: (error) => {
        console.error('Error loading job applicants:', error);
        this.errorMessage.set('Failed to load job applicants');
        this.isLoadingApplicants.set(false);
      }
    });
  }

  backToJobsList(): void {
    this.showApplicantsView.set(false);
    this.selectedJobApplicants.set(null);
  }

  startATS(): void {
    const jobData = this.selectedJobApplicants();
    if (jobData) {
      console.log('Starting ATS for job:', jobData.job.title);
      
      // Show loading state
      this.isATSProcessing.set(true);
      
      this.tnpService.startATSProcessing(jobData.job.id).subscribe({
        next: (response) => {
          console.log('ATS processing started:', response);
          this.isATSProcessing.set(false);
          
          // Navigate to dedicated ATS results page
          this.router.navigate(['/tnp/jobs', jobData.job.id, 'ats-results', response.batch_id]);
        },
        error: (error) => {
          console.error('Error starting ATS:', error);
          this.isATSProcessing.set(false);
          
          let errorMessage = 'Failed to start ATS processing.';
          if (error.error?.error) {
            errorMessage += `\n\nError: ${error.error.error}`;
          }
          
          alert(errorMessage);
        }
      });
    }
  }

  getApplicantStatusClass(status: string): string {
    switch (status) {
      case 'applied':
        return 'status-applied';
      case 'shortlisted':
        return 'status-shortlisted';
      case 'selected':
        return 'status-selected';
      case 'rejected':
        return 'status-rejected';
      default:
        return 'status-default';
    }
  }

  downloadResume(resumeUrl: string, studentName: string): void {
    if (resumeUrl && resumeUrl !== 'uploaded') {
      // TODO: Implement resume download
      console.log('Downloading resume for:', studentName);
      alert(`Resume download for ${studentName}\n\nThis feature will be implemented soon!`);
    } else {
      alert('Resume not available');
    }
  }

  updateJobStatus(jobId: number, status: string): void {
    this.tnpService.updateJobStatus(jobId, status).subscribe({
      next: () => {
        // Reload jobs to reflect the change
        this.loadJobPostings();
        this.loadDashboardStats();
      },
      error: (error) => {
        console.error('Error updating job status:', error);
        this.errorMessage.set('Failed to update job status');
      }
    });
  }

  getJobCountByStatus(status: string): number {
    if (status === 'all') {
      return this.jobPostings().length;
    }
    return this.jobPostings().filter(job => job.status === status).length;
  }

  getTotalApplications(): number {
    return this.jobPostings().reduce((total, job) => total + job.applicants_count, 0);
  }

  // Helper methods for applicant filtering
  getApplicantsByStatus(status: string): number {
    const applicants = this.selectedJobApplicants()?.applicants;
    if (!applicants) return 0;
    return applicants.filter(applicant => applicant.application_status === status).length;
  }

  getShortlistedCount(): number {
    return this.getApplicantsByStatus('shortlisted');
  }

  getSelectedCount(): number {
    return this.getApplicantsByStatus('selected');
  }

  getRejectedCount(): number {
    return this.getApplicantsByStatus('rejected');
  }
}

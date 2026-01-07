import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router, RouterModule } from '@angular/router';
import { AuthService, User } from '../../services/auth.service';
import { CompanyService, DashboardStats, JobPosting, Application, JobWithApplications } from '../../services/company.service';
import { NotificationPanelComponent } from '../../components/shared/notification-panel/notification-panel.component';

@Component({
  selector: 'app-company-dashboard',
  standalone: true,
  imports: [CommonModule, RouterModule, NotificationPanelComponent],
  templateUrl: './company-dashboard.html',
  styleUrl: './company-dashboard.scss',
})
export class CompanyDashboard implements OnInit {
  currentUser = signal<User | null>(null);
  dashboardStats = signal<DashboardStats | null>(null);
  jobs = signal<JobPosting[]>([]);
  isLoadingStats = signal(true);
  isLoadingJobs = signal(true);
  errorMessage = signal('');
  activeTab = signal<'draft' | 'active' | 'closed' | 'applications'>('active');
  applications = signal<Application[]>([]);
  jobsWithApplications = signal<JobWithApplications[]>([]);
  selectedJobApplications = signal<{ applications: Application[], job: { id: number, title: string } } | null>(null);
  isLoadingApplications = signal(false);
  showJobApplications = signal(false);

  constructor(
    private authService: AuthService,
    private companyService: CompanyService,
    private router: Router
  ) {}

  ngOnInit(): void {
    // Get current user
    this.authService.currentUser$.subscribe(user => {
      this.currentUser.set(user);
    });

    // Load dashboard data
    this.loadDashboardStats();
    this.loadJobs();
    this.loadApplications();
  }

  loadDashboardStats(): void {
    this.isLoadingStats.set(true);
    this.companyService.getDashboardStats().subscribe({
      next: (response) => {
        this.dashboardStats.set(response.stats);
        this.isLoadingStats.set(false);
      },
      error: (error) => {
        console.error('Error loading dashboard stats:', error);
        this.errorMessage.set('Failed to load dashboard statistics');
        this.isLoadingStats.set(false);
      }
    });
  }

  loadJobs(): void {
    this.isLoadingJobs.set(true);
    this.companyService.getJobs().subscribe({
      next: (response) => {
        this.jobs.set(response.jobs);
        this.isLoadingJobs.set(false);
      },
      error: (error) => {
        console.error('Error loading jobs:', error);
        this.errorMessage.set('Failed to load job postings');
        this.isLoadingJobs.set(false);
      }
    });
  }

  loadApplications(): void {
    this.isLoadingApplications.set(true);
    this.companyService.getAllApplications().subscribe({
      next: (response) => {
        this.jobsWithApplications.set(response.jobs);
        this.isLoadingApplications.set(false);
      },
      error: (error) => {
        console.error('Error loading job postings with applications:', error);
        this.errorMessage.set('Failed to load job postings');
        this.isLoadingApplications.set(false);
      }
    });
  }

  loadJobApplications(jobId: number): void {
    this.isLoadingApplications.set(true);
    this.companyService.getJobApplications(jobId).subscribe({
      next: (response) => {
        this.selectedJobApplications.set(response);
        this.showJobApplications.set(true);
        this.isLoadingApplications.set(false);
      },
      error: (error) => {
        console.error('Error loading job applications:', error);
        this.errorMessage.set('Failed to load job applications');
        this.isLoadingApplications.set(false);
      }
    });
  }

  onLogout(): void {
    this.authService.logout();
    this.router.navigate(['/']);
  }

  getCompanyName(): string {
    return this.currentUser()?.profile?.company_name || 'Company';
  }

  getHRName(): string {
    return this.currentUser()?.profile?.contact_person_name || 'HR Manager';
  }

  navigateToJobForm(): void {
    this.router.navigate(['/company/job/create']);
  }

  navigateToApplications(jobId: number): void {
    this.router.navigate(['/company/jobs', jobId, 'applications']);
  }

  navigateToProfile(): void {
    this.router.navigate(['/company/profile']);
  }

  updateJobStatus(jobId: number, status: string): void {
    this.companyService.updateJobStatus(jobId, status).subscribe({
      next: () => {
        // Reload jobs to reflect the change
        this.loadJobs();
      },
      error: (error) => {
        console.error('Error updating job status:', error);
        this.errorMessage.set('Failed to update job status');
      }
    });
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

  isDeadlineNear(deadline: string): boolean {
    if (!deadline) return false;
    const deadlineDate = new Date(deadline);
    const today = new Date();
    const diffTime = deadlineDate.getTime() - today.getTime();
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
    return diffDays <= 3 && diffDays >= 0;
  }

  getDraftJobs(): JobPosting[] {
    return this.jobs().filter(job => job.status === 'draft');
  }

  getActiveAndClosedJobs(): JobPosting[] {
    return this.jobs().filter(job => job.status === 'active' || job.status === 'closed');
  }

  editDraft(jobId: number): void {
    // Navigate to edit page (you can create this route later)
    this.router.navigate(['/company/job/edit', jobId]);
  }

  deleteDraft(jobId: number): void {
    if (confirm('Are you sure you want to delete this draft? This action cannot be undone.')) {
      this.companyService.deleteJob(jobId).subscribe({
        next: () => {
          // Reload jobs to reflect the change
          this.loadJobs();
        },
        error: (error) => {
          console.error('Error deleting draft:', error);
          // Display the actual backend error message
          const errorMessage = error?.error?.error || error?.message || 'Failed to delete draft';
          this.errorMessage.set(errorMessage);
        }
      });
    }
  }

  // This method is now only used for draft jobs since delete button is removed from active/closed jobs
  deleteJob(jobId: number, jobTitle: string, jobStatus: string): void {
    const confirmMessage = `Are you sure you want to delete the draft "${jobTitle}"?\n\nThis action cannot be undone.`;
    
    if (confirm(confirmMessage)) {
      this.companyService.deleteJob(jobId).subscribe({
        next: () => {
          // Reload jobs to reflect the change
          this.loadJobs();
          // Also reload stats as job counts may have changed
          this.loadDashboardStats();
        },
        error: (error) => {
          console.error('Error deleting job:', error);
          // Display the actual backend error message
          const backendError = error?.error?.error || error?.message || 'Failed to delete job';
          this.errorMessage.set(backendError);
        }
      });
    }
  }

  // Tab management methods
  setActiveTab(tab: 'draft' | 'active' | 'closed' | 'applications'): void {
    this.activeTab.set(tab);
    
    // Reset applications view when switching tabs
    if (tab !== 'applications') {
      this.showJobApplications.set(false);
      this.selectedJobApplications.set(null);
    }
    
    // Load applications when switching to applications tab
    if (tab === 'applications' && this.jobsWithApplications().length === 0) {
      this.loadApplications();
    }
  }

  getFilteredJobs(): JobPosting[] {
    const allJobs = this.jobs();
    const currentTab = this.activeTab();
    
    // Don't filter jobs for applications tab
    if (currentTab === 'applications') {
      return [];
    }
    
    return allJobs.filter(job => job.status === currentTab);
  }

  getFilteredApplications(): Application[] {
    return this.selectedJobApplications()?.applications || [];
  }

  getJobsWithApplications(): JobWithApplications[] {
    return this.jobsWithApplications();
  }

  getJobCountByStatus(status: 'draft' | 'active' | 'closed'): number {
    return this.jobs().filter(job => job.status === status).length;
  }

  getTotalApplicationsCount(): number {
    return this.jobsWithApplications().reduce((total, job) => total + job.applications_count, 0);
  }

  // Navigation methods
  viewJobApplications(jobId: number): void {
    this.loadJobApplications(jobId);
  }

  backToJobsList(): void {
    this.showJobApplications.set(false);
    this.selectedJobApplications.set(null);
  }

  // Application management methods
  updateApplicationStatus(applicationId: number, status: string): void {
    this.companyService.updateApplicationStatus(applicationId, status).subscribe({
      next: () => {
        // Reload current job applications to reflect the change
        const currentJob = this.selectedJobApplications();
        if (currentJob) {
          this.loadJobApplications(currentJob.job.id);
        }
        // Also reload job postings to update counts
        this.loadApplications();
        // Also reload stats as application counts may have changed
        this.loadDashboardStats();
      },
      error: (error) => {
        console.error('Error updating application status:', error);
        this.errorMessage.set('Failed to update application status');
      }
    });
  }

  viewStudentProfile(studentId: number): void {
    this.router.navigate(['/company/student', studentId]);
  }

  getApplicationStatusBadgeClass(status: string): string {
    switch (status) {
      case 'applied':
        return 'status-applied';
      case 'shortlisted':
        return 'status-shortlisted';
      case 'rejected':
        return 'status-rejected';
      case 'selected':
        return 'status-selected';
      default:
        return 'status-default';
    }
  }
}

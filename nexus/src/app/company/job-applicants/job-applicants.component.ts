import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { CompanyService, JobApplicant } from '../../services/company.service';

@Component({
  selector: 'app-job-applicants',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './job-applicants.component.html',
  styleUrl: './job-applicants.component.scss'
})
export class JobApplicantsComponent implements OnInit {
  jobId = signal<number>(0);
  jobTitle = signal<string>('');
  applicants = signal<JobApplicant[]>([]);
  isLoading = signal(true);
  errorMessage = signal('');
  successMessage = signal('');
  selectedFilter = signal<'all' | 'applied' | 'shortlisted' | 'rejected'>('all');
  viewMode = signal<'table' | 'cards'>('table');

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private companyService: CompanyService
  ) {}

  ngOnInit(): void {
    this.route.params.subscribe(params => {
      this.jobId.set(+params['jobId']);
      this.loadApplicants();
    });
  }

  loadApplicants(): void {
    this.isLoading.set(true);
    this.companyService.getJobApplicants(this.jobId()).subscribe({
      next: (response) => {
        this.applicants.set(response.applicants);
        this.jobTitle.set(response.job_title);
        this.isLoading.set(false);
      },
      error: (error) => {
        console.error('Error loading applicants:', error);
        this.errorMessage.set('Failed to load applicants');
        this.isLoading.set(false);
      }
    });
  }

  updateApplicantStatus(applicantId: number, status: 'shortlisted' | 'rejected'): void {
    this.companyService.updateApplicantStatus(this.jobId(), applicantId, status).subscribe({
      next: () => {
        this.successMessage.set(`Applicant ${status} successfully!`);
        this.loadApplicants(); // Reload to reflect changes
        setTimeout(() => this.successMessage.set(''), 3000);
      },
      error: (error) => {
        console.error('Error updating applicant status:', error);
        this.errorMessage.set('Failed to update applicant status');
        setTimeout(() => this.errorMessage.set(''), 3000);
      }
    });
  }

  downloadResume(resumeUrl: string, studentName: string): void {
    if (!resumeUrl) {
      this.errorMessage.set('Resume not available');
      setTimeout(() => this.errorMessage.set(''), 3000);
      return;
    }
    
    // Create a temporary link to download the resume
    const link = document.createElement('a');
    link.href = resumeUrl;
    link.download = `${studentName}_Resume.pdf`;
    link.target = '_blank';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  }

  viewProfile(studentId: number): void {
    // Navigate to student profile view
    this.router.navigate(['/company/student-profile', studentId]);
  }

  getStatusBadgeClass(status: string): string {
    switch (status) {
      case 'applied':
        return 'status-applied';
      case 'shortlisted':
        return 'status-shortlisted';
      case 'rejected':
        return 'status-rejected';
      default:
        return 'status-default';
    }
  }

  formatCGPA(cgpa: number): string {
    return cgpa ? cgpa.toFixed(2) : 'N/A';
  }

  onBack(): void {
    this.router.navigate(['/company/dashboard']);
  }

  getApplicantsByStatus(status: string): JobApplicant[] {
    return this.applicants().filter(applicant => applicant.status === status);
  }

  getTotalApplicants(): number {
    return this.applicants().length;
  }

  getShortlistedCount(): number {
    return this.getApplicantsByStatus('shortlisted').length;
  }

  getRejectedCount(): number {
    return this.getApplicantsByStatus('rejected').length;
  }

  getPendingCount(): number {
    return this.getApplicantsByStatus('applied').length;
  }

  // New methods for filtering and view mode
  setFilter(filter: 'all' | 'applied' | 'shortlisted' | 'rejected'): void {
    this.selectedFilter.set(filter);
  }

  setViewMode(mode: 'table' | 'cards'): void {
    this.viewMode.set(mode);
  }

  getFilteredApplicants(): JobApplicant[] {
    const filter = this.selectedFilter();
    if (filter === 'all') {
      return this.applicants();
    }
    return this.applicants().filter(applicant => applicant.status === filter);
  }

  trackByApplicantId(index: number, applicant: JobApplicant): number {
    return applicant.id;
  }

  getEmptyStateTitle(): string {
    const filter = this.selectedFilter();
    switch (filter) {
      case 'applied':
        return 'No Pending Applications';
      case 'shortlisted':
        return 'No Shortlisted Candidates';
      case 'rejected':
        return 'No Rejected Applications';
      default:
        return 'No Applications Yet';
    }
  }

  getEmptyStateMessage(): string {
    const filter = this.selectedFilter();
    switch (filter) {
      case 'applied':
        return 'There are no applications pending review at the moment.';
      case 'shortlisted':
        return 'You haven\'t shortlisted any candidates yet.';
      case 'rejected':
        return 'No applications have been rejected.';
      default:
        return 'No students have applied for this position yet.';
    }
  }

  // ATS Methods - Navigate to dedicated page
  startATSProcessing(): void {
    if (this.applicants().length === 0) {
      this.errorMessage.set('No applicants to process');
      setTimeout(() => this.errorMessage.set(''), 3000);
      return;
    }

    this.companyService.startATSProcessing(this.jobId()).subscribe({
      next: (response) => {
        this.successMessage.set('ATS processing completed successfully!');
        // Navigate to dedicated ATS results page
        this.router.navigate(['/company/jobs', this.jobId(), 'ats-results', response.batch_id]);
        setTimeout(() => this.successMessage.set(''), 3000);
      },
      error: (error) => {
        console.error('Error starting ATS processing:', error);
        this.errorMessage.set('Failed to start ATS processing');
        setTimeout(() => this.errorMessage.set(''), 3000);
      }
    });
  }

}
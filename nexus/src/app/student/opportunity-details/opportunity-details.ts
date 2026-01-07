import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ActivatedRoute, Router } from '@angular/router';
import { StudentService, CompanyOpportunity } from '../../services/student.service';

@Component({
  selector: 'app-opportunity-details',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './opportunity-details.html',
  styleUrl: './opportunity-details.scss'
})
export class OpportunityDetailsComponent implements OnInit {
  opportunity = signal<CompanyOpportunity | null>(null);
  isLoading = signal(true);
  isApplying = signal(false);
  errorMessage = signal('');
  successMessage = signal('');
  
  opportunityId: number = 0;

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private studentService: StudentService
  ) {}

  ngOnInit(): void {
    this.route.params.subscribe(params => {
      this.opportunityId = +params['id'];
      if (this.opportunityId) {
        this.loadOpportunityDetails();
      }
    });
  }

  loadOpportunityDetails(): void {
    this.isLoading.set(true);
    this.studentService.getOpportunityDetails(this.opportunityId).subscribe({
      next: (response) => {
        this.opportunity.set(response.opportunity);
        this.isLoading.set(false);
      },
      error: (error) => {
        console.error('Error loading opportunity details:', error);
        this.errorMessage.set('Failed to load opportunity details. Please try again.');
        this.isLoading.set(false);
      }
    });
  }

  applyToOpportunity(): void {
    const opp = this.opportunity();
    if (!opp || opp.eligibility_status !== 'eligible') {
      console.log('❌ [APPLY] Cannot apply - not eligible or no opportunity');
      return;
    }

    console.log('🔵 [APPLY] Starting application process for:', opp.title);
    
    this.isApplying.set(true);
    this.errorMessage.set('');
    this.successMessage.set('');

    this.studentService.applyToOpportunity(opp.id).subscribe({
      next: (response) => {
        console.log('✅ [APPLY] Application successful:', response);
        
        // Update the opportunity status locally
        const updatedOpp = { ...opp, eligibility_status: 'applied' as const, application_status: 'applied' as const };
        this.opportunity.set(updatedOpp);
        
        this.successMessage.set('Application submitted successfully! You will be notified about the next steps.');
        this.isApplying.set(false);
        
        // Scroll to top to show success message
        window.scrollTo({ top: 0, behavior: 'smooth' });
      },
      error: (error) => {
        console.error('❌ [APPLY] Error applying to opportunity:', error);
        console.error('❌ [APPLY] Error details:', {
          status: error.status,
          statusText: error.statusText,
          message: error.message,
          error: error.error
        });
        
        let errorMessage = 'Failed to submit application. Please try again.';
        
        if (error.error && error.error.error) {
          errorMessage = error.error.error;
        } else if (error.status === 401) {
          errorMessage = 'Authentication failed. Please login again.';
        } else if (error.status === 403) {
          errorMessage = 'Access denied. Please check your permissions.';
        } else if (error.status === 404) {
          errorMessage = 'Opportunity not found or no longer available.';
        } else if (error.status === 400) {
          errorMessage = error.error?.error || 'Invalid request. You may have already applied.';
        } else if (error.status === 0) {
          errorMessage = 'Cannot connect to server. Please check your internet connection.';
        }
        
        this.errorMessage.set(errorMessage);
        this.isApplying.set(false);
        
        // Scroll to top to show error message
        window.scrollTo({ top: 0, behavior: 'smooth' });
      }
    });
  }

  getEligibilityBadgeClass(status: string): string {
    switch (status) {
      case 'eligible':
        return 'badge-eligible';
      case 'not_eligible':
        return 'badge-not-eligible';
      case 'applied':
        return 'badge-applied';
      default:
        return 'badge-default';
    }
  }

  getJobTypeLabel(jobType: string): string {
    return jobType === 'internship' ? 'Internship' : 'Full-time';
  }

  formatSalary(amount: number, jobType: string): string {
    if (jobType === 'internship') {
      return `₹${amount.toLocaleString('en-IN')}/month`;
    } else {
      return `₹${amount.toLocaleString('en-IN')} LPA`;
    }
  }

  formatDate(dateString: string): string {
    if (!dateString) return 'N/A';
    return new Date(dateString).toLocaleDateString('en-IN', {
      day: 'numeric',
      month: 'long',
      year: 'numeric'
    });
  }

  isDeadlineNear(deadline: string): boolean {
    if (!deadline) return false;
    const deadlineDate = new Date(deadline);
    const today = new Date();
    const diffTime = deadlineDate.getTime() - today.getTime();
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
    return diffDays <= 3 && diffDays >= 0;
  }

  getDaysRemaining(deadline: string): number {
    if (!deadline) return 0;
    const deadlineDate = new Date(deadline);
    const today = new Date();
    const diffTime = deadlineDate.getTime() - today.getTime();
    return Math.ceil(diffTime / (1000 * 60 * 60 * 24));
  }

  getApplicationStatusText(): string {
    const opp = this.opportunity();
    if (!opp) return '';

    switch (opp.eligibility_status) {
      case 'eligible':
        return 'You are eligible to apply for this position';
      case 'not_eligible':
        return 'You do not meet the eligibility criteria for this position';
      case 'applied':
        return 'You have already applied for this position';
      default:
        return '';
    }
  }

  getEligibilityReasons(): string[] {
    const opp = this.opportunity();
    if (!opp || opp.eligibility_status === 'eligible') return [];

    const reasons: string[] = [];
    
    // This would typically come from the backend, but for now we'll simulate
    if (opp.eligibility_status === 'not_eligible') {
      reasons.push('CGPA requirement not met');
      reasons.push('Department not eligible');
      reasons.push('Missing required skills');
    }

    return reasons;
  }

  goBack(): void {
    this.router.navigate(['/student/opportunities']);
  }

  navigateToCompanyProfile(): void {
    // Navigate to company profile if available
    console.log('Navigate to company profile');
  }

  shareOpportunity(): void {
    if (navigator.share) {
      navigator.share({
        title: `${this.opportunity()?.company_name} - ${this.opportunity()?.title}`,
        text: `Check out this opportunity at ${this.opportunity()?.company_name}`,
        url: window.location.href
      });
    } else {
      // Fallback: copy to clipboard
      navigator.clipboard.writeText(window.location.href);
      this.successMessage.set('Link copied to clipboard!');
    }
  }

  saveOpportunity(): void {
    // Save opportunity to favorites (would be implemented with backend)
    console.log('Save opportunity to favorites');
    this.successMessage.set('Opportunity saved to your favorites!');
  }
}
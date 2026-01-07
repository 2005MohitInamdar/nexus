import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router, RouterModule } from '@angular/router';
import { AuthService, User } from '../../services/auth.service';
import { StudentService, DashboardStats, CompanyOpportunity } from '../../services/student.service';

@Component({
  selector: 'app-student-dashboard',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './student-dashboard.html',
  styleUrl: './student-dashboard.scss',
})
export class StudentDashboard implements OnInit {
  currentUser = signal<User | null>(null);
  dashboardStats = signal<DashboardStats | null>(null);
  opportunities = signal<CompanyOpportunity[]>([]);
  isLoadingStats = signal(true);
  isLoadingOpportunities = signal(true);
  errorMessage = signal('');
  successMessage = signal('');
  activeModule = signal<'opportunities' | 'resume' | 'roadmap' | 'interview' | 'profile'>('opportunities');
  isApplying = signal(false);
  
  // Filter state for opportunities
  opportunityFilter = signal<'all' | 'eligible' | 'applied'>('all');

  constructor(
    private authService: AuthService,
    private studentService: StudentService,
    private router: Router
  ) {}

  ngOnInit(): void {
    // Get current user
    this.authService.currentUser$.subscribe(user => {
      this.currentUser.set(user);
    });

    // Load dashboard data
    this.loadDashboardStats();
    this.loadOpportunities();
  }

  loadDashboardStats(): void {
    this.isLoadingStats.set(true);
    this.studentService.getDashboardStats().subscribe({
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

  loadOpportunities(): void {
    this.isLoadingOpportunities.set(true);
    this.studentService.getOpportunities().subscribe({
      next: (response) => {
        this.opportunities.set(response.opportunities);
        this.isLoadingOpportunities.set(false);
      },
      error: (error) => {
        console.error('Error loading opportunities:', error);
        this.errorMessage.set('Failed to load placement opportunities');
        this.isLoadingOpportunities.set(false);
      }
    });
  }

  onLogout(): void {
    this.authService.logout();
    this.router.navigate(['/']);
  }

  getStudentName(): string {
    return this.currentUser()?.profile?.full_name || 'Student';
  }

  getPRN(): string {
    return this.currentUser()?.profile?.prn || 'PRN';
  }

  setActiveModule(module: 'opportunities' | 'resume' | 'roadmap' | 'interview' | 'profile'): void {
    this.activeModule.set(module);
  }

  navigateToOpportunityDetails(opportunityId: number): void {
    this.router.navigate(['/student/opportunity', opportunityId]);
  }

  navigateToOpportunities(): void {
    this.router.navigate(['/student/opportunities']);
  }

  navigateToResume(): void {
    this.router.navigate(['/student/resume']);
  }

  navigateToRoadmap(): void {
    this.router.navigate(['/student/roadmap']);
  }

  navigateToInterview(): void {
    this.router.navigate(['/student/interview']);
  }

  navigateToProfile(): void {
    this.router.navigate(['/student/profile']);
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

  formatDate(dateString: string): string {
    if (!dateString) return 'N/A';
    return new Date(dateString).toLocaleDateString();
  }

  isDeadlineNear(deadline: string): boolean {
    if (!deadline) return false;
    const deadlineDate = new Date(deadline);
    const today = new Date();
    const diffTime = deadlineDate.getTime() - today.getTime();
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
    return diffDays <= 3 && diffDays >= 0;
  }

  getEligibleOpportunities(): CompanyOpportunity[] {
    return this.opportunities().filter(opp => opp.eligibility_status === 'eligible');
  }

  getAppliedOpportunities(): CompanyOpportunity[] {
    return this.opportunities().filter(opp => opp.eligibility_status === 'applied');
  }

  // Filter management methods
  setOpportunityFilter(filter: 'all' | 'eligible' | 'applied'): void {
    this.opportunityFilter.set(filter);
  }

  getFilteredOpportunities(): CompanyOpportunity[] {
    const allOpportunities = this.opportunities();
    const filter = this.opportunityFilter();
    
    switch (filter) {
      case 'eligible':
        return allOpportunities.filter(opp => opp.eligibility_status === 'eligible');
      case 'applied':
        return allOpportunities.filter(opp => opp.eligibility_status === 'applied');
      case 'all':
      default:
        return allOpportunities;
    }
  }

  getOpportunityCountByFilter(filter: 'all' | 'eligible' | 'applied'): number {
    const allOpportunities = this.opportunities();
    
    switch (filter) {
      case 'eligible':
        return allOpportunities.filter(opp => opp.eligibility_status === 'eligible').length;
      case 'applied':
        return allOpportunities.filter(opp => opp.eligibility_status === 'applied').length;
      case 'all':
      default:
        return allOpportunities.length;
    }
  }

  applyToOpportunity(opportunity: CompanyOpportunity): void {
    if (opportunity.eligibility_status !== 'eligible') {
      console.log('❌ [APPLY] Not eligible to apply:', opportunity.eligibility_status);
      return;
    }

    console.log('🔵 [APPLY] Applying to opportunity:', opportunity.id, opportunity.title);
    
    this.isApplying.set(true);
    this.errorMessage.set('');
    this.successMessage.set('');
    
    this.studentService.applyToOpportunity(opportunity.id).subscribe({
      next: (response) => {
        console.log('✅ [APPLY] Application successful:', response);
        
        // Update the opportunity status locally
        const updatedOpportunities = this.opportunities().map(opp => 
          opp.id === opportunity.id 
            ? { ...opp, eligibility_status: 'applied' as const, application_status: 'applied' as const }
            : opp
        );
        this.opportunities.set(updatedOpportunities);
        
        // Reload dashboard stats to reflect the new application
        this.loadDashboardStats();
        
        this.isApplying.set(false);
        
        // Show success message
        this.successMessage.set(`🎉 Successfully applied to ${opportunity.title} at ${opportunity.company_name}!`);
        
        // Clear success message after 5 seconds
        setTimeout(() => {
          this.successMessage.set('');
        }, 5000);
        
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
}

import { Component, OnInit, signal, computed } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { FormsModule } from '@angular/forms';
import { StudentService, CompanyOpportunity } from '../../services/student.service';

@Component({
  selector: 'app-placement-opportunities',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './placement-opportunities.html',
  styleUrl: './placement-opportunities.scss'
})
export class PlacementOpportunities implements OnInit {
  opportunities = signal<CompanyOpportunity[]>([]);
  isLoading = signal(true);
  errorMessage = signal('');
  
  // Filters
  selectedFilter = signal<'all' | 'eligible' | 'applied' | 'not_eligible'>('all');
  searchQuery = signal('');
  selectedJobType = signal<'all' | 'internship' | 'full-time'>('all');
  selectedLocation = signal('');
  sortBy = signal<'deadline' | 'ctc' | 'company' | 'created'>('deadline');
  sortOrder = signal<'asc' | 'desc'>('asc');

  // Computed filtered opportunities
  filteredOpportunities = computed(() => {
    let filtered = this.opportunities();

    // Filter by status
    if (this.selectedFilter() !== 'all') {
      filtered = filtered.filter(opp => opp.eligibility_status === this.selectedFilter());
    }

    // Filter by search query
    if (this.searchQuery()) {
      const query = this.searchQuery().toLowerCase();
      filtered = filtered.filter(opp => 
        opp.company_name.toLowerCase().includes(query) ||
        opp.title.toLowerCase().includes(query) ||
        opp.location.toLowerCase().includes(query) ||
        opp.required_skills.some(skill => skill.toLowerCase().includes(query))
      );
    }

    // Filter by job type
    if (this.selectedJobType() !== 'all') {
      filtered = filtered.filter(opp => opp.job_type === this.selectedJobType());
    }

    // Filter by location
    if (this.selectedLocation()) {
      filtered = filtered.filter(opp => 
        opp.location.toLowerCase().includes(this.selectedLocation().toLowerCase())
      );
    }

    // Sort
    filtered.sort((a, b) => {
      let comparison = 0;
      switch (this.sortBy()) {
        case 'deadline':
          comparison = new Date(a.deadline).getTime() - new Date(b.deadline).getTime();
          break;
        case 'ctc':
          comparison = a.ctc_stipend - b.ctc_stipend;
          break;
        case 'company':
          comparison = a.company_name.localeCompare(b.company_name);
          break;
        case 'created':
          comparison = new Date(a.created_at).getTime() - new Date(b.created_at).getTime();
          break;
      }
      return this.sortOrder() === 'asc' ? comparison : -comparison;
    });

    return filtered;
  });

  // Statistics
  stats = computed(() => {
    const opps = this.opportunities();
    return {
      total: opps.length,
      eligible: opps.filter(o => o.eligibility_status === 'eligible').length,
      applied: opps.filter(o => o.eligibility_status === 'applied').length,
      not_eligible: opps.filter(o => o.eligibility_status === 'not_eligible').length
    };
  });

  constructor(
    private studentService: StudentService,
    private router: Router
  ) {}

  ngOnInit(): void {
    this.loadOpportunities();
  }

  loadOpportunities(): void {
    this.isLoading.set(true);
    this.errorMessage.set('');
    
    this.studentService.getOpportunities().subscribe({
      next: (response) => {
        this.opportunities.set(response.opportunities);
        this.isLoading.set(false);
      },
      error: (error) => {
        console.error('Error loading opportunities:', error);
        this.errorMessage.set('Failed to load placement opportunities. Please try again.');
        this.isLoading.set(false);
      }
    });
  }

  setFilter(filter: 'all' | 'eligible' | 'applied' | 'not_eligible'): void {
    this.selectedFilter.set(filter);
  }

  onSearchChange(event: Event): void {
    const target = event.target as HTMLInputElement;
    this.searchQuery.set(target.value);
  }

  onJobTypeChange(event: Event): void {
    const target = event.target as HTMLSelectElement;
    this.selectedJobType.set(target.value as 'all' | 'internship' | 'full-time');
  }

  onLocationChange(event: Event): void {
    const target = event.target as HTMLInputElement;
    this.selectedLocation.set(target.value);
  }

  onSortChange(event: Event): void {
    const target = event.target as HTMLSelectElement;
    this.sortBy.set(target.value as 'deadline' | 'ctc' | 'company' | 'created');
  }

  toggleSortOrder(): void {
    this.sortOrder.set(this.sortOrder() === 'asc' ? 'desc' : 'asc');
  }

  clearFilters(): void {
    this.selectedFilter.set('all');
    this.searchQuery.set('');
    this.selectedJobType.set('all');
    this.selectedLocation.set('');
    this.sortBy.set('deadline');
    this.sortOrder.set('asc');
  }

  viewOpportunityDetails(opportunityId: number): void {
    this.router.navigate(['/student/opportunity', opportunityId]);
  }

  applyToOpportunity(opportunity: CompanyOpportunity): void {
    if (opportunity.eligibility_status !== 'eligible') {
      console.log('❌ [APPLY] Not eligible to apply:', opportunity.eligibility_status);
      return;
    }

    console.log('🔵 [APPLY] Applying to opportunity:', opportunity.id, opportunity.title);
    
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
        
        // Clear any previous error messages
        this.errorMessage.set('');
        
        // Show success message (you can implement a toast service)
        console.log('🎉 Application submitted successfully for:', opportunity.title);
        
        // You could add a success toast here
        // this.toastService.success('Application submitted successfully!');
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

  formatDate(dateString: string): string {
    if (!dateString) return 'N/A';
    return new Date(dateString).toLocaleDateString('en-IN', {
      day: 'numeric',
      month: 'short',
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

  formatSalary(amount: number, jobType: string): string {
    if (jobType === 'internship') {
      return `₹${amount.toLocaleString('en-IN')}/month`;
    } else {
      return `₹${amount.toLocaleString('en-IN')} LPA`;
    }
  }

  getUniqueLocations(): string[] {
    const locations = this.opportunities().map(opp => opp.location);
    return [...new Set(locations)].sort();
  }
}
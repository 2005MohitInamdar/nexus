import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, FormGroup, Validators, ReactiveFormsModule, FormArray } from '@angular/forms';
import { Router, RouterModule, ActivatedRoute } from '@angular/router';
import { CompanyService } from '../../services/company.service';
import { AuthService } from '../../services/auth.service';

@Component({
  selector: 'app-job-create',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterModule],
  templateUrl: './job-create.component.html',
  styleUrl: './job-create.component.scss'
})
export class JobCreateComponent implements OnInit {
  jobForm!: FormGroup;
  isSubmitting = signal(false);
  errorMessage = signal('');
  successMessage = signal('');
  isEditMode = signal(false);
  jobId = signal<number | null>(null);
  isLoading = signal(false);

  departments = [
    'Computer Science',
    'Information Technology',
    'Electronics & Communication',
    'Mechanical Engineering',
    'Civil Engineering',
    'Electrical Engineering',
    'Chemical Engineering',
    'Biotechnology',
    'MBA',
    'MCA'
  ];

  selectionRounds = [
    'Online Test',
    'Technical Interview',
    'HR Interview',
    'Group Discussion',
    'Presentation',
    'Case Study'
  ];

  constructor(
    private fb: FormBuilder,
    private companyService: CompanyService,
    private router: Router,
    private route: ActivatedRoute,
    private authService: AuthService
  ) {}

  ngOnInit(): void {
    this.initializeForm();
    this.loadCompanyName();
    
    // Check if we're in edit mode
    this.route.params.subscribe(params => {
      if (params['jobId']) {
        this.isEditMode.set(true);
        this.jobId.set(+params['jobId']);
        this.loadJobDetails(+params['jobId']);
      }
    });
  }

  initializeForm(): void {
    this.jobForm = this.fb.group({
      company_name: [''], // Display only, not sent to backend
      title: ['', [Validators.required, Validators.minLength(3)]],
      description: ['', [Validators.required, Validators.minLength(50)]],
      location: ['', Validators.required],
      job_type: ['internship', Validators.required],
      ctc_stipend: ['', [Validators.required, Validators.min(0)]],
      eligible_departments: this.fb.array([], Validators.required),
      minimum_cgpa: ['', [Validators.required, Validators.min(0), Validators.max(10)]],
      passing_year: ['', [Validators.required, Validators.min(2024)]],
      required_skills: [''],
      backlogs_allowed: [false],
      selection_rounds: this.fb.array([]),
      deadline: ['', Validators.required]
    });
  }

  get eligibleDepartments(): FormArray {
    return this.jobForm.get('eligible_departments') as FormArray;
  }

  get selectionRoundsArray(): FormArray {
    return this.jobForm.get('selection_rounds') as FormArray;
  }

  onDepartmentChange(department: string, event: any): void {
    if (event.target.checked) {
      this.eligibleDepartments.push(this.fb.control(department));
    } else {
      const index = this.eligibleDepartments.controls.findIndex(x => x.value === department);
      this.eligibleDepartments.removeAt(index);
    }
  }

  onSelectionRoundChange(round: string, event: any): void {
    if (event.target.checked) {
      this.selectionRoundsArray.push(this.fb.control(round));
    } else {
      const index = this.selectionRoundsArray.controls.findIndex(x => x.value === round);
      this.selectionRoundsArray.removeAt(index);
    }
  }

  isDepartmentSelected(department: string): boolean {
    return this.eligibleDepartments.controls.some(control => control.value === department);
  }

  isSelectionRoundSelected(round: string): boolean {
    return this.selectionRoundsArray.controls.some(control => control.value === round);
  }

  onSubmit(isDraft: boolean = false): void {
    if (this.jobForm.invalid && !isDraft) {
      this.markFormGroupTouched();
      return;
    }

    this.isSubmitting.set(true);
    this.errorMessage.set('');
    this.successMessage.set('');

    const formData = {
      ...this.jobForm.value,
      status: isDraft ? 'draft' : 'active',
      required_skills: this.jobForm.value.required_skills 
        ? this.jobForm.value.required_skills.split(',').map((skill: string) => skill.trim()).filter((skill: string) => skill)
        : []
    };
    
    // Remove company_name from form data since backend doesn't need it
    delete formData.company_name;

    // Choose create or update based on mode
    const apiCall = this.isEditMode() 
      ? this.companyService.updateJob(this.jobId()!, formData)
      : this.companyService.createJob(formData);

    apiCall.subscribe({
      next: (response) => {
        const action = this.isEditMode() ? 'updated' : 'created';
        this.successMessage.set(isDraft ? `Job saved as draft successfully!` : `Job ${action} successfully!`);
        this.isSubmitting.set(false);
        setTimeout(() => {
          this.router.navigate(['/company/dashboard']);
        }, 2000);
      },
      error: (error) => {
        console.error(`Error ${this.isEditMode() ? 'updating' : 'creating'} job:`, error);
        this.errorMessage.set(`Failed to ${this.isEditMode() ? 'update' : 'create'} job posting. Please try again.`);
        this.isSubmitting.set(false);
      }
    });
  }

  private markFormGroupTouched(): void {
    Object.keys(this.jobForm.controls).forEach(key => {
      const control = this.jobForm.get(key);
      control?.markAsTouched();
    });
  }

  getFieldError(fieldName: string): string {
    const field = this.jobForm.get(fieldName);
    if (field?.errors && field.touched) {
      if (field.errors['required']) return `${fieldName} is required`;
      if (field.errors['minlength']) return `${fieldName} is too short`;
      if (field.errors['min']) return `${fieldName} must be greater than ${field.errors['min'].min}`;
      if (field.errors['max']) return `${fieldName} must be less than ${field.errors['max'].max}`;
    }
    return '';
  }

  loadJobDetails(jobId: number): void {
    this.isLoading.set(true);
    this.companyService.getJobDetails(jobId).subscribe({
      next: (response) => {
        this.populateForm(response.job);
        this.isLoading.set(false);
      },
      error: (error) => {
        console.error('Error loading job details:', error);
        this.errorMessage.set('Failed to load job details');
        this.isLoading.set(false);
      }
    });
  }

  loadCompanyName(): void {
    // Get company name from company profile API
    this.companyService.getProfile().subscribe({
      next: (response) => {
        if (response.profile?.company_name) {
          this.jobForm.patchValue({
            company_name: response.profile.company_name
          });
        }
      },
      error: (error) => {
        console.error('Error loading company profile:', error);
        // Fallback to current user data if available
        this.authService.currentUser$.subscribe(user => {
          if (user?.profile?.company_name) {
            this.jobForm.patchValue({
              company_name: user.profile.company_name
            });
          }
        });
      }
    });
  }

  populateForm(job: any): void {
    // Populate basic form fields
    this.jobForm.patchValue({
      company_name: job.company_name || '',
      title: job.title || '',
      description: job.description || '',
      location: job.location || '',
      job_type: job.job_type || 'internship',
      ctc_stipend: job.ctc_stipend || '',
      minimum_cgpa: job.minimum_cgpa || '',
      passing_year: job.passing_year || '',
      required_skills: job.required_skills ? job.required_skills.join(', ') : '',
      backlogs_allowed: job.backlogs_allowed || false,
      deadline: job.deadline || ''
    });

    // Populate eligible departments
    const departmentsArray = this.eligibleDepartments;
    departmentsArray.clear();
    if (job.eligible_departments && job.eligible_departments.length > 0) {
      job.eligible_departments.forEach((dept: string) => {
        departmentsArray.push(this.fb.control(dept));
      });
    }

    // Populate selection rounds
    const roundsArray = this.selectionRoundsArray;
    roundsArray.clear();
    if (job.selection_rounds && job.selection_rounds.length > 0) {
      job.selection_rounds.forEach((round: string) => {
        roundsArray.push(this.fb.control(round));
      });
    }
  }

  onCancel(): void {
    this.router.navigate(['/company/dashboard']);
  }
}
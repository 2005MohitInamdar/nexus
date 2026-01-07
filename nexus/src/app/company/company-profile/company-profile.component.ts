import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, FormGroup, Validators, ReactiveFormsModule } from '@angular/forms';
import { Router, RouterModule } from '@angular/router';
import { CompanyService, CompanyProfile } from '../../services/company.service';

@Component({
  selector: 'app-company-profile',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterModule],
  templateUrl: './company-profile.component.html',
  styleUrl: './company-profile.component.scss'
})
export class CompanyProfileComponent implements OnInit {
  profileForm!: FormGroup;
  isLoading = signal(true);
  isSubmitting = signal(false);
  errorMessage = signal('');
  successMessage = signal('');
  currentProfile = signal<CompanyProfile | null>(null);
  currentYear = new Date().getFullYear();

  constructor(
    private fb: FormBuilder,
    private companyService: CompanyService,
    private router: Router
  ) {}

  ngOnInit(): void {
    this.initializeForm();
    this.loadProfile();
  }

  initializeForm(): void {
    this.profileForm = this.fb.group({
      company_name: ['', [Validators.required, Validators.minLength(2)]],
      industry: ['', Validators.required],
      description: ['', [Validators.required, Validators.minLength(50)]],
      contact_person_name: ['', [Validators.required, Validators.minLength(2)]],
      contact_email: ['', [Validators.required, Validators.email]],
      phone: ['', [Validators.required, Validators.pattern(/^[0-9]{10}$/)]],
      website: ['', [Validators.pattern(/^https?:\/\/.+/)]],
      address: ['', Validators.required],
      city: ['', Validators.required],
      state: ['', Validators.required],
      pincode: ['', [Validators.required, Validators.pattern(/^[0-9]{6}$/)]],
      established_year: ['', [Validators.min(1800), Validators.max(this.currentYear)]],
      employee_count: ['', Validators.min(1)]
    });
  }

  loadProfile(): void {
    this.isLoading.set(true);
    this.companyService.getProfile().subscribe({
      next: (response) => {
        this.currentProfile.set(response.profile);
        this.populateForm(response.profile);
        this.isLoading.set(false);
      },
      error: (error) => {
        console.error('Error loading profile:', error);
        this.errorMessage.set('Failed to load company profile');
        this.isLoading.set(false);
      }
    });
  }

  populateForm(profile: CompanyProfile): void {
    this.profileForm.patchValue({
      company_name: profile.company_name || '',
      industry: profile.industry || '',
      description: profile.description || '',
      contact_person_name: profile.contact_person_name || '',
      contact_email: profile.contact_email || '',
      phone: profile.phone || '',
      website: profile.website || '',
      address: profile.address || '',
      city: profile.city || '',
      state: profile.state || '',
      pincode: profile.pincode || '',
      established_year: profile.established_year || '',
      employee_count: profile.employee_count || ''
    });
  }

  onSubmit(): void {
    if (this.profileForm.invalid) {
      this.markFormGroupTouched();
      return;
    }

    this.isSubmitting.set(true);
    this.errorMessage.set('');
    this.successMessage.set('');

    const formData = this.profileForm.value;

    this.companyService.updateProfile(formData).subscribe({
      next: (response) => {
        this.successMessage.set('Profile updated successfully!');
        this.currentProfile.set(response.profile);
        this.isSubmitting.set(false);
      },
      error: (error) => {
        console.error('Error updating profile:', error);
        this.errorMessage.set('Failed to update profile. Please try again.');
        this.isSubmitting.set(false);
      }
    });
  }

  onLogoUpload(event: any): void {
    const file = event.target.files[0];
    if (file) {
      // Handle logo upload logic here
      // For now, just show a message
      this.successMessage.set('Logo upload feature will be implemented soon!');
      setTimeout(() => this.successMessage.set(''), 3000);
    }
  }

  private markFormGroupTouched(): void {
    Object.keys(this.profileForm.controls).forEach(key => {
      const control = this.profileForm.get(key);
      control?.markAsTouched();
    });
  }

  getFieldError(fieldName: string): string {
    const field = this.profileForm.get(fieldName);
    if (field?.errors && field.touched) {
      if (field.errors['required']) return `${this.getFieldLabel(fieldName)} is required`;
      if (field.errors['minlength']) return `${this.getFieldLabel(fieldName)} is too short`;
      if (field.errors['email']) return 'Please enter a valid email address';
      if (field.errors['pattern']) {
        if (fieldName === 'phone') return 'Please enter a valid 10-digit phone number';
        if (fieldName === 'pincode') return 'Please enter a valid 6-digit pincode';
        if (fieldName === 'website') return 'Please enter a valid website URL (starting with http:// or https://)';
      }
      if (field.errors['min']) return `${this.getFieldLabel(fieldName)} must be greater than ${field.errors['min'].min}`;
      if (field.errors['max']) return `${this.getFieldLabel(fieldName)} must be less than ${field.errors['max'].max}`;
    }
    return '';
  }

  private getFieldLabel(fieldName: string): string {
    const labels: { [key: string]: string } = {
      company_name: 'Company Name',
      industry: 'Industry',
      description: 'Description',
      contact_person_name: 'Contact Person Name',
      contact_email: 'Contact Email',
      phone: 'Phone Number',
      website: 'Website',
      address: 'Address',
      city: 'City',
      state: 'State',
      pincode: 'Pincode',
      established_year: 'Established Year',
      employee_count: 'Employee Count'
    };
    return labels[fieldName] || fieldName;
  }

  onCancel(): void {
    this.router.navigate(['/company/dashboard']);
  }
}
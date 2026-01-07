import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule, ReactiveFormsModule, FormBuilder, FormGroup, FormArray, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { StudentService, StudentProfile } from '../../services/student.service';

@Component({
  selector: 'app-student-profile',
  standalone: true,
  imports: [CommonModule, FormsModule, ReactiveFormsModule],
  templateUrl: './student-profile.html',
  styleUrl: './student-profile.scss'
})
export class StudentProfileComponent implements OnInit {
  profile = signal<StudentProfile | null>(null);
  isLoading = signal(true);
  isSaving = signal(false);
  errorMessage = signal('');
  successMessage = signal('');
  
  // Form and UI state
  profileForm: FormGroup;
  activeTab = signal<'basic' | 'academic' | 'skills' | 'progress'>('basic');
  isEditing = signal(false);

  constructor(
    private fb: FormBuilder,
    private studentService: StudentService,
    private router: Router
  ) {
    this.profileForm = this.createProfileForm();
  }

  ngOnInit(): void {
    this.loadProfile();
  }

  createProfileForm(): FormGroup {
    return this.fb.group({
      full_name: ['', [Validators.required, Validators.minLength(2)]],
      email: ['', [Validators.required, Validators.email]],
      phone: ['', [Validators.required, Validators.pattern(/^[0-9+\-\s()]{10,15}$/)]],
      date_of_birth: [''],
      address: [''],
      department: ['', Validators.required],
      year: ['', Validators.required],
      semester: ['', Validators.required],
      cgpa: ['', [Validators.required, Validators.min(0), Validators.max(10)]],
      passing_year: ['', [Validators.required, Validators.min(2020), Validators.max(2035)]],
      skills: this.fb.array([])
    });
  }

  get skillsArray(): FormArray {
    return this.profileForm.get('skills') as FormArray;
  }

  loadProfile(): void {
    console.log('🔵 [PROFILE-LOAD] Starting profile load...');
    this.isLoading.set(true);
    this.studentService.getProfile().subscribe({
      next: (response) => {
        console.log('✅ [PROFILE-LOAD] Profile loaded successfully:', response);
        this.profile.set(response.profile);
        this.populateForm(response.profile);
        this.isLoading.set(false);
      },
      error: (error) => {
        console.error('❌ [PROFILE-LOAD] Error loading profile:', error);
        this.errorMessage.set('Failed to load profile. Please try again.');
        this.isLoading.set(false);
      }
    });
  }

  populateForm(profile: StudentProfile): void {
    console.log('🔵 [PROFILE-FORM] Populating form with profile data:', profile);
    
    // Clear existing skills
    while (this.skillsArray.length !== 0) {
      this.skillsArray.removeAt(0);
    }

    // Populate basic form fields
    const formData = {
      full_name: profile.full_name || '',
      email: profile.email || '',
      phone: profile.phone || '',
      date_of_birth: profile.date_of_birth ? profile.date_of_birth.split('T')[0] : '', // Convert to YYYY-MM-DD format
      address: profile.address || '',
      department: profile.department || '',
      year: profile.year || '',
      semester: profile.semester || '',
      cgpa: profile.cgpa || null,
      passing_year: profile.passing_year || new Date().getFullYear() + 1
    };
    
    console.log('🔵 [PROFILE-FORM] Form data to populate:', formData);
    this.profileForm.patchValue(formData);

    // Populate skills array
    if (profile.skills && Array.isArray(profile.skills)) {
      console.log('🔵 [PROFILE-FORM] Adding skills:', profile.skills);
      profile.skills.forEach(skill => {
        if (skill && skill.trim()) {
          this.skillsArray.push(this.fb.control(skill.trim(), Validators.required));
        }
      });
    }
    
    console.log('✅ [PROFILE-FORM] Form populated successfully');
  }

  addSkill(): void {
    this.skillsArray.push(this.fb.control('', Validators.required));
  }

  removeSkill(index: number): void {
    this.skillsArray.removeAt(index);
  }

  setActiveTab(tab: 'basic' | 'academic' | 'skills' | 'progress'): void {
    this.activeTab.set(tab);
  }

  toggleEdit(): void {
    console.log('🔵 [PROFILE-EDIT] Toggle edit clicked. Current state:', this.isEditing());
    
    if (this.isEditing()) {
      // Cancel editing - reload form with original data
      const profile = this.profile();
      if (profile) {
        console.log('🔵 [PROFILE-EDIT] Reloading form with original data');
        this.populateForm(profile);
      }
    }
    
    const newEditingState = !this.isEditing();
    this.isEditing.set(newEditingState);
    console.log('✅ [PROFILE-EDIT] Edit state changed to:', newEditingState);
    
    this.errorMessage.set('');
    this.successMessage.set('');
  }

  // Debug method to force enable editing
  forceEnableEditing(): void {
    console.log('🔧 [DEBUG] Force enabling edit mode');
    
    // Force set editing state
    this.isEditing.set(true);
    
    // Enable the form if it's disabled
    if (this.profileForm.disabled) {
      console.log('🔧 [DEBUG] Form was disabled, enabling it');
      this.profileForm.enable();
    }
    
    // Clear any error messages
    this.errorMessage.set('');
    this.successMessage.set('');
    
    // Log current state
    console.log('🔧 [DEBUG] Edit state:', this.isEditing());
    console.log('🔧 [DEBUG] Form status:', this.profileForm.status);
    console.log('🔧 [DEBUG] Form disabled:', this.profileForm.disabled);
    
    // Show success message
    this.successMessage.set('🔧 Debug: Edit mode force enabled! You can now edit all fields.');
    
    // Clear success message after 3 seconds
    setTimeout(() => {
      this.successMessage.set('');
    }, 3000);
  }

  saveProfile(): void {
    if (this.profileForm.invalid) {
      this.errorMessage.set('Please fill in all required fields correctly.');
      this.markFormGroupTouched(this.profileForm);
      return;
    }

    this.isSaving.set(true);
    this.errorMessage.set('');

    const formData = { ...this.profileForm.value };
    
    // Clean up the data before sending
    if (formData.skills && Array.isArray(formData.skills)) {
      // Filter out empty skills
      formData.skills = formData.skills.filter((skill: string) => skill && skill.trim());
    }
    
    // Convert empty strings to null for optional fields
    if (!formData.date_of_birth) formData.date_of_birth = null;
    if (!formData.address) formData.address = null;
    
    // Ensure numeric fields are properly typed
    if (formData.cgpa) formData.cgpa = parseFloat(formData.cgpa);
    if (formData.passing_year) formData.passing_year = parseInt(formData.passing_year);

    console.log('🔵 [PROFILE-SAVE] Sending data:', formData);

    this.studentService.updateProfile(formData).subscribe({
      next: (response) => {
        console.log('✅ [PROFILE-SAVE] Update successful:', response);
        this.profile.set(response.profile);
        this.isEditing.set(false);
        this.isSaving.set(false);
        this.successMessage.set('Profile updated successfully!');
        
        // Clear success message after 5 seconds
        setTimeout(() => {
          this.successMessage.set('');
        }, 5000);
      },
      error: (error) => {
        console.error('❌ [PROFILE-SAVE] Update failed:', error);
        this.errorMessage.set(error.error?.message || 'Failed to update profile. Please try again.');
        this.isSaving.set(false);
      }
    });
  }

  markFormGroupTouched(formGroup: FormGroup): void {
    Object.keys(formGroup.controls).forEach(key => {
      const control = formGroup.get(key);
      control?.markAsTouched();

      if (control instanceof FormGroup) {
        this.markFormGroupTouched(control);
      } else if (control instanceof FormArray) {
        control.controls.forEach(arrayControl => {
          arrayControl.markAsTouched();
        });
      }
    });
  }

  isFieldInvalid(fieldName: string): boolean {
    const field = this.profileForm.get(fieldName);
    return !!(field && field.invalid && (field.dirty || field.touched));
  }

  getFieldError(fieldName: string): string {
    const field = this.profileForm.get(fieldName);
    if (field?.errors) {
      if (field.errors['required']) return `${fieldName.replace('_', ' ')} is required`;
      if (field.errors['email']) return 'Please enter a valid email';
      if (field.errors['pattern']) return 'Please enter a valid format';
      if (field.errors['minlength']) return `${fieldName.replace('_', ' ')} is too short`;
      if (field.errors['min']) return 'Value is too low';
      if (field.errors['max']) return 'Value is too high';
    }
    return '';
  }

  getProfileCompletenessItems(): Array<{label: string, completed: boolean, description: string}> {
    const profile = this.profile();
    if (!profile) return [];

    // Helper function to check if a field has a meaningful value
    const hasValue = (value: any): boolean => {
      if (value === null || value === undefined) return false;
      if (typeof value === 'string') return value.trim() !== '';
      if (Array.isArray(value)) return value.length > 0;
      return !!value;
    };

    // Check individual fields for personal details
    const hasDateOfBirth = hasValue(profile.date_of_birth);
    const hasAddress = hasValue(profile.address);

    // Match backend logic exactly
    // Required fields (70% weight): full_name, phone, department, year, semester, cgpa, passing_year
    // Optional fields (30% weight): date_of_birth, address, skills, resume_url

    return [
      {
        label: 'Required: Basic Information',
        completed: hasValue(profile.full_name) && hasValue(profile.phone),
        description: 'Full name and phone number (required)'
      },
      {
        label: 'Required: Academic Details',
        completed: hasValue(profile.department) && hasValue(profile.year) && 
                  hasValue(profile.semester) && hasValue(profile.cgpa) && 
                  hasValue(profile.passing_year),
        description: 'Department, year, semester, CGPA, and passing year (required)'
      },
      {
        label: 'Optional: Personal Details',
        completed: hasDateOfBirth && hasAddress,
        description: `Date of birth ${hasDateOfBirth ? '✓' : '✗'} and address ${hasAddress ? '✓' : '✗'} (optional)`
      },
      {
        label: 'Optional: Skills',
        completed: hasValue(profile.skills),
        description: 'Technical skills (optional)'
      },
      {
        label: 'Optional: Resume',
        completed: hasValue(profile.resume_url),
        description: 'Upload and verify your resume (optional)'
      }
    ];
  }

  getCompletedItemsCount(): number {
    return this.getProfileCompletenessItems().filter(item => item.completed).length;
  }

  getTotalItemsCount(): number {
    return this.getProfileCompletenessItems().length;
  }

  // Calculate profile completeness using the same logic as backend
  calculateProfileCompleteness(): number {
    const profile = this.profile();
    if (!profile) return 0;

    // Helper function to check if a field has a meaningful value (same as backend logic)
    const hasValue = (value: any): boolean => {
      if (value === null || value === undefined) return false;
      if (typeof value === 'string') return value.trim() !== '';
      if (Array.isArray(value)) return value.length > 0;
      return !!value;
    };

    // Match backend logic exactly
    const requiredFields = ['full_name', 'phone', 'department', 'year', 'semester', 'cgpa', 'passing_year'];
    const optionalFields = ['date_of_birth', 'address', 'skills', 'resume_url'];
    
    // Count required fields (must have all)
    const requiredCompleted = requiredFields.filter(field => {
      const value = profile[field as keyof StudentProfile];
      return hasValue(value);
    }).length;
    
    const requiredWeight = 70; // 70% weight for required fields
    
    // Count optional fields (nice to have)
    const optionalCompleted = optionalFields.filter(field => {
      const value = profile[field as keyof StudentProfile];
      return hasValue(value);
    }).length;
    
    const optionalWeight = 30; // 30% weight for optional fields
    
    // Calculate weighted completeness
    const requiredScore = (requiredCompleted / requiredFields.length) * requiredWeight;
    const optionalScore = (optionalCompleted / optionalFields.length) * optionalWeight;
    
    return Math.round(requiredScore + optionalScore);
  }

  getEligibilityStatus(): {eligible: boolean, reasons: string[]} {
    const profile = this.profile();
    if (!profile) return {eligible: false, reasons: ['Profile not loaded']};

    // Helper function to check if a field has a meaningful value
    const hasValue = (value: any): boolean => {
      if (value === null || value === undefined) return false;
      if (typeof value === 'string') return value.trim() !== '';
      if (Array.isArray(value)) return value.length > 0;
      return !!value;
    };

    const reasons: string[] = [];
    
    // Check CGPA requirement
    if (!hasValue(profile.cgpa) || profile.cgpa < 6.0) {
      reasons.push('CGPA below minimum requirement (6.0)');
    }
    
    // Check required fields completion (matching backend logic)
    const requiredFields = ['full_name', 'phone', 'department', 'year', 'semester', 'cgpa', 'passing_year'];
    const missingRequired = requiredFields.filter(field => !hasValue(profile[field as keyof StudentProfile]));
    
    if (missingRequired.length > 0) {
      reasons.push(`Missing required information: ${missingRequired.join(', ')}`);
    }
    
    // Check if profile completeness is reasonable (at least 70% for required fields)
    if (profile.profile_completeness < 70) {
      reasons.push('Profile completeness below 70% (required fields incomplete)');
    }

    return {
      eligible: reasons.length === 0,
      reasons
    };
  }

  navigateToResume(): void {
    this.router.navigate(['/student/resume']);
  }

  goBack(): void {
    this.router.navigate(['/student/dashboard']);
  }

  formatDate(dateString: string): string {
    if (!dateString) return 'Not provided';
    return new Date(dateString).toLocaleDateString('en-IN');
  }

  getDepartmentOptions(): string[] {
    return [
      'Computer Science',
      'Information Technology',
      'Electronics & Communication',
      'Electrical Engineering',
      'Mechanical Engineering',
      'Civil Engineering',
      'Chemical Engineering',
      'Biotechnology',
      'Aerospace Engineering',
      'Other'
    ];
  }

  getYearOptions(): string[] {
    return ['1', '2', '3', '4'];
  }

  getSemesterOptions(): string[] {
    return ['1', '2', '3', '4', '5', '6', '7', '8'];
  }

  getYearLabel(year: string): string {
    const yearLabels: { [key: string]: string } = {
      '1': '1st Year',
      '2': '2nd Year', 
      '3': '3rd Year',
      '4': '4th Year'
    };
    return yearLabels[year] || year;
  }

  getSemesterLabel(semester: string): string {
    const semesterLabels: { [key: string]: string } = {
      '1': '1st Semester',
      '2': '2nd Semester',
      '3': '3rd Semester', 
      '4': '4th Semester',
      '5': '5th Semester',
      '6': '6th Semester',
      '7': '7th Semester',
      '8': '8th Semester'
    };
    return semesterLabels[semester] || semester;
  }

  getPassingYearOptions(): number[] {
    const currentYear = new Date().getFullYear();
    const years: number[] = [];
    for (let i = currentYear; i <= currentYear + 6; i++) {
      years.push(i);
    }
    return years;
  }

  getPopularSkills(): string[] {
    return [
      'JavaScript', 'Python', 'Java', 'C++', 'React', 'Angular', 'Node.js', 'Express.js',
      'MongoDB', 'MySQL', 'PostgreSQL', 'Git', 'Docker', 'AWS', 'Azure', 'HTML/CSS',
      'TypeScript', 'Vue.js', 'Spring Boot', 'Django', 'Flask', 'Machine Learning',
      'Data Science', 'Artificial Intelligence', 'DevOps', 'Kubernetes', 'Jenkins',
      'REST APIs', 'GraphQL', 'Redis', 'Elasticsearch', 'Microservices'
    ];
  }

  // Debug method to check profile data
  debugProfileData(): void {
    const profile = this.profile();
    if (!profile) {
      console.log('❌ [DEBUG] No profile data available');
      return;
    }

    console.log('🔍 [DEBUG] Complete profile data:', profile);
    console.log('🔍 [DEBUG] Field-by-field analysis:');
    
    const fields = [
      'full_name', 'phone', 'email', 'department', 'year', 'semester', 
      'cgpa', 'passing_year', 'date_of_birth', 'address', 'skills', 'resume_url'
    ];
    
    fields.forEach(field => {
      const value = profile[field as keyof StudentProfile];
      console.log(`  ${field}:`, {
        value,
        type: typeof value,
        length: Array.isArray(value) ? value.length : (typeof value === 'string' ? value.length : 'N/A'),
        isEmpty: !value || (typeof value === 'string' && value.trim() === ''),
        isArray: Array.isArray(value),
        arrayLength: Array.isArray(value) ? value.length : 'N/A'
      });
    });

    // Check completeness items
    const items = this.getProfileCompletenessItems();
    console.log('🔍 [DEBUG] Completeness items:', items);
  }

  addPopularSkill(skill: string): void {
    // Check if skill already exists
    const currentSkills = this.skillsArray.value;
    if (!currentSkills.includes(skill)) {
      this.skillsArray.push(this.fb.control(skill, Validators.required));
    }
  }
}
import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule, ReactiveFormsModule, FormBuilder, FormGroup, FormArray, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { StudentService, ResumeData, EducationItem, ProjectItem, ExperienceItem, CertificationItem } from '../../services/student.service';

@Component({
  selector: 'app-resume-management',
  standalone: true,
  imports: [CommonModule, FormsModule, ReactiveFormsModule],
  templateUrl: './resume-management.html',
  styleUrl: './resume-management.scss'
})
export class ResumeManagement implements OnInit {
  resumeData = signal<ResumeData | null>(null);
  isLoading = signal(false);
  isUploading = signal(false);
  isSaving = signal(false);
  errorMessage = signal('');
  successMessage = signal('');
  
  // Form states
  activeTab = signal<'upload' | 'edit' | 'preview'>('upload');
  resumeForm: FormGroup;
  
  // File upload
  selectedFile = signal<File | null>(null);
  uploadProgress = signal(0);
  
  // Preview data
  previewData = signal<ResumeData | null>(null);

  constructor(
    private studentService: StudentService,
    private fb: FormBuilder,
    private router: Router
  ) {
    this.resumeForm = this.createResumeForm();
  }

  ngOnInit(): void {
    this.loadExistingResume();
  }

  createResumeForm(): FormGroup {
    return this.fb.group({
      name: ['', [Validators.required, Validators.minLength(2)]],
      email: ['', [Validators.required, Validators.email]],
      phone: ['', [Validators.required, Validators.pattern(/^[0-9]{10,15}$/)]],  // More flexible phone validation
      education: this.fb.array([]),
      skills: this.fb.array([]),
      projects: this.fb.array([]),
      experience: this.fb.array([]),
      certifications: this.fb.array([]),
      achievements: this.fb.array([])
    });
  }

  // Form Array Getters
  get educationArray(): FormArray {
    return this.resumeForm.get('education') as FormArray;
  }

  get skillsArray(): FormArray {
    return this.resumeForm.get('skills') as FormArray;
  }

  get projectsArray(): FormArray {
    return this.resumeForm.get('projects') as FormArray;
  }

  get experienceArray(): FormArray {
    return this.resumeForm.get('experience') as FormArray;
  }

  get certificationsArray(): FormArray {
    return this.resumeForm.get('certifications') as FormArray;
  }

  get achievementsArray(): FormArray {
    return this.resumeForm.get('achievements') as FormArray;
  }

  loadExistingResume(): void {
    // Check if user already has resume data
    this.isLoading.set(true);
    this.studentService.getExistingResumeData().subscribe({
      next: (response) => {
        if (response.has_existing_data && response.resume_data) {
          console.log('🔵 [RESUME-FORM] Found existing resume data:', response.resume_data);
          
          // Set the resume data
          this.resumeData.set(response.resume_data);
          this.previewData.set(response.resume_data);
          
          // Populate the form with existing data
          this.populateForm(response.resume_data);
          
          // Switch to edit tab to show the existing data
          this.activeTab.set('edit');
          
          // Show success message
          this.successMessage.set('Loaded your existing resume data. You can edit and update it below.');
          
          console.log('✅ [RESUME-FORM] Existing resume data loaded and form populated');
        } else {
          console.log('🔵 [RESUME-FORM] No existing resume data found, staying on upload tab');
          // Stay on upload tab for new users
          this.activeTab.set('upload');
        }
        this.isLoading.set(false);
      },
      error: (error) => {
        console.error('❌ [RESUME-FORM] Error loading existing resume:', error);
        // Stay on upload tab if there's an error
        this.activeTab.set('upload');
        this.isLoading.set(false);
      }
    });
  }

  onFileSelected(event: Event): void {
    const target = event.target as HTMLInputElement;
    const file = target.files?.[0];
    
    if (file) {
      // Validate file type
      const allowedTypes = ['application/pdf', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'];
      if (!allowedTypes.includes(file.type)) {
        this.errorMessage.set('Please upload a PDF or Word document.');
        return;
      }
      
      // Validate file size (5MB max)
      if (file.size > 5 * 1024 * 1024) {
        this.errorMessage.set('File size must be less than 5MB.');
        return;
      }
      
      this.selectedFile.set(file);
      this.errorMessage.set('');
    }
  }

  uploadResume(): void {
    const file = this.selectedFile();
    if (!file) {
      this.errorMessage.set('Please select a file to upload.');
      return;
    }

    this.isUploading.set(true);
    this.errorMessage.set('');
    this.uploadProgress.set(0);

    // Simulate upload progress
    const progressInterval = setInterval(() => {
      const currentProgress = this.uploadProgress();
      if (currentProgress < 90) {
        this.uploadProgress.set(currentProgress + 10);
      }
    }, 200);

    this.studentService.uploadResume(file).subscribe({
      next: (response) => {
        clearInterval(progressInterval);
        this.uploadProgress.set(100);
        
        setTimeout(() => {
          this.resumeData.set(response.resume_data);
          this.populateForm(response.resume_data);
          this.activeTab.set('edit');
          this.isUploading.set(false);
          
          // Show extraction summary
          const data = response.resume_data;
          const summary = `
Extraction Summary:
• Education: ${data.education?.length || 0} entries
• Skills: ${data.skills?.length || 0} items  
• Experience: ${data.experience?.length || 0} entries
• Projects: ${data.projects?.length || 0} entries
• Certifications: ${data.certifications?.length || 0} entries
• Achievements: ${data.achievements?.length || 0} items

Review the extracted information below and make any necessary edits before saving.
          `;
          console.log('📊 [RESUME-EXTRACTION]', summary);
          
          // Check parsing method and show appropriate message
          if (data.parsing_method === 'openrouter_ai') {
            this.successMessage.set('Resume uploaded and parsed successfully! Please review and edit the extracted information below.');
          } else if (data.parsing_method === 'text_extraction_rate_limited') {
            this.successMessage.set('Resume uploaded successfully! AI parsing is temporarily unavailable due to high demand. Please manually fill in the form below or try uploading again in a few minutes.');
          } else {
            this.successMessage.set('Resume uploaded successfully! Please manually fill in the form below with your information.');
          }
        }, 500);
      },
      error: (error) => {
        clearInterval(progressInterval);
        console.error('Error uploading resume:', error);
        this.errorMessage.set('Failed to upload resume. Please try again.');
        this.isUploading.set(false);
        this.uploadProgress.set(0);
      }
    });
  }

  populateForm(data: ResumeData): void {
    // Clear existing form arrays
    this.clearFormArrays();
    
    console.log('🔵 [RESUME-FORM] Raw extracted data:', data);
    
    // Clean phone number - remove all non-digits
    let cleanPhone = '';
    if (data.phone) {
      cleanPhone = data.phone.replace(/\D/g, '');
      // If it starts with country code, remove it (assuming US +1)
      if (cleanPhone.length === 11 && cleanPhone.startsWith('1')) {
        cleanPhone = cleanPhone.substring(1);
      }
    }
    
    // Populate basic info
    this.resumeForm.patchValue({
      name: data.name || '',
      email: data.email || '',
      phone: cleanPhone
    });

    console.log('🔵 [RESUME-FORM] Populated basic info:', {
      name: data.name,
      email: data.email,
      phone: cleanPhone,
      originalPhone: data.phone
    });

    // Populate education
    if (data.education && data.education.length > 0) {
      console.log(`🔵 [RESUME-FORM] Processing ${data.education.length} education entries:`, data.education);
      data.education.forEach((edu, index) => {
        console.log(`  Education ${index + 1}:`, edu);
        this.educationArray.push(this.createEducationGroup(edu));
      });
    } else {
      console.log('⚠️ [RESUME-FORM] No education data found');
    }

    // Populate skills
    if (data.skills && data.skills.length > 0) {
      console.log(`🔵 [RESUME-FORM] Processing ${data.skills.length} skills:`, data.skills);
      data.skills.forEach((skill, index) => {
        if (skill && skill.trim()) {
          console.log(`  Skill ${index + 1}: "${skill.trim()}"`);
          this.skillsArray.push(this.fb.control(skill.trim(), Validators.required));
        }
      });
    } else {
      console.log('⚠️ [RESUME-FORM] No skills data found');
    }

    // Populate projects
    if (data.projects && data.projects.length > 0) {
      console.log(`🔵 [RESUME-FORM] Processing ${data.projects.length} projects:`, data.projects);
      data.projects.forEach((project, index) => {
        console.log(`  Project ${index + 1}:`, project);
        this.projectsArray.push(this.createProjectGroup(project));
      });
    } else {
      console.log('⚠️ [RESUME-FORM] No projects data found');
    }

    // Populate experience
    if (data.experience && data.experience.length > 0) {
      console.log(`🔵 [RESUME-FORM] Processing ${data.experience.length} experience entries:`, data.experience);
      data.experience.forEach((exp, index) => {
        console.log(`  Experience ${index + 1}:`, exp);
        this.experienceArray.push(this.createExperienceGroup(exp));
      });
    } else {
      console.log('⚠️ [RESUME-FORM] No experience data found');
    }

    // Populate certifications
    if (data.certifications && data.certifications.length > 0) {
      console.log(`🔵 [RESUME-FORM] Processing ${data.certifications.length} certifications:`, data.certifications);
      data.certifications.forEach((cert, index) => {
        console.log(`  Certification ${index + 1}:`, cert);
        this.certificationsArray.push(this.createCertificationGroup(cert));
      });
    } else {
      console.log('⚠️ [RESUME-FORM] No certifications data found');
    }

    // Populate achievements
    if (data.achievements && data.achievements.length > 0) {
      console.log(`🔵 [RESUME-FORM] Processing ${data.achievements.length} achievements:`, data.achievements);
      data.achievements.forEach((achievement, index) => {
        if (achievement && achievement.trim()) {
          console.log(`  Achievement ${index + 1}: "${achievement.trim()}"`);
          this.achievementsArray.push(this.fb.control(achievement.trim(), Validators.required));
        }
      });
    } else {
      console.log('⚠️ [RESUME-FORM] No achievements data found');
    }

    // Log final form array counts
    setTimeout(() => {
      console.log('🔵 [RESUME-FORM] Final form array counts:', {
        education: this.educationArray.length,
        skills: this.skillsArray.length,
        projects: this.projectsArray.length,
        experience: this.experienceArray.length,
        certifications: this.certificationsArray.length,
        achievements: this.achievementsArray.length
      });
      
      console.log('🔵 [RESUME-FORM] Form validity after population:', {
        valid: this.resumeForm.valid,
        errors: this.getFormErrors()
      });
      
      // Ensure at least one entry in each major section for better UX
      this.ensureMinimumEntries();
    }, 100);
  }

  ensureMinimumEntries(): void {
    // Add empty entries if sections are completely empty (optional for better UX)
    if (this.educationArray.length === 0) {
      console.log('🔵 [RESUME-FORM] Adding empty education entry for better UX');
      this.addEducation();
    }
    
    if (this.skillsArray.length === 0) {
      console.log('🔵 [RESUME-FORM] Adding empty skill entry for better UX');
      this.addSkill();
    }
    
    // Don't auto-add experience/projects as they might legitimately be empty for students
  }

  clearFormArrays(): void {
    while (this.educationArray.length !== 0) {
      this.educationArray.removeAt(0);
    }
    while (this.skillsArray.length !== 0) {
      this.skillsArray.removeAt(0);
    }
    while (this.projectsArray.length !== 0) {
      this.projectsArray.removeAt(0);
    }
    while (this.experienceArray.length !== 0) {
      this.experienceArray.removeAt(0);
    }
    while (this.certificationsArray.length !== 0) {
      this.certificationsArray.removeAt(0);
    }
    while (this.achievementsArray.length !== 0) {
      this.achievementsArray.removeAt(0);
    }
  }

  createEducationGroup(education?: EducationItem): FormGroup {
    return this.fb.group({
      institution: [education?.institution || '', Validators.required],
      degree: [education?.degree || '', Validators.required],
      field_of_study: [education?.field_of_study || ''],  // Made optional
      start_date: [education?.start_date || ''],  // Made optional
      end_date: [education?.end_date || ''],  // Made optional
      grade: [education?.grade || ''],
      cgpa: [education?.cgpa || '', [Validators.min(0), Validators.max(10)]]
    });
  }

  createProjectGroup(project?: ProjectItem): FormGroup {
    return this.fb.group({
      title: [project?.title || '', Validators.required],
      description: [project?.description || '', Validators.required],
      technologies: [project?.technologies || []],  // Made optional
      start_date: [project?.start_date || ''],
      end_date: [project?.end_date || ''],
      github_url: [project?.github_url || ''],
      live_url: [project?.live_url || '']
    });
  }

  createExperienceGroup(experience?: ExperienceItem): FormGroup {
    return this.fb.group({
      company: [experience?.company || '', Validators.required],
      position: [experience?.position || '', Validators.required],
      description: [experience?.description || ''],  // Made optional
      start_date: [experience?.start_date || ''],  // Made optional
      end_date: [experience?.end_date || ''],  // Made optional
      location: [experience?.location || ''],
      is_current: [experience?.is_current || false]
    });
  }

  createCertificationGroup(certification?: CertificationItem): FormGroup {
    return this.fb.group({
      name: [certification?.name || '', Validators.required],
      issuer: [certification?.issuer || '', Validators.required],
      issue_date: [certification?.issue_date || ''],  // Made optional
      expiry_date: [certification?.expiry_date || ''],
      credential_id: [certification?.credential_id || ''],
      url: [certification?.url || '']
    });
  }

  // Add/Remove form array items
  addEducation(): void {
    this.educationArray.push(this.createEducationGroup());
  }

  removeEducation(index: number): void {
    this.educationArray.removeAt(index);
  }

  addSkill(): void {
    this.skillsArray.push(this.fb.control('', Validators.required));
  }

  removeSkill(index: number): void {
    this.skillsArray.removeAt(index);
  }

  updateSkillDisplay(index: number): void {
    // This method can be used to update the skill display when the input loses focus
    // For now, it's just a placeholder for future enhancements
    const skillControl = this.skillsArray.at(index);
    if (skillControl && skillControl.value) {
      // Trim whitespace and update the value
      const trimmedValue = skillControl.value.trim();
      if (trimmedValue !== skillControl.value) {
        skillControl.setValue(trimmedValue);
      }
    }
  }

  addProject(): void {
    this.projectsArray.push(this.createProjectGroup());
  }

  removeProject(index: number): void {
    this.projectsArray.removeAt(index);
  }

  addExperience(): void {
    this.experienceArray.push(this.createExperienceGroup());
  }

  removeExperience(index: number): void {
    this.experienceArray.removeAt(index);
  }

  addCertification(): void {
    this.certificationsArray.push(this.createCertificationGroup());
  }

  removeCertification(index: number): void {
    this.certificationsArray.removeAt(index);
  }

  addAchievement(): void {
    this.achievementsArray.push(this.fb.control('', Validators.required));
  }

  removeAchievement(index: number): void {
    this.achievementsArray.removeAt(index);
  }

  saveResumeData(): void {
    console.log('🔵 [RESUME-FORM] Save button clicked');
    console.log('🔵 [RESUME-FORM] Form valid:', this.resumeForm.valid);
    console.log('🔵 [RESUME-FORM] Form errors:', this.getFormErrors());
    
    if (this.resumeForm.invalid) {
      this.errorMessage.set('Please fill in all required fields correctly.');
      this.markFormGroupTouched(this.resumeForm);
      console.log('❌ [RESUME-FORM] Form is invalid, cannot save');
      return;
    }

    this.isSaving.set(true);
    this.errorMessage.set('');

    const formData = this.resumeForm.value;
    const resumeData: ResumeData = {
      ...formData,
      raw_text: this.resumeData()?.raw_text || '',
      extracted_at: new Date().toISOString(),
      version: (this.resumeData()?.version || 0) + 1
    };

    console.log('🔵 [RESUME-FORM] Saving resume data:', resumeData);

    this.studentService.saveResumeData(resumeData).subscribe({
      next: (response) => {
        console.log('✅ [RESUME-FORM] Resume data saved successfully');
        this.resumeData.set(resumeData);
        this.previewData.set(resumeData);
        this.successMessage.set('Resume data saved successfully!');
        this.isSaving.set(false);
        this.activeTab.set('preview');
      },
      error: (error) => {
        console.error('❌ [RESUME-FORM] Error saving resume data:', error);
        this.errorMessage.set('Failed to save resume data. Please try again.');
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
          if (arrayControl instanceof FormGroup) {
            this.markFormGroupTouched(arrayControl);
          } else {
            arrayControl.markAsTouched();
          }
        });
      }
    });
  }

  setActiveTab(tab: 'upload' | 'edit' | 'preview'): void {
    this.activeTab.set(tab);
    this.errorMessage.set('');
    this.successMessage.set('');
    
    // If switching to upload tab, show appropriate message
    if (tab === 'upload') {
      if (this.resumeData()) {
        this.successMessage.set('You can upload a new resume to replace your existing data, or switch to Edit to modify your current information.');
      }
    }
  }

  startFreshUpload(): void {
    // Clear all existing data and start fresh
    this.resetForm();
    this.activeTab.set('upload');
    this.successMessage.set('Ready to upload a new resume. Your previous data will be replaced when you save the new information.');
  }

  downloadResume(): void {
    // In a real implementation, this would generate and download a PDF
    console.log('Download resume functionality would be implemented here');
  }

  resetForm(): void {
    this.resumeForm.reset();
    this.clearFormArrays();
    this.resumeData.set(null);
    this.previewData.set(null);
    this.selectedFile.set(null);
    this.activeTab.set('upload');
    this.errorMessage.set('');
    this.successMessage.set('');
  }

  // Utility methods
  isFieldInvalid(fieldName: string): boolean {
    const field = this.resumeForm.get(fieldName);
    return !!(field && field.invalid && (field.dirty || field.touched));
  }

  getFieldError(fieldName: string): string {
    const field = this.resumeForm.get(fieldName);
    if (field?.errors) {
      if (field.errors['required']) return `${fieldName} is required`;
      if (field.errors['email']) return 'Please enter a valid email';
      if (field.errors['pattern']) return 'Please enter a valid format';
      if (field.errors['minlength']) return `${fieldName} is too short`;
      if (field.errors['min']) return 'Value is too low';
      if (field.errors['max']) return 'Value is too high';
    }
    return '';
  }

  getFormErrors(): any {
    let formErrors: any = {};
    
    Object.keys(this.resumeForm.controls).forEach(key => {
      const controlErrors = this.resumeForm.get(key)?.errors;
      if (controlErrors) {
        formErrors[key] = controlErrors;
      }
    });
    
    return formErrors;
  }

  formatDate(dateString: string): string {
    if (!dateString) return '';
    return new Date(dateString).toLocaleDateString('en-IN', {
      year: 'numeric',
      month: 'short'
    });
  }

  goBack(): void {
    this.router.navigate(['/student/dashboard']);
  }
}
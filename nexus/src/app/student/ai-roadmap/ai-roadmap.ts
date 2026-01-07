import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, FormGroup, Validators, ReactiveFormsModule } from '@angular/forms';
import { Router, RouterModule } from '@angular/router';
import { StudentService, AIRoadmap as AIRoadmapInterface } from '../../services/student.service';

@Component({
  selector: 'app-ai-roadmap',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterModule],
  templateUrl: './ai-roadmap.html',
  styleUrl: './ai-roadmap.scss'
})
export class AIRoadmap implements OnInit {
  roadmapForm!: FormGroup;
  isGenerating = signal(false);
  isLoadingRoadmaps = signal(true);
  errorMessage = signal('');
  successMessage = signal('');
  generatedRoadmap = signal<AIRoadmapInterface | null>(null);
  existingRoadmaps = signal<AIRoadmapInterface[]>([]);
  showRoadmapDetails = signal(false);
  selectedRoadmap = signal<AIRoadmapInterface | null>(null);

  skillSuggestions = [
    'Frontend Developer',
    'Backend Developer',
    'Full Stack Developer',
    'Data Scientist',
    'Machine Learning Engineer',
    'DevOps Engineer',
    'Mobile App Developer',
    'UI/UX Designer',
    'Data Structures & Algorithms',
    'System Design',
    'Cloud Computing',
    'Cybersecurity',
    'Blockchain Developer',
    'AI/ML Specialist'
  ];

  companySuggestions = [
    'Google',
    'Microsoft',
    'Amazon',
    'Meta',
    'Apple',
    'Netflix',
    'Tesla',
    'Uber',
    'Airbnb',
    'Spotify',
    'Adobe',
    'Salesforce',
    'Oracle',
    'IBM'
  ];

  constructor(
    private fb: FormBuilder,
    private studentService: StudentService,
    private router: Router
  ) {}

  ngOnInit(): void {
    this.initializeForm();
    this.loadExistingRoadmaps();
  }

  initializeForm(): void {
    this.roadmapForm = this.fb.group({
      target_skill: ['', [Validators.required, Validators.minLength(2)]],
      target_company: [''],
      duration: ['3 months', Validators.required]
    });
  }

  loadExistingRoadmaps(): void {
    this.isLoadingRoadmaps.set(true);
    this.studentService.getRoadmaps().subscribe({
      next: (response) => {
        this.existingRoadmaps.set(response.roadmaps);
        this.isLoadingRoadmaps.set(false);
      },
      error: (error) => {
        console.error('Error loading roadmaps:', error);
        this.isLoadingRoadmaps.set(false);
      }
    });
  }

  onSubmit(): void {
    if (this.roadmapForm.invalid) {
      this.markFormGroupTouched();
      return;
    }

    this.isGenerating.set(true);
    this.errorMessage.set('');
    this.successMessage.set('');
    this.generatedRoadmap.set(null);

    const formData = this.roadmapForm.value;

    this.studentService.generateRoadmap(
      formData.target_skill,
      formData.target_company || undefined,
      formData.duration
    ).subscribe({
      next: (response) => {
        this.generatedRoadmap.set(response.roadmap);
        this.showRoadmapDetails.set(true);
        this.selectedRoadmap.set(response.roadmap);
        this.successMessage.set('AI roadmap generated successfully!');
        this.isGenerating.set(false);
        // Reload existing roadmaps to include the new one
        this.loadExistingRoadmaps();
      },
      error: (error) => {
        console.error('Error generating roadmap:', error);
        this.errorMessage.set(error?.error?.error || 'Failed to generate roadmap. Please try again.');
        this.isGenerating.set(false);
      }
    });
  }

  selectSkillSuggestion(skill: string): void {
    this.roadmapForm.patchValue({ target_skill: skill });
  }

  selectCompanySuggestion(company: string): void {
    this.roadmapForm.patchValue({ target_company: company });
  }

  viewRoadmapDetails(roadmap: AIRoadmapInterface): void {
    this.selectedRoadmap.set(roadmap);
    this.showRoadmapDetails.set(true);
  }

  closeRoadmapDetails(): void {
    this.showRoadmapDetails.set(false);
    this.selectedRoadmap.set(null);
  }

  generateNewRoadmap(): void {
    this.showRoadmapDetails.set(false);
    this.selectedRoadmap.set(null);
    this.generatedRoadmap.set(null);
    this.roadmapForm.reset({
      target_skill: '',
      target_company: '',
      duration: '3 months'
    });
  }

  private markFormGroupTouched(): void {
    Object.keys(this.roadmapForm.controls).forEach(key => {
      const control = this.roadmapForm.get(key);
      control?.markAsTouched();
    });
  }

  getFieldError(fieldName: string): string {
    const field = this.roadmapForm.get(fieldName);
    if (field?.errors && field.touched) {
      if (field.errors['required']) return `${fieldName.replace('_', ' ')} is required`;
      if (field.errors['minlength']) return `${fieldName.replace('_', ' ')} is too short`;
    }
    return '';
  }

  formatDate(dateString: string): string {
    return new Date(dateString).toLocaleDateString();
  }

  goBack(): void {
    this.router.navigate(['/student/dashboard']);
  }
}
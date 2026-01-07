import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule, ReactiveFormsModule, FormBuilder, FormGroup, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { StudentService, MockInterview, InterviewQuestion, InterviewResponse } from '../../services/student.service';

@Component({
  selector: 'app-mock-interview',
  standalone: true,
  imports: [CommonModule, FormsModule, ReactiveFormsModule],
  templateUrl: './mock-interview.html',
  styleUrl: './mock-interview.scss'
})
export class MockInterviewComponent implements OnInit {
  // Interview setup
  setupForm: FormGroup;
  isSettingUp = signal(false);
  
  // Interview state
  currentInterview = signal<MockInterview | null>(null);
  currentQuestionIndex = signal(0);
  currentResponse = signal('');
  isSubmittingResponse = signal(false);
  isCompletingInterview = signal(false);
  
  // Interview history
  interviewHistory = signal<MockInterview[]>([]);
  isLoadingHistory = signal(true);
  
  // UI state
  activeTab = signal<'setup' | 'interview' | 'history'>('setup');
  errorMessage = signal('');
  successMessage = signal('');
  
  // Timer
  questionStartTime = signal<number>(0);
  timeElapsed = signal(0);
  timerInterval: any;

  constructor(
    private fb: FormBuilder,
    private studentService: StudentService,
    private router: Router
  ) {
    this.setupForm = this.createSetupForm();
  }

  ngOnInit(): void {
    this.loadInterviewHistory();
  }

  createSetupForm(): FormGroup {
    return this.fb.group({
      interview_type: ['hr', Validators.required],
      difficulty: ['medium', Validators.required]
    });
  }

  loadInterviewHistory(): void {
    this.isLoadingHistory.set(true);
    this.studentService.getInterviewHistory().subscribe({
      next: (response) => {
        this.interviewHistory.set(response.interviews);
        this.isLoadingHistory.set(false);
      },
      error: (error) => {
        console.error('Error loading interview history:', error);
        this.isLoadingHistory.set(false);
      }
    });
  }

  startInterview(): void {
    if (this.setupForm.invalid) {
      this.errorMessage.set('Please select interview type and difficulty');
      return;
    }

    this.isSettingUp.set(true);
    this.errorMessage.set('');

    const formData = this.setupForm.value;
    this.studentService.startMockInterview(formData.interview_type, formData.difficulty).subscribe({
      next: (response) => {
        this.currentInterview.set(response.interview);
        this.currentQuestionIndex.set(0);
        this.activeTab.set('interview');
        this.startQuestionTimer();
        this.isSettingUp.set(false);
        this.successMessage.set('Interview started! Good luck!');
      },
      error: (error) => {
        console.error('Error starting interview:', error);
        this.errorMessage.set('Failed to start interview. Please try again.');
        this.isSettingUp.set(false);
      }
    });
  }

  submitResponse(): void {
    const interview = this.currentInterview();
    const currentQuestion = this.getCurrentQuestion();
    
    if (!interview || !currentQuestion || !this.currentResponse().trim()) {
      this.errorMessage.set('Please provide a response before continuing');
      return;
    }

    this.isSubmittingResponse.set(true);
    this.stopQuestionTimer();

    this.studentService.submitInterviewResponse(
      interview.id,
      currentQuestion.id,
      this.currentResponse()
    ).subscribe({
      next: (response) => {
        // Move to next question or complete interview
        if (this.currentQuestionIndex() < interview.questions.length - 1) {
          this.currentQuestionIndex.set(this.currentQuestionIndex() + 1);
          this.currentResponse.set('');
          this.startQuestionTimer();
        } else {
          this.completeInterview();
        }
        this.isSubmittingResponse.set(false);
      },
      error: (error) => {
        console.error('Error submitting response:', error);
        this.errorMessage.set('Failed to submit response. Please try again.');
        this.isSubmittingResponse.set(false);
        this.startQuestionTimer(); // Resume timer
      }
    });
  }

  completeInterview(): void {
    const interview = this.currentInterview();
    if (!interview) return;

    this.isCompletingInterview.set(true);
    this.studentService.completeInterview(interview.id).subscribe({
      next: (response) => {
        // Update the interview with feedback
        const updatedInterview = { ...interview, ...response.feedback, status: 'completed' as const };
        this.currentInterview.set(updatedInterview);
        
        // Reload history to include completed interview
        this.loadInterviewHistory();
        
        this.isCompletingInterview.set(false);
        this.successMessage.set('Interview completed! Check your feedback below.');
      },
      error: (error) => {
        console.error('Error completing interview:', error);
        this.errorMessage.set('Failed to complete interview. Please try again.');
        this.isCompletingInterview.set(false);
      }
    });
  }

  getCurrentQuestion(): InterviewQuestion | null {
    const interview = this.currentInterview();
    if (!interview) return null;
    return interview.questions[this.currentQuestionIndex()] || null;
  }

  getProgressPercentage(): number {
    const interview = this.currentInterview();
    if (!interview) return 0;
    return Math.round(((this.currentQuestionIndex() + 1) / interview.questions.length) * 100);
  }

  startQuestionTimer(): void {
    this.questionStartTime.set(Date.now());
    this.timeElapsed.set(0);
    
    this.timerInterval = setInterval(() => {
      this.timeElapsed.set(Math.floor((Date.now() - this.questionStartTime()) / 1000));
    }, 1000);
  }

  stopQuestionTimer(): void {
    if (this.timerInterval) {
      clearInterval(this.timerInterval);
      this.timerInterval = null;
    }
  }

  formatTime(seconds: number): string {
    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = seconds % 60;
    return `${minutes}:${remainingSeconds.toString().padStart(2, '0')}`;
  }

  setActiveTab(tab: 'setup' | 'interview' | 'history'): void {
    this.activeTab.set(tab);
    this.errorMessage.set('');
    this.successMessage.set('');
  }

  resetInterview(): void {
    this.stopQuestionTimer();
    this.currentInterview.set(null);
    this.currentQuestionIndex.set(0);
    this.currentResponse.set('');
    this.activeTab.set('setup');
    this.setupForm.reset({
      interview_type: 'hr',
      difficulty: 'medium'
    });
  }

  viewInterviewDetails(interview: MockInterview): void {
    this.currentInterview.set(interview);
    this.activeTab.set('interview');
  }

  retakeInterview(interview: MockInterview): void {
    this.studentService.retakeInterview(interview.id).subscribe({
      next: (response) => {
        this.currentInterview.set(response.interview);
        this.currentQuestionIndex.set(0);
        this.currentResponse.set('');
        this.activeTab.set('interview');
        this.startQuestionTimer();
      },
      error: (error) => {
        console.error('Error retaking interview:', error);
        this.errorMessage.set('Failed to retake interview. Please try again.');
      }
    });
  }

  getInterviewTypeLabel(type: string): string {
    switch (type) {
      case 'hr': return 'HR Interview';
      case 'technical': return 'Technical Interview';
      case 'dsa': return 'DSA Interview';
      case 'role_based': return 'Role-based Interview';
      default: return type;
    }
  }

  getDifficultyLabel(difficulty: string): string {
    switch (difficulty) {
      case 'easy': return 'Easy';
      case 'medium': return 'Medium';
      case 'hard': return 'Hard';
      default: return difficulty;
    }
  }

  getScoreColor(score: number): string {
    if (score >= 80) return 'score-excellent';
    if (score >= 60) return 'score-good';
    if (score >= 40) return 'score-average';
    return 'score-poor';
  }

  formatDate(dateString: string): string {
    return new Date(dateString).toLocaleDateString('en-IN', {
      day: 'numeric',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  }

  goBack(): void {
    this.router.navigate(['/student/dashboard']);
  }

  ngOnDestroy(): void {
    this.stopQuestionTimer();
  }
}
import { Component, signal } from '@angular/core';
import { FormBuilder, FormGroup, Validators, ReactiveFormsModule } from '@angular/forms';
import { CommonModule } from '@angular/common';
import { Router, ActivatedRoute } from '@angular/router';
import { AuthService, LoginRequest, SignupRequest } from '../../../services/auth.service';

@Component({
  selector: 'app-student-login',
  standalone: true,
  imports: [ReactiveFormsModule, CommonModule],
  templateUrl: './student-login.html',
  styleUrl: './student-login.scss',
})
export class StudentLogin {
  isLoginMode = signal(true);
  showPassword = signal(false);
  showConfirmPassword = signal(false);
  isLoading = signal(false);
  errorMessage = signal('');
  successMessage = signal('');

  loginForm: FormGroup;
  signupForm: FormGroup;

  departments = [
    'Computer Science',
    'Information Technology',
    'Electronics & Communication',
    'Mechanical Engineering',
    'Civil Engineering',
    'Electrical Engineering',
    'Chemical Engineering'
  ];

  years = ['1st Year', '2nd Year', '3rd Year', '4th Year'];
  semesters = ['1st Semester', '2nd Semester', '3rd Semester', '4th Semester', '5th Semester', '6th Semester', '7th Semester', '8th Semester'];

  constructor(
    private fb: FormBuilder, 
    private router: Router,
    private route: ActivatedRoute,
    private authService: AuthService
  ) {
    this.loginForm = this.fb.group({
      prn: ['', [Validators.required, Validators.pattern(/^[A-Z0-9]{8,12}$/)]],
      email: ['', [Validators.email]],
      password: ['', [Validators.required, Validators.minLength(6)]],
      rememberMe: [false]
    });

    this.signupForm = this.fb.group({
      fullName: ['', [Validators.required, Validators.minLength(2)]],
      prn: ['', [Validators.required, Validators.pattern(/^[A-Z0-9]{8,12}$/)]],
      email: ['', [Validators.required, Validators.email]],
      phone: ['', [Validators.pattern(/^[0-9]{10}$/)]],
      password: ['', [Validators.required, Validators.minLength(6)]],
      confirmPassword: ['', [Validators.required]],
      department: [''],
      year: [''],
      semester: [''],
      agreeToTerms: [false, [Validators.requiredTrue]]
    }, { validators: this.passwordMatchValidator });
  }

  passwordMatchValidator(form: FormGroup) {
    const password = form.get('password');
    const confirmPassword = form.get('confirmPassword');
    if (password && confirmPassword && password.value !== confirmPassword.value) {
      confirmPassword.setErrors({ passwordMismatch: true });
      return { passwordMismatch: true };
    }
    return null;
  }

  toggleMode() {
    this.isLoginMode.set(!this.isLoginMode());
    this.clearMessages();
  }

  togglePasswordVisibility() {
    this.showPassword.set(!this.showPassword());
  }

  toggleConfirmPasswordVisibility() {
    this.showConfirmPassword.set(!this.showConfirmPassword());
  }

  clearMessages() {
    this.errorMessage.set('');
    this.successMessage.set('');
  }

  onLogin() {
    if (this.loginForm.valid) {
      this.isLoading.set(true);
      this.clearMessages();

      const formValue = this.loginForm.value;
      
      // Prepare login request
      const loginRequest: LoginRequest = {
        password: formValue.password,
        rememberMe: formValue.rememberMe || false
      };

      // Add email or PRN based on what's provided
      if (formValue.email && formValue.email.trim()) {
        loginRequest.email = formValue.email.trim();
      } else if (formValue.prn && formValue.prn.trim()) {
        loginRequest.prn = formValue.prn.trim();
      }

      console.log('🔵 [LOGIN] Attempting login with:', loginRequest);

      this.authService.studentLogin(loginRequest).subscribe({
        next: (response) => {
          console.log('✅ [LOGIN] Login successful:', response);
          this.successMessage.set(response.message || 'Login successful! Redirecting...');
          
          setTimeout(() => {
            // Check for return URL from query params or use default dashboard
            const returnUrl = this.route.snapshot.queryParams['returnUrl'] || '/student-dashboard';
            console.log('🔵 [LOGIN] Redirecting to:', returnUrl);
            this.router.navigate([returnUrl]);
          }, 1500);
          
          this.isLoading.set(false);
        },
        error: (error) => {
          console.error('❌ [LOGIN] Login failed:', error);
          
          let errorMsg = 'Login failed. Please try again.';
          if (error.error?.error) {
            errorMsg = error.error.error;
          } else if (error.status === 0) {
            errorMsg = 'Cannot connect to server. Please check if the backend is running.';
          }
          
          this.errorMessage.set(errorMsg);
          this.isLoading.set(false);
        }
      });
    } else {
      this.markFormGroupTouched(this.loginForm);
    }
  }

  onSignup() {
    if (this.signupForm.valid) {
      this.isLoading.set(true);
      this.clearMessages();

      const formValue = this.signupForm.value;
      
      // Prepare signup request
      const signupRequest: SignupRequest = {
        fullName: formValue.fullName.trim(),
        prn: formValue.prn.trim().toUpperCase(),
        email: formValue.email.trim().toLowerCase(),
        password: formValue.password,
        confirmPassword: formValue.confirmPassword
      };

      // Add optional fields if provided
      if (formValue.phone && formValue.phone.trim()) {
        signupRequest.phone = formValue.phone.trim();
      }
      if (formValue.department) {
        signupRequest.department = formValue.department;
      }
      if (formValue.year) {
        signupRequest.year = formValue.year;
      }
      if (formValue.semester) {
        signupRequest.semester = formValue.semester;
      }

      console.log('🔵 [SIGNUP] Attempting signup with:', signupRequest);

      this.authService.studentSignup(signupRequest).subscribe({
        next: (response) => {
          console.log('✅ [SIGNUP] Signup successful:', response);
          this.successMessage.set(response.message || 'Account created successfully! Please login.');
          
          this.isLoading.set(false);
          
          // Switch to login mode after successful signup
          setTimeout(() => {
            this.isLoginMode.set(true);
            this.signupForm.reset();
          }, 2000);
        },
        error: (error) => {
          console.error('❌ [SIGNUP] Signup failed:', error);
          
          let errorMsg = 'Signup failed. Please try again.';
          if (error.error?.error) {
            errorMsg = error.error.error;
          } else if (error.status === 0) {
            errorMsg = 'Cannot connect to server. Please check if the backend is running.';
          }
          
          this.errorMessage.set(errorMsg);
          this.isLoading.set(false);
        }
      });
    } else {
      this.markFormGroupTouched(this.signupForm);
    }
  }

  onForgotPassword() {
    const email = this.loginForm.get('email')?.value;
    
    if (email && email.trim()) {
      this.isLoading.set(true);
      this.clearMessages();
      
      console.log('🔵 [FORGOT] Sending forgot password request for:', email);
      
      this.authService.studentForgotPassword(email.trim()).subscribe({
        next: (response) => {
          console.log('✅ [FORGOT] Forgot password request successful:', response);
          this.successMessage.set(response.message || 'Password reset instructions sent to your email.');
          this.isLoading.set(false);
        },
        error: (error) => {
          console.error('❌ [FORGOT] Forgot password request failed:', error);
          
          let errorMsg = 'Failed to send reset email. Please try again.';
          if (error.error?.error) {
            errorMsg = error.error.error;
          }
          
          this.errorMessage.set(errorMsg);
          this.isLoading.set(false);
        }
      });
    } else {
      this.errorMessage.set('Please enter your email address first.');
    }
  }

  markFormGroupTouched(formGroup: FormGroup) {
    Object.keys(formGroup.controls).forEach(key => {
      const control = formGroup.get(key);
      control?.markAsTouched();
    });
  }

  getFieldError(formGroup: FormGroup, fieldName: string): string {
    const field = formGroup.get(fieldName);
    if (field?.errors && field.touched) {
      if (field.errors['required']) return `${fieldName} is required`;
      if (field.errors['email']) return 'Please enter a valid email';
      if (field.errors['minlength']) return `Minimum ${field.errors['minlength'].requiredLength} characters required`;
      if (field.errors['pattern']) {
        if (fieldName === 'prn') return 'PRN should be 8-12 alphanumeric characters';
        if (fieldName === 'phone') return 'Please enter a valid 10-digit phone number';
      }
      if (field.errors['passwordMismatch']) return 'Passwords do not match';
    }
    return '';
  }
}

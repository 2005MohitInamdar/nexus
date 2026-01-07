import { Component, signal } from '@angular/core';
import { FormBuilder, FormGroup, Validators, ReactiveFormsModule } from '@angular/forms';
import { CommonModule } from '@angular/common';
import { Router, ActivatedRoute } from '@angular/router';
import { AuthService, CompanyLoginRequest, CompanySignupRequest } from '../../../services/auth.service';

@Component({
  selector: 'app-company-login',
  standalone: true,
  imports: [ReactiveFormsModule, CommonModule],
  templateUrl: './company-login.html',
  styleUrl: './company-login.scss',
})
export class CompanyLogin {
  isLoginMode = signal(true);
  showPassword = signal(false);
  showConfirmPassword = signal(false);
  isLoading = signal(false);
  errorMessage = signal('');
  successMessage = signal('');

  loginForm: FormGroup;
  signupForm: FormGroup;

  industries = [
    'Information Technology',
    'Manufacturing',
    'Finance & Banking',
    'Healthcare & Pharmaceuticals',
    'Consulting',
    'Retail & E-commerce',
    'Telecommunications',
    'Automotive',
    'Energy & Utilities',
    'Real Estate',
    'Media & Entertainment',
    'Education',
    'Government',
    'Non-Profit',
    'Other'
  ];

  constructor(
    private fb: FormBuilder, 
    private router: Router,
    private route: ActivatedRoute,
    private authService: AuthService
  ) {
    this.loginForm = this.fb.group({
      companyId: ['', [Validators.required, Validators.pattern(/^[A-Z0-9]{8,15}$/)]],
      email: ['', [Validators.required, Validators.email]],
      password: ['', [Validators.required, Validators.minLength(6)]],
      rememberMe: [false]
    });

    this.signupForm = this.fb.group({
      companyName: ['', [Validators.required, Validators.minLength(2)]],
      companyId: ['', [Validators.required, Validators.pattern(/^[A-Z0-9]{8,15}$/)]],
      email: ['', [Validators.required, Validators.email]],
      password: ['', [Validators.required, Validators.minLength(6)]],
      confirmPassword: ['', [Validators.required]],
      industry: ['', [Validators.required]],
      contactPersonName: ['', [Validators.required, Validators.minLength(2)]],
      contactPersonPhone: ['', [Validators.pattern(/^[0-9]{10}$/)]],
      companyWebsite: ['', [Validators.pattern(/^https?:\/\/.+\..+/)]],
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
      const loginRequest: CompanyLoginRequest = {
        password: formValue.password,
        rememberMe: formValue.rememberMe || false
      };

      // Add email or companyId based on what's provided
      if (formValue.email && formValue.email.trim()) {
        loginRequest.email = formValue.email.trim();
      } else if (formValue.companyId && formValue.companyId.trim()) {
        loginRequest.companyId = formValue.companyId.trim();
      }

      console.log('🔵 [LOGIN] Attempting company login with:', loginRequest);

      this.authService.companyLogin(loginRequest).subscribe({
        next: (response) => {
          console.log('✅ [LOGIN] Company login successful:', response);
          this.successMessage.set(response.message || 'Login successful! Redirecting...');
          
          setTimeout(() => {
            // Check for return URL from query params or use default dashboard
            const returnUrl = this.route.snapshot.queryParams['returnUrl'] || '/company/dashboard';
            console.log('🔵 [LOGIN] Redirecting to:', returnUrl);
            this.router.navigate([returnUrl]);
          }, 1500);
          
          this.isLoading.set(false);
        },
        error: (error) => {
          console.error('❌ [LOGIN] Company login failed:', error);
          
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
      const signupRequest: CompanySignupRequest = {
        companyName: formValue.companyName.trim(),
        companyId: formValue.companyId.trim().toUpperCase(),
        email: formValue.email.trim().toLowerCase(),
        password: formValue.password,
        confirmPassword: formValue.confirmPassword,
        industry: formValue.industry,
        contactPersonName: formValue.contactPersonName.trim()
      };

      // Add optional fields if provided
      if (formValue.contactPersonPhone && formValue.contactPersonPhone.trim()) {
        signupRequest.contactPersonPhone = formValue.contactPersonPhone.trim();
      }
      if (formValue.companyWebsite && formValue.companyWebsite.trim()) {
        signupRequest.companyWebsite = formValue.companyWebsite.trim();
      }

      console.log('🔵 [SIGNUP] Attempting company signup with:', signupRequest);

      this.authService.companySignup(signupRequest).subscribe({
        next: (response) => {
          console.log('✅ [SIGNUP] Company signup successful:', response);
          this.successMessage.set(response.message || 'Company account created successfully! Please login.');
          
          this.isLoading.set(false);
          
          // Switch to login mode after successful signup
          setTimeout(() => {
            this.isLoginMode.set(true);
            this.signupForm.reset();
          }, 2000);
        },
        error: (error) => {
          console.error('❌ [SIGNUP] Company signup failed:', error);
          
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
      
      console.log('🔵 [FORGOT] Sending company forgot password request for:', email);
      
      this.authService.companyForgotPassword(email.trim()).subscribe({
        next: (response) => {
          console.log('✅ [FORGOT] Company forgot password request successful:', response);
          this.successMessage.set(response.message || 'Password reset instructions sent to your email.');
          this.isLoading.set(false);
        },
        error: (error) => {
          console.error('❌ [FORGOT] Company forgot password request failed:', error);
          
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
      if (field.errors['required']) return `${this.getFieldDisplayName(fieldName)} is required`;
      if (field.errors['email']) return 'Please enter a valid email address';
      if (field.errors['minlength']) return `Minimum ${field.errors['minlength'].requiredLength} characters required`;
      if (field.errors['pattern']) {
        if (fieldName === 'companyId') return 'Company ID should be 8-15 alphanumeric characters';
        if (fieldName === 'contactPersonPhone') return 'Please enter a valid 10-digit phone number';
        if (fieldName === 'companyWebsite') return 'Please enter a valid website URL (e.g., https://example.com)';
      }
      if (field.errors['passwordMismatch']) return 'Passwords do not match';
    }
    return '';
  }

  private getFieldDisplayName(fieldName: string): string {
    const displayNames: { [key: string]: string } = {
      companyName: 'Company name',
      companyId: 'Company ID',
      email: 'Email',
      password: 'Password',
      confirmPassword: 'Confirm password',
      industry: 'Industry',
      contactPersonName: 'Contact person name',
      contactPersonPhone: 'Contact person phone',
      companyWebsite: 'Company website',
      agreeToTerms: 'Terms agreement'
    };
    return displayNames[fieldName] || fieldName;
  }
}
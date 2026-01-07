import { Component, signal } from '@angular/core';
import { FormBuilder, FormGroup, Validators, ReactiveFormsModule, AbstractControl, ValidationErrors } from '@angular/forms';
import { CommonModule } from '@angular/common';
import { Router, ActivatedRoute } from '@angular/router';
import { AuthService, TnpLoginRequest, TnpSignupRequest } from '../../../services/auth.service';

@Component({
  selector: 'app-tnp-login',
  standalone: true,
  imports: [ReactiveFormsModule, CommonModule],
  templateUrl: './tnp-login.html',
  styleUrl: './tnp-login.scss',
})
export class TnpLogin {
  isLoginMode = signal(true);
  showPassword = signal(false);
  showConfirmPassword = signal(false);
  isLoading = signal(false);
  errorMessage = signal('');
  successMessage = signal('');

  loginForm: FormGroup;
  signupForm: FormGroup;

  designations = [
    'Training & Placement Officer (TPO)',
    'Assistant TPO',
    'Placement Coordinator',
    'Career Counselor',
    'Industry Relations Manager',
    'Student Affairs Officer'
  ];

  constructor(
    private fb: FormBuilder, 
    private router: Router,
    private route: ActivatedRoute,
    private authService: AuthService
  ) {
    this.loginForm = this.fb.group({
      email: ['', [Validators.required, Validators.email, this.collegeEmailValidator]],
      employeeId: ['', [Validators.required, Validators.pattern(/^[A-Z0-9]{6,12}$/)]],
      password: ['', [Validators.required, Validators.minLength(6)]],
      rememberMe: [false]
    });

    this.signupForm = this.fb.group({
      fullName: ['', [Validators.required, Validators.minLength(2)]],
      email: ['', [Validators.required, Validators.email, this.collegeEmailValidator]],
      employeeId: ['', [Validators.required, Validators.pattern(/^[A-Z0-9]{6,12}$/)]],
      department: ['', [Validators.required, Validators.minLength(2)]],
      designation: ['', [Validators.required]],
      accessCode: ['', [Validators.required, Validators.minLength(8)]],
      phone: ['', [Validators.pattern(/^[0-9]{10}$/)]],
      officeLocation: [''],
      password: ['', [Validators.required, this.strongPasswordValidator]],
      confirmPassword: ['', [Validators.required]],
      agreeToTerms: [false, [Validators.requiredTrue]]
    }, { validators: this.passwordMatchValidator });
  }

  // Custom validator for college email
  collegeEmailValidator(control: AbstractControl): ValidationErrors | null {
    if (!control.value) return null;
    
    const email = control.value.toLowerCase();
    const validDomains = ['.edu', '.ac.', 'college.', 'university.', 'institute.'];
    
    const isValidDomain = validDomains.some(domain => email.includes(domain));
    
    return isValidDomain ? null : { collegeEmail: true };
  }

  // Enhanced password validator with specific requirements
  strongPasswordValidator(control: AbstractControl): ValidationErrors | null {
    if (!control.value) return null;
    
    const password = control.value;
    const errors: ValidationErrors = {};
    
    // Length check (8-12 characters)
    if (password.length < 8 || password.length > 12) {
      errors['length'] = true;
    }
    
    // Uppercase letter check
    if (!/[A-Z]/.test(password)) {
      errors['uppercase'] = true;
    }
    
    // Number check
    if (!/[0-9]/.test(password)) {
      errors['number'] = true;
    }
    
    // Special character check
    if (!/[!@#$%^&*()_+\-=\[\]{};':"\\|,.<>\/?]/.test(password)) {
      errors['special'] = true;
    }
    
    return Object.keys(errors).length > 0 ? errors : null;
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
      const loginRequest: TnpLoginRequest = {
        password: formValue.password,
        rememberMe: formValue.rememberMe || false
      };

      // Add email or employeeId based on what's provided
      if (formValue.email && formValue.email.trim()) {
        loginRequest.email = formValue.email.trim();
      } else if (formValue.employeeId && formValue.employeeId.trim()) {
        loginRequest.employeeId = formValue.employeeId.trim();
      }

      console.log('🔵 [LOGIN] Attempting TNP login with:', loginRequest);

      this.authService.tnpLogin(loginRequest).subscribe({
        next: (response) => {
          console.log('✅ [LOGIN] TNP login successful:', response);
          this.successMessage.set(response.message || 'Login successful! Redirecting...');
          
          setTimeout(() => {
            // Check for return URL from query params or use default dashboard
            const returnUrl = this.route.snapshot.queryParams['returnUrl'] || '/tnp/dashboard';
            console.log('🔵 [LOGIN] Redirecting to:', returnUrl);
            this.router.navigate([returnUrl]);
          }, 1500);
          
          this.isLoading.set(false);
        },
        error: (error) => {
          console.error('❌ [LOGIN] TNP login failed:', error);
          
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
      const signupRequest: TnpSignupRequest = {
        fullName: formValue.fullName.trim(),
        employeeId: formValue.employeeId.trim().toUpperCase(),
        email: formValue.email.trim().toLowerCase(),
        password: formValue.password,
        confirmPassword: formValue.confirmPassword,
        department: formValue.department.trim(),
        designation: formValue.designation,
        accessCode: formValue.accessCode.trim()
      };

      // Add optional fields if provided
      if (formValue.phone && formValue.phone.trim()) {
        signupRequest.phone = formValue.phone.trim();
      }
      if (formValue.officeLocation && formValue.officeLocation.trim()) {
        signupRequest.officeLocation = formValue.officeLocation.trim();
      }

      console.log('🔵 [SIGNUP] Attempting TNP signup with:', signupRequest);

      this.authService.tnpSignup(signupRequest).subscribe({
        next: (response) => {
          console.log('✅ [SIGNUP] TNP signup successful:', response);
          this.successMessage.set(response.message || 'TNP account created successfully! Please login.');
          
          this.isLoading.set(false);
          
          // Switch to login mode after successful signup
          setTimeout(() => {
            this.isLoginMode.set(true);
            this.signupForm.reset();
          }, 2000);
        },
        error: (error) => {
          console.error('❌ [SIGNUP] TNP signup failed:', error);
          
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
      
      console.log('🔵 [FORGOT] Sending TNP forgot password request for:', email);
      
      this.authService.tnpForgotPassword(email.trim()).subscribe({
        next: (response) => {
          console.log('✅ [FORGOT] TNP forgot password request successful:', response);
          this.successMessage.set(response.message || 'Password reset instructions sent to your email.');
          this.isLoading.set(false);
        },
        error: (error) => {
          console.error('❌ [FORGOT] TNP forgot password request failed:', error);
          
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
      if (field.errors['collegeEmail']) return 'Must be a college-issued email (e.g., @college.edu)';
      if (field.errors['minlength']) return `Minimum ${field.errors['minlength'].requiredLength} characters required`;
      if (field.errors['pattern']) {
        if (fieldName === 'employeeId') return 'Employee ID should be 6-12 alphanumeric characters';
        if (fieldName === 'phone') return 'Please enter a valid 10-digit phone number';
      }
      if (field.errors['passwordMismatch']) return 'Passwords do not match';
      
      // Enhanced password validation errors
      if (field.errors['length']) return 'Password must be 8-12 characters long';
      if (field.errors['uppercase']) return 'Password must contain at least one uppercase letter';
      if (field.errors['number']) return 'Password must contain at least one number';
      if (field.errors['special']) return 'Password must contain at least one special character';
    }
    return '';
  }

  private getFieldDisplayName(fieldName: string): string {
    const displayNames: { [key: string]: string } = {
      fullName: 'Full name',
      email: 'Email',
      employeeId: 'Employee ID',
      department: 'Department',
      designation: 'Designation',
      accessCode: 'Access code',
      phone: 'Phone number',
      officeLocation: 'Office location',
      password: 'Password',
      confirmPassword: 'Confirm password',
      agreeToTerms: 'Terms agreement'
    };
    return displayNames[fieldName] || fieldName;
  }
}
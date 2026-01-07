import { Injectable, Inject, PLATFORM_ID } from '@angular/core';
import { isPlatformBrowser } from '@angular/common';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable, BehaviorSubject } from 'rxjs';
import { tap } from 'rxjs/operators';
import { environment } from '../../environments/environment';

export interface LoginRequest {
  email?: string;
  prn?: string;
  password: string;
  rememberMe?: boolean;
}

export interface CompanyLoginRequest {
  email?: string;
  companyId?: string;
  password: string;
  rememberMe?: boolean;
}

export interface SignupRequest {
  fullName: string;
  prn: string;
  email: string;
  password: string;
  confirmPassword: string;
  phone?: string;
  department?: string;
  year?: string;
  semester?: string;
}

export interface CompanySignupRequest {
  companyName: string;
  companyId: string;
  email: string;
  password: string;
  confirmPassword: string;
  industry: string;
  contactPersonName: string;
  contactPersonPhone?: string;
  companyWebsite?: string;
}

export interface TnpLoginRequest {
  email?: string;
  employeeId?: string;
  password: string;
  rememberMe?: boolean;
}

export interface TnpSignupRequest {
  fullName: string;
  employeeId: string;
  email: string;
  password: string;
  confirmPassword: string;
  department: string;
  designation: string;
  accessCode: string;
  phone?: string;
  officeLocation?: string;
}

export interface AuthResponse {
  message: string;
  token?: string;
  user?: {
    id: number;
    email: string;
    role: string;
    profile: any;
  };
}

export interface User {
  id: number;
  email: string;
  role: string;
  profile: any;
}

@Injectable({
  providedIn: 'root'
})
export class AuthService {
  private apiUrl = environment.apiUrl;
  private currentUserSubject = new BehaviorSubject<User | null>(null);
  public currentUser$ = this.currentUserSubject.asObservable();

  constructor(
    private http: HttpClient,
    @Inject(PLATFORM_ID) private platformId: Object
  ) {
    // Check if user is already logged in (only in browser)
    if (isPlatformBrowser(this.platformId)) {
      this.loadUserFromStorage();
    }
  }

  private getHttpOptions() {
    return {
      headers: new HttpHeaders({
        'Content-Type': 'application/json'
      })
    };
  }

  private getAuthHeaders() {
    const token = this.getToken();
    return {
      headers: new HttpHeaders({
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      })
    };
  }

  // Student Authentication
  studentLogin(loginData: LoginRequest): Observable<AuthResponse> {
    console.log('🔵 [AUTH] Sending login request:', loginData);
    return this.http.post<AuthResponse>(`${this.apiUrl}/student/login`, loginData, this.getHttpOptions())
      .pipe(
        tap(response => {
          console.log('✅ [AUTH] Login response:', response);
          if (response.token && response.user) {
            this.setSession(response.token, response.user);
          }
        })
      );
  }

  studentSignup(signupData: SignupRequest): Observable<AuthResponse> {
    console.log('🔵 [AUTH] Sending signup request:', signupData);
    return this.http.post<AuthResponse>(`${this.apiUrl}/student/signup`, signupData, this.getHttpOptions())
      .pipe(
        tap(response => {
          console.log('✅ [AUTH] Signup response:', response);
        })
      );
  }

  studentForgotPassword(email: string): Observable<AuthResponse> {
    console.log('🔵 [AUTH] Sending forgot password request for:', email);
    return this.http.post<AuthResponse>(`${this.apiUrl}/student/forgot-password`, { email }, this.getHttpOptions())
      .pipe(
        tap(response => {
          console.log('✅ [AUTH] Forgot password response:', response);
        })
      );
  }

  getStudentProfile(): Observable<any> {
    console.log('🔵 [AUTH] Fetching student profile');
    return this.http.get<any>(`${this.apiUrl}/student/profile`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [AUTH] Profile response:', response);
        })
      );
  }

  updateStudentProfile(profileData: any): Observable<any> {
    console.log('🔵 [AUTH] Updating student profile:', profileData);
    return this.http.put<any>(`${this.apiUrl}/student/profile`, profileData, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [AUTH] Profile update response:', response);
        })
      );
  }

  // Company Authentication
  companyLogin(loginData: CompanyLoginRequest): Observable<AuthResponse> {
    console.log('🔵 [AUTH] Sending company login request:', loginData);
    return this.http.post<AuthResponse>(`${this.apiUrl}/company/login`, loginData, this.getHttpOptions())
      .pipe(
        tap(response => {
          console.log('✅ [AUTH] Company login response:', response);
          if (response.token && response.user) {
            this.setSession(response.token, response.user);
          }
        })
      );
  }

  companySignup(signupData: CompanySignupRequest): Observable<AuthResponse> {
    console.log('🔵 [AUTH] Sending company signup request:', signupData);
    return this.http.post<AuthResponse>(`${this.apiUrl}/company/signup`, signupData, this.getHttpOptions())
      .pipe(
        tap(response => {
          console.log('✅ [AUTH] Company signup response:', response);
        })
      );
  }

  companyForgotPassword(email: string): Observable<AuthResponse> {
    console.log('🔵 [AUTH] Sending company forgot password request for:', email);
    return this.http.post<AuthResponse>(`${this.apiUrl}/company/forgot-password`, { email }, this.getHttpOptions())
      .pipe(
        tap(response => {
          console.log('✅ [AUTH] Company forgot password response:', response);
        })
      );
  }

  getCompanyProfile(): Observable<any> {
    console.log('🔵 [AUTH] Fetching company profile');
    return this.http.get<any>(`${this.apiUrl}/company/profile`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [AUTH] Company profile response:', response);
        })
      );
  }

  // TNP Authentication
  tnpLogin(loginData: TnpLoginRequest): Observable<AuthResponse> {
    console.log('🔵 [AUTH] Sending TNP login request:', loginData);
    return this.http.post<AuthResponse>(`${this.apiUrl}/tnp/login`, loginData, this.getHttpOptions())
      .pipe(
        tap(response => {
          console.log('✅ [AUTH] TNP login response:', response);
          if (response.token && response.user) {
            this.setSession(response.token, response.user);
          }
        })
      );
  }

  tnpSignup(signupData: TnpSignupRequest): Observable<AuthResponse> {
    console.log('🔵 [AUTH] Sending TNP signup request:', signupData);
    return this.http.post<AuthResponse>(`${this.apiUrl}/tnp/signup`, signupData, this.getHttpOptions())
      .pipe(
        tap(response => {
          console.log('✅ [AUTH] TNP signup response:', response);
        })
      );
  }

  tnpForgotPassword(email: string): Observable<AuthResponse> {
    console.log('🔵 [AUTH] Sending TNP forgot password request for:', email);
    return this.http.post<AuthResponse>(`${this.apiUrl}/tnp/forgot-password`, { email }, this.getHttpOptions())
      .pipe(
        tap(response => {
          console.log('✅ [AUTH] TNP forgot password response:', response);
        })
      );
  }

  getTnpProfile(): Observable<any> {
    console.log('🔵 [AUTH] Fetching TNP profile');
    return this.http.get<any>(`${this.apiUrl}/tnp/profile`, this.getAuthHeaders())
      .pipe(
        tap(response => {
          console.log('✅ [AUTH] TNP profile response:', response);
        })
      );
  }

  // Health Check
  healthCheck(): Observable<any> {
    return this.http.get<any>(`${this.apiUrl}/health`, this.getHttpOptions());
  }

  // Session Management
  private setSession(token: string, user: User): void {
    if (isPlatformBrowser(this.platformId)) {
      console.log('🔵 [AUTH] Setting user session');
      localStorage.setItem('token', token);
      localStorage.setItem('user', JSON.stringify(user));
    }
    this.currentUserSubject.next(user);
  }

  setReturnUrl(url: string): void {
    if (isPlatformBrowser(this.platformId)) {
      localStorage.setItem('returnUrl', url);
    }
  }

  getReturnUrl(): string | null {
    if (isPlatformBrowser(this.platformId)) {
      return localStorage.getItem('returnUrl');
    }
    return null;
  }

  clearReturnUrl(): void {
    if (isPlatformBrowser(this.platformId)) {
      localStorage.removeItem('returnUrl');
    }
  }

  getDefaultDashboardUrl(role: string): string {
    switch (role) {
      case 'student':
        return '/student/dashboard';
      case 'company':
        return '/company-dashboard';
      case 'tnp':
        return '/tnp/dashboard';
      default:
        return '/';
    }
  }

  private loadUserFromStorage(): void {
    if (!isPlatformBrowser(this.platformId)) {
      return;
    }

    const token = localStorage.getItem('token');
    const userStr = localStorage.getItem('user');
    
    if (token && userStr) {
      try {
        const user = JSON.parse(userStr);
        console.log('🔵 [AUTH] Loaded user from storage:', user);
        this.currentUserSubject.next(user);
      } catch (error) {
        console.error('❌ [AUTH] Error parsing stored user:', error);
        this.logout();
      }
    }
  }

  logout(): void {
    console.log('🔵 [AUTH] Logging out user');
    
    if (isPlatformBrowser(this.platformId)) {
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      localStorage.removeItem('returnUrl');
    }
    
    this.currentUserSubject.next(null);
    
    // Redirect to home page after logout
    // Note: We can't inject Router here due to circular dependency
    // The component calling logout should handle the redirect
  }

  getToken(): string | null {
    if (isPlatformBrowser(this.platformId)) {
      return localStorage.getItem('token');
    }
    return null;
  }

  getCurrentUser(): User | null {
    return this.currentUserSubject.value;
  }

  isLoggedIn(): boolean {
    if (!isPlatformBrowser(this.platformId)) {
      return false;
    }

    const token = this.getToken();
    if (!token) return false;

    try {
      // Check if token is expired (basic check)
      const payload = JSON.parse(atob(token.split('.')[1]));
      const currentTime = Math.floor(Date.now() / 1000);
      
      if (payload.exp < currentTime) {
        console.log('❌ [AUTH] Token expired');
        this.logout();
        return false;
      }
      
      return true;
    } catch (error) {
      console.error('❌ [AUTH] Error checking token:', error);
      this.logout();
      return false;
    }
  }

  isStudent(): boolean {
    const user = this.getCurrentUser();
    return user?.role === 'student';
  }

  isCompany(): boolean {
    const user = this.getCurrentUser();
    return user?.role === 'company';
  }

  isTnp(): boolean {
    const user = this.getCurrentUser();
    return user?.role === 'tnp';
  }

  isSuperAdmin(): boolean {
    const user = this.getCurrentUser();
    return user?.role === 'tnp' && user?.profile?.is_super_admin === true;
  }
}
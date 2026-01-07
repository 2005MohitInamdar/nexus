import { Injectable } from '@angular/core';
import { CanActivate, Router, ActivatedRouteSnapshot, RouterStateSnapshot } from '@angular/router';
import { Observable } from 'rxjs';
import { AuthService } from '../services/auth.service';

@Injectable({
  providedIn: 'root'
})
export class RoleGuard implements CanActivate {

  constructor(
    private authService: AuthService,
    private router: Router
  ) {}

  canActivate(
    route: ActivatedRouteSnapshot,
    state: RouterStateSnapshot
  ): Observable<boolean> | Promise<boolean> | boolean {
    
    console.log('🔵 [ROLE-GUARD] Checking role access for route:', state.url);
    
    // First check if user is authenticated
    if (!this.authService.isLoggedIn()) {
      console.log('❌ [ROLE-GUARD] User not authenticated');
      this.redirectToLogin(state.url);
      return false;
    }

    const currentUser = this.authService.getCurrentUser();
    const userRole = currentUser?.role;
    
    console.log('🔵 [ROLE-GUARD] Current user role:', userRole);
    
    // Get expected roles from route data
    const expectedRoles = route.data['roles'] as Array<string>;
    console.log('🔵 [ROLE-GUARD] Expected roles:', expectedRoles);
    
    // If no roles specified, allow access (just authentication required)
    if (!expectedRoles || expectedRoles.length === 0) {
      console.log('✅ [ROLE-GUARD] No specific roles required, access granted');
      return true;
    }
    
    // Check if user's role is in the expected roles
    if (userRole && expectedRoles.includes(userRole)) {
      console.log('✅ [ROLE-GUARD] Role access granted for:', userRole);
      return true;
    }
    
    // Role access denied
    console.log('❌ [ROLE-GUARD] Role access denied. User role:', userRole, 'Expected:', expectedRoles);
    
    // Redirect to appropriate dashboard or show access denied
    this.handleAccessDenied(userRole, state.url);
    return false;
  }

  private redirectToLogin(attemptedUrl: string): void {
    console.log('🔵 [ROLE-GUARD] Redirecting to login, attempted URL:', attemptedUrl);
    
    if (attemptedUrl.includes('/student')) {
      this.router.navigate(['/student-login'], { queryParams: { returnUrl: attemptedUrl } });
    } else if (attemptedUrl.includes('/company')) {
      this.router.navigate(['/company-login'], { queryParams: { returnUrl: attemptedUrl } });
    } else if (attemptedUrl.includes('/tnp')) {
      this.router.navigate(['/tnp-login'], { queryParams: { returnUrl: attemptedUrl } });
    } else {
      this.router.navigate(['/']);
    }
  }

  private handleAccessDenied(userRole: string | undefined, attemptedUrl: string): void {
    console.log('🔵 [ROLE-GUARD] Handling access denied for role:', userRole);
    
    // Redirect user to their appropriate dashboard
    switch (userRole) {
      case 'student':
        console.log('🔄 [ROLE-GUARD] Redirecting student to student dashboard');
        this.router.navigate(['/student/dashboard']);
        break;
      case 'company':
        console.log('🔄 [ROLE-GUARD] Redirecting company to company dashboard');
        this.router.navigate(['/company-dashboard']);
        break;
      case 'tnp':
        console.log('🔄 [ROLE-GUARD] Redirecting TNP to TNP dashboard');
        this.router.navigate(['/tnp/dashboard']);
        break;
      default:
        console.log('🔄 [ROLE-GUARD] Unknown role, redirecting to home');
        this.router.navigate(['/']);
        break;
    }
    
    // You could also show a toast/alert message here
    // Example: this.toastr.error('Access denied. You don\'t have permission to access this page.');
  }
}
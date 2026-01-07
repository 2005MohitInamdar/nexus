import { Injectable } from '@angular/core';
import { CanActivate, Router, ActivatedRouteSnapshot, RouterStateSnapshot } from '@angular/router';
import { Observable } from 'rxjs';
import { AuthService } from '../services/auth.service';

@Injectable({
  providedIn: 'root'
})
export class AuthGuard implements CanActivate {

  constructor(
    private authService: AuthService,
    private router: Router
  ) {}

  canActivate(
    route: ActivatedRouteSnapshot,
    state: RouterStateSnapshot
  ): Observable<boolean> | Promise<boolean> | boolean {
    
    console.log('🔵 [AUTH-GUARD] Checking authentication for route:', state.url);
    
    // Check if user is logged in
    if (this.authService.isLoggedIn()) {
      const currentUser = this.authService.getCurrentUser();
      console.log('✅ [AUTH-GUARD] User is authenticated:', currentUser?.email);
      return true;
    }

    // User is not authenticated
    console.log('❌ [AUTH-GUARD] User not authenticated, redirecting to login');
    
    // Store the attempted URL for redirecting after login
    const returnUrl = state.url;
    console.log('🔵 [AUTH-GUARD] Storing return URL:', returnUrl);
    
    // Redirect to appropriate login page based on the attempted route
    if (state.url.includes('/student')) {
      this.router.navigate(['/student-login'], { queryParams: { returnUrl } });
    } else if (state.url.includes('/company')) {
      this.router.navigate(['/company-login'], { queryParams: { returnUrl } });
    } else if (state.url.includes('/tnp')) {
      this.router.navigate(['/tnp-login'], { queryParams: { returnUrl } });
    } else {
      // Default to start page
      this.router.navigate(['/'], { queryParams: { returnUrl } });
    }
    
    return false;
  }
}
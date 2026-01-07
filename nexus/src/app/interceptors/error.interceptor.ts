import { Injectable } from '@angular/core';
import { HttpInterceptor, HttpRequest, HttpHandler, HttpEvent, HttpErrorResponse } from '@angular/common/http';
import { Observable, throwError } from 'rxjs';
import { catchError } from 'rxjs/operators';
import { AuthService } from '../services/auth.service';

@Injectable()
export class ErrorInterceptor implements HttpInterceptor {
  
  constructor(private authService: AuthService) {}

  intercept(request: HttpRequest<any>, next: HttpHandler): Observable<HttpEvent<any>> {
    return next.handle(request).pipe(
      catchError((error: HttpErrorResponse) => {
        console.error('🔴 [HTTP ERROR]', error);

        // Handle specific error cases
        if (error.status === 401) {
          // Unauthorized - token might be expired
          console.log('🔴 [HTTP ERROR] Unauthorized - logging out user');
          this.authService.logout();
        }

        if (error.status === 0) {
          // Network error - backend might be down
          console.log('🔴 [HTTP ERROR] Network error - backend might be down');
        }

        return throwError(() => error);
      })
    );
  }
}
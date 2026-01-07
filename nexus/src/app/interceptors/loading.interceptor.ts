import { Injectable } from '@angular/core';
import { HttpInterceptor, HttpRequest, HttpHandler, HttpEvent } from '@angular/common/http';
import { Observable } from 'rxjs';
import { finalize } from 'rxjs/operators';

@Injectable()
export class LoadingInterceptor implements HttpInterceptor {
  private activeRequests = 0;

  intercept(request: HttpRequest<any>, next: HttpHandler): Observable<HttpEvent<any>> {
    this.activeRequests++;
    console.log(`🔵 [HTTP] Request started: ${request.method} ${request.url} (Active: ${this.activeRequests})`);

    return next.handle(request).pipe(
      finalize(() => {
        this.activeRequests--;
        console.log(`🔵 [HTTP] Request completed: ${request.method} ${request.url} (Active: ${this.activeRequests})`);
      })
    );
  }
}
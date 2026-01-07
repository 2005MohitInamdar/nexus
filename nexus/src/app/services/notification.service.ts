import { Injectable, signal, Inject, PLATFORM_ID } from '@angular/core';
import { isPlatformBrowser } from '@angular/common';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Observable, interval } from 'rxjs';
import { tap, switchMap, startWith } from 'rxjs/operators';
import { environment } from '../../environments/environment';

export interface Notification {
  id: number;
  type: 'job_posted' | 'job_updated' | 'new_applicant' | 'applicant_shortlisted' | 'applicant_rejected' | 'deadline_approaching' | 'profile_updated' | 'system';
  title: string;
  message: string;
  related_id?: number;
  related_type?: string;
  is_read: boolean;
  created_at: string;
}

@Injectable({
  providedIn: 'root'
})
export class NotificationService {
  private apiUrl = environment.apiUrl;
  
  // Signals for reactive state management
  notifications = signal<Notification[]>([]);
  unreadCount = signal<number>(0);
  isLoading = signal<boolean>(false);

  constructor(
    private http: HttpClient,
    @Inject(PLATFORM_ID) private platformId: Object
  ) {}

  private getAuthHeaders() {
    let token = '';
    if (isPlatformBrowser(this.platformId)) {
      token = localStorage.getItem('token') || '';
    }
    return {
      headers: new HttpHeaders({
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${token}`
      })
    };
  }

  // Get all notifications
  getNotifications(): Observable<{ notifications: Notification[], unread_count: number }> {
    console.log('🔵 [NOTIFICATION-SERVICE] Fetching notifications');
    return this.http.get<{ notifications: Notification[], unread_count: number }>(
      `${this.apiUrl}/notifications`,
      this.getAuthHeaders()
    ).pipe(
      tap(response => {
        console.log('✅ [NOTIFICATION-SERVICE] Notifications response:', response);
        this.notifications.set(response.notifications);
        this.unreadCount.set(response.unread_count);
      })
    );
  }

  // Mark notification as read
  markAsRead(notificationId: number): Observable<any> {
    console.log('🔵 [NOTIFICATION-SERVICE] Marking notification as read:', notificationId);
    return this.http.patch<any>(
      `${this.apiUrl}/notifications/${notificationId}/read`,
      {},
      this.getAuthHeaders()
    ).pipe(
      tap(() => {
        console.log('✅ [NOTIFICATION-SERVICE] Notification marked as read');
        // Update local state
        const currentNotifications = this.notifications();
        const updatedNotifications = currentNotifications.map(n => 
          n.id === notificationId ? { ...n, is_read: true } : n
        );
        this.notifications.set(updatedNotifications);
        this.unreadCount.set(this.unreadCount() - 1);
      })
    );
  }

  // Mark all notifications as read
  markAllAsRead(): Observable<any> {
    console.log('🔵 [NOTIFICATION-SERVICE] Marking all notifications as read');
    return this.http.patch<any>(
      `${this.apiUrl}/notifications/read-all`,
      {},
      this.getAuthHeaders()
    ).pipe(
      tap(() => {
        console.log('✅ [NOTIFICATION-SERVICE] All notifications marked as read');
        // Update local state
        const currentNotifications = this.notifications();
        const updatedNotifications = currentNotifications.map(n => ({ ...n, is_read: true }));
        this.notifications.set(updatedNotifications);
        this.unreadCount.set(0);
      })
    );
  }

  // Delete notification
  deleteNotification(notificationId: number): Observable<any> {
    console.log('🔵 [NOTIFICATION-SERVICE] Deleting notification:', notificationId);
    return this.http.delete<any>(
      `${this.apiUrl}/notifications/${notificationId}`,
      this.getAuthHeaders()
    ).pipe(
      tap(() => {
        console.log('✅ [NOTIFICATION-SERVICE] Notification deleted');
        // Update local state
        const currentNotifications = this.notifications();
        const notification = currentNotifications.find(n => n.id === notificationId);
        const updatedNotifications = currentNotifications.filter(n => n.id !== notificationId);
        this.notifications.set(updatedNotifications);
        if (notification && !notification.is_read) {
          this.unreadCount.set(this.unreadCount() - 1);
        }
      })
    );
  }

  // Start polling for new notifications (every 30 seconds)
  startPolling(): Observable<{ notifications: Notification[], unread_count: number }> {
    return interval(30000).pipe(
      startWith(0),
      switchMap(() => this.getNotifications())
    );
  }

  // Get notification icon based on type
  getNotificationIcon(type: string): string {
    switch (type) {
      case 'job_posted':
        return '📝';
      case 'job_updated':
        return '✏️';
      case 'new_applicant':
        return '👤';
      case 'applicant_shortlisted':
        return '✅';
      case 'applicant_rejected':
        return '❌';
      case 'deadline_approaching':
        return '⏰';
      case 'profile_updated':
        return '👔';
      case 'system':
        return '🔔';
      default:
        return '📢';
    }
  }

  // Get time ago string
  getTimeAgo(dateString: string): string {
    const date = new Date(dateString);
    const now = new Date();
    const seconds = Math.floor((now.getTime() - date.getTime()) / 1000);

    if (seconds < 60) return 'Just now';
    if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
    if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`;
    if (seconds < 604800) return `${Math.floor(seconds / 86400)}d ago`;
    return date.toLocaleDateString();
  }
}

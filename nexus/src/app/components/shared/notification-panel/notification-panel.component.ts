import { Component, OnInit, OnDestroy, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';
import { NotificationService, Notification } from '../../../services/notification.service';
import { ClickOutsideDirective } from '../../../directives/click-outside.directive';
import { Subscription } from 'rxjs';

@Component({
  selector: 'app-notification-panel',
  standalone: true,
  imports: [CommonModule, ClickOutsideDirective],
  templateUrl: './notification-panel.component.html',
  styleUrl: './notification-panel.component.scss'
})
export class NotificationPanelComponent implements OnInit, OnDestroy {
  isOpen = signal(false);
  private pollingSubscription?: Subscription;

  constructor(
    public notificationService: NotificationService,
    private router: Router
  ) {}

  ngOnInit(): void {
    // Load initial notifications
    this.notificationService.getNotifications().subscribe();

    // Start polling for new notifications
    this.pollingSubscription = this.notificationService.startPolling().subscribe();
  }

  ngOnDestroy(): void {
    // Stop polling when component is destroyed
    if (this.pollingSubscription) {
      this.pollingSubscription.unsubscribe();
    }
  }

  togglePanel(): void {
    this.isOpen.set(!this.isOpen());
  }

  closePanel(): void {
    this.isOpen.set(false);
  }

  onNotificationClick(notification: Notification): void {
    // Mark as read
    if (!notification.is_read) {
      this.notificationService.markAsRead(notification.id).subscribe();
    }

    // Navigate to related page if applicable
    if (notification.related_type === 'job' && notification.related_id) {
      this.router.navigate(['/company/jobs', notification.related_id, 'applications']);
    }

    this.closePanel();
  }

  onMarkAllAsRead(): void {
    this.notificationService.markAllAsRead().subscribe();
  }

  onDeleteNotification(event: Event, notificationId: number): void {
    event.stopPropagation();
    this.notificationService.deleteNotification(notificationId).subscribe();
  }

  getNotificationIcon(type: string): string {
    return this.notificationService.getNotificationIcon(type);
  }

  getTimeAgo(dateString: string): string {
    return this.notificationService.getTimeAgo(dateString);
  }
}

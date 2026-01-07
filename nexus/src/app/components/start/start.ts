import { Component } from '@angular/core';
import { Router } from '@angular/router';

@Component({
  selector: 'app-start',
  standalone: true,
  imports: [],
  templateUrl: './start.html',
  styleUrl: './start.scss',
})
export class Start {
  constructor(private router: Router) {}

  navigateToStudent() {
    this.router.navigate(['/student-login']);
  }

  navigateToCompany() {
    this.router.navigate(['/company-login']);
  }

  navigateToTnP() {
    this.router.navigate(['/tnp-login']);
  }
}

import { Routes } from '@angular/router';
import { CompanyDashboard } from './company-dashboard/company-dashboard';
import { JobCreateComponent } from './job-create/job-create.component';
import { JobApplicantsComponent } from './job-applicants/job-applicants.component';
import { CompanyProfileComponent } from './company-profile/company-profile.component';
import { ATSResultsComponent } from './ats-results/ats-results.component';

export const companyRoutes: Routes = [
  { path: '', redirectTo: 'dashboard', pathMatch: 'full' },
  { path: 'dashboard', component: CompanyDashboard },
  { path: 'job/create', component: JobCreateComponent },
  { path: 'job/edit/:jobId', component: JobCreateComponent },
  { path: 'jobs/:jobId/applications', component: JobApplicantsComponent },
  { path: 'jobs/:jobId/ats-results/:batchId', component: ATSResultsComponent },
  { path: 'profile', component: CompanyProfileComponent }
];
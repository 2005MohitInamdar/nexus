import { Routes } from '@angular/router';
import { TnpDashboard } from './tnp-dashboard/tnp-dashboard';
import { AuthGuard, RoleGuard } from '../guards';
import { ATSResultsComponent } from '../company/ats-results/ats-results.component';

export const tnpRoutes: Routes = [
  {
    path: '',
    redirectTo: 'dashboard',
    pathMatch: 'full'
  },
  {
    path: 'dashboard',
    component: TnpDashboard,
    canActivate: [AuthGuard, RoleGuard],
    data: { roles: ['tnp'] }
  },
  {
    path: 'jobs/:jobId/ats-results/:batchId',
    component: ATSResultsComponent,
    canActivate: [AuthGuard, RoleGuard],
    data: { roles: ['tnp'] }
  }
  // TODO: Add TNP profile component when created
  // {
  //   path: 'profile',
  //   component: TnpProfileComponent,
  //   canActivate: [AuthGuard, RoleGuard],
  //   data: { roles: ['tnp'] }
  // }
];
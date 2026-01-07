import { Routes } from '@angular/router';
import { Start } from './components/start/start';
import { StudentLogin } from './components/login/student-login/student-login';
import { CompanyLogin } from './components/login/company-login/company-login';
import { TnpLogin } from './components/login/tnp-login/tnp-login';
import { StudentDashboard } from './student/student-dashboard/student-dashboard';
import { AuthGuard, RoleGuard } from './guards';

export const routes: Routes = [
  // Public routes
  { path: '', component: Start },
  { path: 'student-login', component: StudentLogin },
  { path: 'company-login', component: CompanyLogin },
  { path: 'tnp-login', component: TnpLogin },

  // Protected Student routes - Load student module
  {
    path: 'student',
    loadChildren: () => import('./student/student.routes').then(m => m.studentRoutes),
    canActivate: [AuthGuard, RoleGuard],
    data: { roles: ['student'] }
  },

  // Redirect student-dashboard to student/dashboard for backward compatibility
  {
    path: 'student-dashboard',
    redirectTo: 'student/dashboard',
    pathMatch: 'full'
  },

  // Protected Company routes - Load company module
  {
    path: 'company',
    loadChildren: () => import('./company/company.routes').then(m => m.companyRoutes),
    canActivate: [AuthGuard, RoleGuard],
    data: { roles: ['company'] }
  },

  // Protected TNP routes - Load TNP module
  {
    path: 'tnp',
    loadChildren: () => import('./tnp/tnp.routes').then(m => m.tnpRoutes),
    canActivate: [AuthGuard, RoleGuard],
    data: { roles: ['tnp'] }
  },

  // Redirect tnp-dashboard to tnp/dashboard for backward compatibility
  {
    path: 'tnp-dashboard',
    redirectTo: 'tnp/dashboard',
    pathMatch: 'full'
  },

  // Wildcard route - must be last
  { path: '**', redirectTo: '' }
];

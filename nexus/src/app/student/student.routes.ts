import { Routes } from '@angular/router';
import { StudentDashboard } from './student-dashboard/student-dashboard';
import { ResumeManagement } from './resume-management/resume-management';
import { AIRoadmap } from './ai-roadmap/ai-roadmap';
import { PlacementOpportunities } from './placement-opportunities/placement-opportunities';
import { MockInterviewComponent } from './mock-interview/mock-interview';
import { StudentProfileComponent } from './student-profile/student-profile';
import { OpportunityDetailsComponent } from './opportunity-details/opportunity-details';
import { AuthGuard, RoleGuard } from '../guards';

export const studentRoutes: Routes = [
  {
    path: '',
    redirectTo: 'dashboard',
    pathMatch: 'full'
  },
  {
    path: 'dashboard',
    component: StudentDashboard,
    canActivate: [AuthGuard, RoleGuard],
    data: { roles: ['student'] }
  },
  {
    path: 'opportunities',
    component: PlacementOpportunities,
    canActivate: [AuthGuard, RoleGuard],
    data: { roles: ['student'] }
  },
  {
    path: 'opportunity/:id',
    component: OpportunityDetailsComponent,
    canActivate: [AuthGuard, RoleGuard],
    data: { roles: ['student'] }
  },
  {
    path: 'resume',
    component: ResumeManagement,
    canActivate: [AuthGuard, RoleGuard],
    data: { roles: ['student'] }
  },
  {
    path: 'roadmap',
    component: AIRoadmap,
    canActivate: [AuthGuard, RoleGuard],
    data: { roles: ['student'] }
  },
  {
    path: 'interview',
    component: MockInterviewComponent,
    canActivate: [AuthGuard, RoleGuard],
    data: { roles: ['student'] }
  },
  {
    path: 'profile',
    component: StudentProfileComponent,
    canActivate: [AuthGuard, RoleGuard],
    data: { roles: ['student'] }
  }
];
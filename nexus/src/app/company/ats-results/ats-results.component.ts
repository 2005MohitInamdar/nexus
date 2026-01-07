import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { CompanyService, ATSResult, ATSBatchResult } from '../../services/company.service';
import { TnpService } from '../../services/tnp.service';
import * as XLSX from 'xlsx';

@Component({
  selector: 'app-ats-results',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './ats-results.component.html',
  styleUrl: './ats-results.component.scss'
})
export class ATSResultsComponent implements OnInit {
  jobId = signal<number>(0);
  batchId = signal<string>('');
  jobTitle = signal<string>('');
  companyName = signal<string>('');
  
  atsResults = signal<ATSResult[]>([]);
  atsSummary = signal<ATSBatchResult | null>(null);
  isLoading = signal(true);
  isExporting = signal(false);
  errorMessage = signal('');

  constructor(
    private route: ActivatedRoute,
    private router: Router,
    private companyService: CompanyService,
    private tnpService: TnpService
  ) {}

  ngOnInit(): void {
    this.route.params.subscribe(params => {
      this.jobId.set(+params['jobId']);
      this.batchId.set(params['batchId']);
      this.loadATSResults();
    });
  }

  loadATSResults(): void {
    this.isLoading.set(true);
    
    // Determine which service to use based on current URL
    const currentUrl = this.router.url;
    const service = currentUrl.includes('/tnp/') ? this.tnpService : this.companyService;
    
    service.getATSResults(this.jobId(), this.batchId()).subscribe({
      next: (response) => {
        this.atsResults.set(response.detailed_results);
        this.atsSummary.set(response.summary);
        this.jobTitle.set(response.summary.job_title);
        this.companyName.set(response.summary.company_name);
        this.isLoading.set(false);
      },
      error: (error) => {
        console.error('Error loading ATS results:', error);
        this.errorMessage.set('Failed to load ATS results');
        this.isLoading.set(false);
      }
    });
  }

  onBack(): void {
    // Check if we came from TNP or Company based on current URL
    const currentUrl = this.router.url;
    if (currentUrl.includes('/tnp/')) {
      // Navigate back to TNP dashboard
      this.router.navigate(['/tnp/dashboard']);
    } else {
      // Navigate back to company job applicants
      this.router.navigate(['/company/job', this.jobId(), 'applicants']);
    }
  }

  getSortedATSResults(): ATSResult[] {
    return [...this.atsResults()].sort((a, b) => a.rank - b.rank);
  }

  formatScore(score: number): string {
    return score ? score.toFixed(1) : '0.0';
  }

  getScoreClass(score: number): string {
    if (score >= 80) return 'score-excellent';
    if (score >= 60) return 'score-good';
    if (score >= 40) return 'score-average';
    return 'score-poor';
  }

  getATSStatusBadgeClass(status: string): string {
    switch (status.toLowerCase()) {
      case 'qualified':
        return 'ats-status-qualified';
      case 'shortlisted':
        return 'ats-status-shortlisted';
      case 'selected':
        return 'ats-status-selected';
      case 'rejected':
        return 'ats-status-rejected';
      default:
        return 'ats-status-pending';
    }
  }

  trackByATSResult(index: number, result: ATSResult): number {
    return result.student_id;
  }

  exportResults(): void {
    if (this.isExporting()) return;
    
    try {
      this.isExporting.set(true);
      
      const results = this.getSortedATSResults();
      const summary = this.atsSummary();
      
      if (!results.length || !summary) {
        alert('No data available to export');
        this.isExporting.set(false);
        return;
      }

      // Create workbook
      const workbook = XLSX.utils.book_new();

      // Summary Sheet
      const summaryData = [
        ['ATS Analysis Summary'],
        [''],
        ['Job Title', summary.job_title],
        ['Company', summary.company_name],
        ['Batch ID', this.batchId()],
        ['Analysis Date', this.formatDateForExport()],
        [''],
        ['Statistics'],
        ['Total Candidates', (summary.processing_summary?.total_candidates || results.length).toString()],
        ['Qualified Candidates', this.getQualifiedCount().toString()],
        ['Rejected Candidates', this.getRejectedCount().toString()],
        ['Average Score', this.formatScore(this.getAverageScore())],
        ['Processing Time (seconds)', this.formatScore(summary.processing_summary?.processing_time || 0)]
      ];

      const summarySheet = XLSX.utils.aoa_to_sheet(summaryData);
      XLSX.utils.book_append_sheet(workbook, summarySheet, 'Summary');

      // Detailed Results Sheet
      const detailedData = [
        [
          'Rank',
          'Student Name',
          'Student ID',
          'Overall Score',
          'ATS Status',
          'Numeric Match Status',
          'Numeric Score (%)',
          'AI Overall Score',
          'Skills Match Score',
          'Experience Relevance',
          'Cultural Fit Score',
          'Recommendation',
          'Rejection Reasons'
        ]
      ];

      results.forEach(result => {
        detailedData.push([
          result.rank.toString(),
          result.student_name,
          result.student_id.toString(),
          this.formatScore(result.final_score),
          result.ats_status,
          result.numeric_evaluation?.passed ? 'PASS' : 'FAIL',
          this.formatScore(result.numeric_evaluation?.overall_numeric_score || 0),
          this.formatScore(result.ai_evaluation?.overall_ai_score || 0),
          this.formatScore(result.ai_evaluation?.skills_match_score || 0),
          this.formatScore(result.ai_evaluation?.experience_relevance || 0),
          this.formatScore(result.ai_evaluation?.cultural_fit_score || 0),
          result.recommendation || 'N/A',
          result.numeric_evaluation?.rejection_reasons?.join('; ') || 'None'
        ]);
      });

      const detailedSheet = XLSX.utils.aoa_to_sheet(detailedData);
      
      // Auto-size columns
      const colWidths = [
        { wch: 6 },   // Rank
        { wch: 20 },  // Student Name
        { wch: 12 },  // Student ID
        { wch: 12 },  // Overall Score
        { wch: 12 },  // ATS Status
        { wch: 15 },  // Numeric Match Status
        { wch: 15 },  // Numeric Score
        { wch: 15 },  // AI Overall Score
        { wch: 15 },  // Skills Match Score
        { wch: 18 },  // Experience Relevance
        { wch: 15 },  // Cultural Fit Score
        { wch: 30 },  // Recommendation
        { wch: 40 }   // Rejection Reasons
      ];
      detailedSheet['!cols'] = colWidths;

      XLSX.utils.book_append_sheet(workbook, detailedSheet, 'Detailed Results');

      // Top Candidates Sheet
      const topCandidates = this.getTopCandidates();
      const topCandidatesData = [
        ['Top 5 Candidates'],
        [''],
        ['Rank', 'Student Name', 'Student ID', 'Overall Score', 'ATS Status', 'Recommendation']
      ];

      topCandidates.forEach(candidate => {
        topCandidatesData.push([
          candidate.rank.toString(),
          candidate.student_name,
          candidate.student_id.toString(),
          this.formatScore(candidate.final_score),
          candidate.ats_status,
          candidate.recommendation || 'N/A'
        ]);
      });

      const topCandidatesSheet = XLSX.utils.aoa_to_sheet(topCandidatesData);
      topCandidatesSheet['!cols'] = [
        { wch: 6 },   // Rank
        { wch: 20 },  // Student Name
        { wch: 12 },  // Student ID
        { wch: 12 },  // Overall Score
        { wch: 12 },  // ATS Status
        { wch: 30 }   // Recommendation
      ];
      XLSX.utils.book_append_sheet(workbook, topCandidatesSheet, 'Top Candidates');

      // Generate filename
      const jobTitle = summary.job_title.replace(/[^a-zA-Z0-9]/g, '_');
      const date = new Date().toISOString().split('T')[0];
      const filename = `ATS_Results_${jobTitle}_${date}.xlsx`;

      // Save file
      XLSX.writeFile(workbook, filename);
      
      console.log('✅ ATS results exported successfully:', filename);
      
      // Show success message
      const successMsg = document.createElement('div');
      successMsg.className = 'export-success-message';
      successMsg.innerHTML = `
        <div style="
          position: fixed;
          top: 20px;
          right: 20px;
          background: #10b981;
          color: white;
          padding: 12px 20px;
          border-radius: 8px;
          box-shadow: 0 4px 12px rgba(0,0,0,0.15);
          z-index: 10000;
          font-family: system-ui, -apple-system, sans-serif;
          font-size: 14px;
          font-weight: 500;
        ">
          ✅ Excel file exported successfully!
        </div>
      `;
      document.body.appendChild(successMsg);
      
      setTimeout(() => {
        if (document.body.contains(successMsg)) {
          document.body.removeChild(successMsg);
        }
      }, 3000);

    } catch (error) {
      console.error('Error exporting ATS results:', error);
      alert('Failed to export results. Please try again.');
    } finally {
      this.isExporting.set(false);
    }
  }

  printResults(): void {
    window.print();
  }

  getTopCandidates(): ATSResult[] {
    return this.getSortedATSResults().slice(0, 5);
  }

  getQualifiedCount(): number {
    return this.atsResults().filter(r => r.ats_status.toLowerCase() === 'qualified').length;
  }

  getRejectedCount(): number {
    return this.atsResults().filter(r => r.ats_status.toLowerCase() === 'rejected').length;
  }

  getAverageScore(): number {
    const results = this.atsResults();
    if (results.length === 0) return 0;
    const total = results.reduce((sum, r) => sum + r.final_score, 0);
    return total / results.length;
  }

  private formatDateForExport(): string {
    const now = new Date();
    return now.toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  }
}
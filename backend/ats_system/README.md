# Hybrid ATS System 🚀

A sophisticated Applicant Tracking System that combines **hard-coded numeric filtering** with **AI-powered qualitative analysis** using **DeepSeek R1** and **LangGraph** orchestration.

## 🎯 System Architecture

### Clean Separation Approach
- **Numeric Filter (30% weight)**: Pure mathematical comparisons ONLY
- **AI Analysis (70% weight)**: ALL string-based and contextual evaluation
- **LangGraph Orchestration**: State-managed workflow pipeline

### Technology Stack
- **AI Model**: DeepSeek R1 via OpenRouter API
- **Workflow**: LangGraph for state management
- **Backend**: Python Flask integration
- **Frontend**: Angular TypeScript

## 📊 Processing Pipeline

```
Input: Job Criteria + Candidate Applications
    ↓
1. Initialize Batch
    ↓
2. Numeric Filtering (Hard-coded - NUMBERS ONLY)
   - CGPA validation (50% weight)
   - Passing year check (30% weight)
   - Academic standing (20% weight)
    ↓
3. AI Analysis (DeepSeek R1 - ALL STRINGS)
   - Department eligibility (25% weight) ← MOVED FROM NUMERIC
   - Skills matching (35% weight)
   - Experience relevance (25% weight)
   - Cultural fit assessment (15% weight)
    ↓
4. Scoring & Ranking
   - Combined score: 30% numeric + 70% AI
   - Status determination
   - Candidate ranking
    ↓
5. Finalize Results
   - Database updates
   - Statistics generation
   - Report creation
    ↓
Output: Ranked candidates with detailed analysis
```

## 🔧 Clean Separation Logic

### 🔢 **Numeric Filter (Hard-coded)**
**ONLY handles pure mathematical comparisons:**
- `student_cgpa >= minimum_cgpa`
- `student_year == required_year` (with ±2 year tolerance)
- `semester <= year * 2` (academic progression check)

**NO string processing, NO fuzzy matching, NO interpretation**

### 🤖 **AI Analysis (DeepSeek R1)**
**Handles ALL string-based and contextual evaluation:**
- **Department Eligibility**: "Is Computer Science eligible for Software Engineer?"
- **Skills Matching**: "Do Python + React match JavaScript + Node.js requirements?"
- **Experience Relevance**: "Is this e-commerce project relevant for backend role?"
- **Cultural Fit**: "Does this resume show teamwork and communication skills?"

**The AI understands context, synonyms, and semantic relationships**

## 🔧 Installation & Setup

### 1. Install Dependencies
```bash
cd backend
pip install -r requirements_ats.txt
```

### 2. Configure Environment
Add to your `.env` file:
```env
OPENROUTER_API_KEY=your_openrouter_api_key_here
```

### 3. Run Setup Script
```bash
python setup_ats.py
```

### 4. Verify Installation
The setup script will:
- Install required packages
- Validate configuration
- Test system functionality
- Display configuration summary

## 🎮 Usage

### From T&P Dashboard
1. Navigate to T&P Dashboard
2. Click on any job posting
3. View applicants list
4. Click **"Start ATS"** button
5. Wait for processing completion
6. View ranked results with AI insights

### API Endpoints

#### Start ATS Processing
```http
POST /api/tnp/job/{job_id}/ats/start
Authorization: Bearer {tnp_token}
```

**Response:**
```json
{
  "message": "ATS processing completed successfully",
  "batch_id": "uuid-batch-id",
  "summary": {
    "job_title": "Software Engineer",
    "total_candidates": 25,
    "qualified_candidates": 15,
    "processing_time": 45.2,
    "top_candidates": [...],
    "status_distribution": {...}
  }
}
```

#### Get Detailed Results
```http
GET /api/tnp/job/{job_id}/ats/results/{batch_id}
Authorization: Bearer {tnp_token}
```

## 📈 Scoring System

### Numeric Filter (30% Total Weight) - PURE MATH ONLY
- **CGPA Score (50%)**: Direct comparison: `student_cgpa >= minimum_cgpa`
- **Passing Year (30%)**: Exact matching: `student_year == required_year` (±2 tolerance)
- **Academic Standing (20%)**: Progression check: `semester <= year * 2`

### AI Analysis (70% Total Weight) - ALL STRING PROCESSING
- **Department Eligibility (25%)**: Semantic matching of department names and relevance
- **Skills Matching (35%)**: Contextual analysis of technical skills alignment
- **Experience Relevance (25%)**: Project and work experience evaluation
- **Cultural Fit (15%)**: Soft skills and company culture alignment

### Final Score Calculation
```
Step 1: Calculate Numeric Score (0-100) - PURE MATH
Numeric = (CGPA×0.5) + (Year×0.3) + (Academic×0.2)

Step 2: Get AI Score from DeepSeek R1 (0-100) - ALL STRINGS
AI = (Department×0.25) + (Skills×0.35) + (Experience×0.25) + (Culture×0.15)

Step 3: Combine with weights
Final Score = (Numeric × 0.3) + (AI × 0.7)
```

### Status Determination
- **Shortlisted**: Score ≥ 85 + High AI confidence
- **Qualified**: Score ≥ 70 + Medium AI confidence
- **Rejected**: Failed numeric criteria or low scores

## 🤖 AI Analysis Features

### DeepSeek R1 Capabilities
- **Advanced Reasoning**: Multi-step analysis of candidate profiles
- **Contextual Understanding**: Semantic matching beyond keyword search
- **Confidence Scoring**: AI provides confidence levels for decisions
- **Detailed Insights**: Strengths, weaknesses, and recommendations

### Analysis Dimensions
1. **Technical Skills**
   - Direct skill matching
   - Transferable skills identification
   - Learning potential assessment

2. **Experience Quality**
   - Project relevance evaluation
   - Practical application assessment
   - Industry experience weighting

3. **Cultural Alignment**
   - Communication indicators
   - Leadership potential
   - Team collaboration fit

## 📊 Results & Analytics

### Candidate Results
Each candidate receives:
- **Final Score** (0-100)
- **Rank** (1 to N)
- **ATS Status** (Shortlisted/Qualified/Rejected)
- **AI Recommendation** with confidence level
- **Detailed Breakdown** of numeric and AI scores
- **Strengths & Weaknesses** identified by AI

### Batch Statistics
- Processing time and efficiency metrics
- Score distribution analysis
- Status breakdown (qualified vs rejected)
- Pipeline conversion rates
- Top candidate highlights

## ⚙️ Configuration

### Scoring Weights
Customize in `ats_config.py`:
```python
# Overall weights
NUMERIC_WEIGHT = 0.4  # 40% for hard-coded criteria
AI_WEIGHT = 0.6       # 60% for AI analysis

# Numeric filter weights
CGPA_WEIGHT = 0.30
DEPARTMENT_WEIGHT = 0.25
YEAR_WEIGHT = 0.25
ACADEMIC_WEIGHT = 0.20

# AI analysis weights
SKILLS_WEIGHT = 0.40
EXPERIENCE_WEIGHT = 0.35
CULTURAL_FIT_WEIGHT = 0.25
```

### Processing Settings
```python
ATS_BATCH_SIZE = 5        # Parallel processing batch size
ATS_RATE_LIMIT_DELAY = 1.0  # Delay between API calls
ATS_TIMEOUT = 300         # Maximum processing time
```

### Status Thresholds
```python
SHORTLIST_THRESHOLD = 85.0   # Auto-shortlist threshold
QUALIFIED_THRESHOLD = 70.0   # Qualification threshold
CONFIDENCE_THRESHOLD = 80.0  # High-confidence decisions
```

## 🔍 Monitoring & Debugging

### Logging
The system provides comprehensive logging:
- **Numeric Filter**: Detailed score breakdowns and rejection reasons
- **AI Analysis**: API calls, response parsing, and fallback handling
- **Workflow**: State transitions and processing statistics
- **Service Layer**: Integration points and error handling

### Error Handling
- **API Failures**: Automatic fallback to rule-based analysis
- **Rate Limiting**: Intelligent batching and retry logic
- **Data Validation**: Input sanitization and error recovery
- **Graceful Degradation**: Partial results on component failures

## 🚀 Performance Optimization

### Parallel Processing
- Batch processing of AI analysis calls
- Configurable batch sizes for rate limit management
- Asynchronous workflow execution

### Caching
- Results caching for repeated queries
- Configurable TTL for cache expiration
- Memory-efficient storage

### Rate Limiting
- Intelligent API call batching
- Configurable delays between requests
- Automatic retry with exponential backoff

## 🔒 Security & Privacy

### Data Protection
- No persistent storage of sensitive candidate data
- Temporary processing with automatic cleanup
- Secure API key management

### Access Control
- T&P role-based access only
- Job-specific result isolation
- Audit logging for all ATS operations

## 🎯 Future Enhancements

### Planned Features
- **Resume Parsing**: Extract structured data from PDF resumes
- **Video Interview Analysis**: AI-powered interview evaluation
- **Bias Detection**: Algorithmic fairness monitoring
- **Custom Criteria**: Company-specific evaluation parameters
- **Integration APIs**: Third-party ATS system connectivity

### AI Model Upgrades
- **Multi-model Ensemble**: Combine multiple AI models for better accuracy
- **Fine-tuning**: Custom model training on historical hiring data
- **Real-time Learning**: Continuous improvement from hiring outcomes

## 📚 API Reference

### Models

#### JobCriteria
```typescript
interface JobCriteria {
  job_id: number;
  title: string;
  company_name: string;
  minimum_cgpa: number;
  eligible_departments: string[];
  passing_year: number;
  backlogs_allowed: boolean;
  job_type: string;
  required_skills: string[];
  job_description: string;
  selection_rounds: string[];
}
```

#### ATSResult
```typescript
interface ATSResult {
  student_id: number;
  student_name: string;
  final_score: number;
  rank: number;
  ats_status: 'shortlisted' | 'qualified' | 'rejected';
  recommendation: string;
  numeric_evaluation: NumericScore;
  ai_evaluation: AIAnalysis;
}
```

## 🤝 Contributing

### Development Setup
1. Clone repository
2. Install dependencies: `pip install -r requirements_ats.txt`
3. Set up environment variables
4. Run tests: `python -m pytest ats_system/tests/`

### Code Style
- Follow PEP 8 for Python code
- Use type hints for all functions
- Add comprehensive docstrings
- Include unit tests for new features

## 📄 License

This ATS system is part of the Nexus Student Placement Portal project.

---

**Built with ❤️ using DeepSeek R1, LangGraph, and modern AI technologies**
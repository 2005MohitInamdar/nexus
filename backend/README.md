# Student Placement Portal - Backend API

A comprehensive Flask-based backend API for the Student Placement Portal with AI-powered features.

## 🚀 Features

### Core Features
- **Student Authentication**: Secure login/signup with JWT tokens
- **Company Management**: Company registration and job posting
- **TNP (Training & Placement) Portal**: Administrative access for placement officers

### AI-Powered Student Features
- **Resume Parsing**: AI-powered resume extraction using Groq API
- **AI Roadmap Generator**: Personalized learning paths using DeepSeek R1 via OpenRouter
- **Mock Interview System**: AI-conducted interviews with comprehensive feedback
- **Placement Opportunities**: Smart matching and application tracking

## 🛠️ Technology Stack

- **Backend**: Flask 2.3.3
- **Database**: MySQL 8.0+
- **Authentication**: JWT tokens
- **AI Services**: 
  - Groq API (Llama 3 8B) for resume parsing and interview evaluation
  - OpenRouter API (DeepSeek R1) for roadmap generation
- **File Processing**: pdfplumber, python-docx
- **Security**: bcrypt password hashing, CORS protection

## 📋 Prerequisites

- Python 3.8+
- MySQL 8.0+
- Groq API Key (for AI features)
- OpenRouter API Key (for AI roadmap generation)

## 🔧 Installation

1. **Clone the repository**
   ```bash
   cd backend
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

5. **Set up database**
   ```bash
   # Create MySQL database
   mysql -u root -p
   CREATE DATABASE nexus;
   exit
   
   # Run database setup
   cd ../database
   python setup_complete_student_portal.py
   ```

## ⚙️ Configuration

### Required Environment Variables

```env
# Database
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your-mysql-password
DB_NAME=nexus

# JWT Security
JWT_SECRET_KEY=your-jwt-secret-key-here

# AI Services (Required for AI features)
GROQ_API_KEY=your-groq-api-key-here
OPENROUTER_API_KEY=your-openrouter-api-key-here
```

### Getting API Keys

1. **Groq API Key**:
   - Visit [Groq Console](https://console.groq.com/)
   - Create account and generate API key
   - Used for resume parsing and interview evaluation

2. **OpenRouter API Key**:
   - Visit [OpenRouter](https://openrouter.ai/)
   - Create account and generate API key
   - Used for AI roadmap generation with DeepSeek R1

## 🚀 Running the Application

1. **Start the backend server**
   ```bash
   python app.py
   ```

2. **Create test users (optional)**
   ```bash
   curl -X POST http://localhost:5000/api/test/create-all-users
   ```

3. **Test the API**
   ```bash
   python test_student_api.py
   ```

## 📚 API Documentation

### Authentication Endpoints

#### Student Authentication
- `POST /api/student/signup` - Student registration
- `POST /api/student/login` - Student login
- `GET /api/student/profile` - Get student profile
- `PUT /api/student/profile` - Update student profile

#### Company Authentication
- `POST /api/company/signup` - Company registration
- `POST /api/company/login` - Company login
- `GET /api/company/profile` - Get company profile

#### TNP Authentication
- `POST /api/tnp/signup` - TNP registration
- `POST /api/tnp/login` - TNP login
- `GET /api/tnp/profile` - Get TNP profile

### Student Portal API

#### Dashboard
- `GET /api/student/dashboard/stats` - Get dashboard statistics

#### Placement Opportunities
- `GET /api/student/opportunities` - Get all placement opportunities
- `GET /api/student/opportunity/<id>` - Get opportunity details
- `POST /api/student/opportunity/<id>/apply` - Apply to opportunity

#### AI-Powered Resume Management
- `POST /api/student/resume/upload` - Upload and parse resume with AI
- `POST /api/student/resume/save` - Save parsed resume data

#### AI Roadmap Generator
- `POST /api/student/ai/roadmap` - Generate personalized learning roadmap
- `GET /api/student/roadmaps` - Get all user roadmaps

#### Mock Interview System
- `POST /api/student/mock-interview/start` - Start mock interview
- `POST /api/student/mock-interview/<id>/respond` - Submit interview response
- `POST /api/student/mock-interview/<id>/complete` - Complete interview with AI feedback
- `GET /api/student/mock-interviews` - Get interview history

### Company Portal API

#### Dashboard
- `GET /api/company/dashboard/stats` - Get company dashboard stats
- `GET /api/company/jobs` - Get company job postings

#### Job Management
- `POST /api/company/job/create` - Create job posting
- `GET /api/company/job/<id>` - Get job details
- `PUT /api/company/job/<id>` - Update job posting
- `DELETE /api/company/job/<id>` - Delete job (drafts only)
- `PATCH /api/company/job/<id>/status` - Update job status

#### Application Management
- `GET /api/company/job/<id>/applications` - Get job applications
- `GET /api/company/job/<id>/applicants` - Get job applicants

## 🤖 AI Features

### Resume Parsing
- **Technology**: Groq API with Llama 3 8B model
- **Supported Formats**: PDF, DOC, DOCX
- **Extracted Data**: Personal info, education, skills, projects, experience, certifications
- **Fallback**: Graceful error handling with manual entry option

### AI Roadmap Generation
- **Technology**: OpenRouter API with DeepSeek R1 model
- **Features**: Personalized learning paths, skill breakdown, weekly plans, resources
- **Customization**: Target skill, company, duration, difficulty level
- **Fallback**: Basic roadmap template if AI service unavailable

### Mock Interview System
- **Technology**: Groq API for question generation and evaluation
- **Interview Types**: HR, Technical, DSA, Role-based
- **Difficulty Levels**: Easy, Medium, Hard
- **Feedback**: Detailed scoring, strengths, weaknesses, improvement suggestions

## 🗄️ Database Schema

### Core Tables
- `users` - User authentication and roles
- `student_details` - Student profile information
- `company_details` - Company profile information
- `tnp_details` - TNP officer information
- `job_postings` - Job opportunities
- `job_applications` - Student applications

### AI Feature Tables
- `student_resumes` - Parsed resume data
- `ai_roadmaps` - Generated learning roadmaps
- `mock_interviews` - Interview sessions and feedback
- `student_activity_log` - Activity tracking
- `roadmap_progress` - Learning progress tracking

## 🧪 Testing

### Manual Testing
```bash
# Test health check
curl http://localhost:5000/api/health

# Test student login
curl -X POST http://localhost:5000/api/student/login \
  -H "Content-Type: application/json" \
  -d '{"email":"student@college.edu","password":"password123"}'
```

### Automated Testing
```bash
python test_student_api.py
```

## 🔒 Security Features

- **JWT Authentication**: Secure token-based authentication
- **Password Hashing**: bcrypt for secure password storage
- **Input Validation**: Comprehensive data validation
- **CORS Protection**: Configured for Angular frontend
- **Rate Limiting**: Protection against abuse (configurable)
- **SQL Injection Prevention**: Parameterized queries

## 🚨 Error Handling

- **Graceful AI Failures**: Fallback responses when AI services are unavailable
- **Database Errors**: Proper error logging and user-friendly messages
- **File Upload Errors**: Validation and size limits
- **Authentication Errors**: Clear error messages for login/signup issues

## 📊 Monitoring & Logging

- **Request Logging**: All API requests logged with details
- **Error Logging**: Comprehensive error tracking
- **Performance Monitoring**: Database query optimization
- **AI Service Monitoring**: API call success/failure tracking

## 🔄 Development Workflow

1. **Database Changes**: Update schema in `database/` folder
2. **API Changes**: Update endpoints in `app.py`
3. **AI Features**: Modify utilities in `utils/` folder
4. **Testing**: Run `test_student_api.py` after changes
5. **Documentation**: Update this README for new features

## 🚀 Deployment

### Production Checklist
- [ ] Set strong JWT secret keys
- [ ] Configure production database
- [ ] Set up proper logging
- [ ] Configure rate limiting
- [ ] Set up SSL/HTTPS
- [ ] Configure environment variables
- [ ] Set up monitoring
- [ ] Test all AI integrations

### Environment Variables for Production
```env
FLASK_ENV=production
FLASK_DEBUG=False
JWT_SECRET_KEY=strong-production-secret
DB_HOST=production-db-host
GROQ_API_KEY=production-groq-key
OPENROUTER_API_KEY=production-openrouter-key
```

## 🤝 Contributing

1. Fork the repository
2. Create feature branch
3. Make changes with tests
4. Update documentation
5. Submit pull request

## 📝 License

This project is part of the Nexus Student Placement Portal system.

## 🆘 Support

For issues and questions:
1. Check the logs in console output
2. Verify environment variables are set
3. Ensure database is running and accessible
4. Test API endpoints with provided test script
5. Check AI service API key validity

## 🔮 Future Enhancements

- [ ] Real-time notifications
- [ ] Advanced analytics dashboard
- [ ] Integration with more AI models
- [ ] Mobile app API support
- [ ] Advanced search and filtering
- [ ] Automated testing suite
- [ ] Performance optimization
- [ ] Caching layer implementation
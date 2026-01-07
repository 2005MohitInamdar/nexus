#!/usr/bin/env python3
"""
ATS System Setup Script
Installs dependencies and validates configuration
"""
import subprocess
import sys
import os
from ats_config import ATSConfig

def install_dependencies():
    """Install ATS system dependencies"""
    print("🔧 [ATS-SETUP] Installing ATS dependencies...")
    
    try:
        # Install from requirements_ats.txt
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", "requirements_ats.txt"
        ])
        print("✅ [ATS-SETUP] Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ [ATS-SETUP] Failed to install dependencies: {e}")
        return False

def validate_configuration():
    """Validate ATS configuration"""
    print("🔍 [ATS-SETUP] Validating ATS configuration...")
    
    validation = ATSConfig.validate_config()
    
    if validation['valid']:
        print("✅ [ATS-SETUP] Configuration is valid")
    else:
        print("❌ [ATS-SETUP] Configuration errors found:")
        for error in validation['errors']:
            print(f"  - {error}")
    
    if validation['warnings']:
        print("⚠️ [ATS-SETUP] Configuration warnings:")
        for warning in validation['warnings']:
            print(f"  - {warning}")
    
    return validation['valid']

def setup_environment():
    """Setup environment variables"""
    print("🌍 [ATS-SETUP] Checking environment variables...")
    
    env_file = ".env"
    required_vars = {
        'OPENROUTER_API_KEY': 'Your OpenRouter API key for DeepSeek R1 access'
    }
    
    missing_vars = []
    
    for var, description in required_vars.items():
        if not os.getenv(var):
            missing_vars.append((var, description))
    
    if missing_vars:
        print("❌ [ATS-SETUP] Missing required environment variables:")
        for var, desc in missing_vars:
            print(f"  - {var}: {desc}")
        
        print(f"\n📝 [ATS-SETUP] Please add these to your {env_file} file:")
        for var, desc in missing_vars:
            print(f"  {var}=your_api_key_here  # {desc}")
        
        return False
    else:
        print("✅ [ATS-SETUP] All required environment variables are set")
        return True

def test_ats_system():
    """Test ATS system functionality"""
    print("🧪 [ATS-SETUP] Testing ATS system...")
    
    try:
        from ats_system.ats_service import ATSService
        from ats_system.models import JobCriteria, StudentProfile
        
        # Create test data
        job_criteria = JobCriteria(
            job_id=1,
            title="Test Job",
            company_name="Test Company",
            minimum_cgpa=7.0,
            eligible_departments=["Computer Science"],
            passing_year=2024,
            backlogs_allowed=False,
            job_type="full-time",
            required_skills=["Python", "JavaScript"],
            job_description="Test job description",
            preferred_experience="",
            company_culture="",
            selection_rounds=["Interview"]
        )
        
        student = StudentProfile(
            student_id=1,
            application_id=1,
            prn="TEST123",
            student_name="Test Student",
            email="test@example.com",
            cgpa=8.0,
            department="Computer Science",
            passing_year=2024,
            year=4,
            semester=8,
            skills=["Python", "React"],
            resume_url="",
            projects=[],
            experience="",
            achievements="",
            certifications=[],
            application_status="applied",
            applied_at="2024-01-01"
        )
        
        print("✅ [ATS-SETUP] ATS system imports successful")
        print("✅ [ATS-SETUP] Test data creation successful")
        
        # Test configuration
        config_summary = ATSConfig.get_config_summary()
        print(f"📊 [ATS-SETUP] Configuration summary:")
        print(f"  - API Configured: {config_summary['api_configured']}")
        print(f"  - Model: {config_summary['model']}")
        print(f"  - Batch Size: {config_summary['processing']['batch_size']}")
        
        return True
        
    except ImportError as e:
        print(f"❌ [ATS-SETUP] Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ [ATS-SETUP] Test error: {e}")
        return False

def main():
    """Main setup function"""
    print("🚀 [ATS-SETUP] Starting ATS system setup...")
    print("=" * 60)
    
    success = True
    
    # Step 1: Install dependencies
    if not install_dependencies():
        success = False
    
    print()
    
    # Step 2: Setup environment
    if not setup_environment():
        success = False
    
    print()
    
    # Step 3: Validate configuration
    if not validate_configuration():
        success = False
    
    print()
    
    # Step 4: Test system
    if success and not test_ats_system():
        success = False
    
    print()
    print("=" * 60)
    
    if success:
        print("🎉 [ATS-SETUP] ATS system setup completed successfully!")
        print("✅ [ATS-SETUP] The hybrid ATS system is ready to use")
        print("📚 [ATS-SETUP] Features available:")
        print("  - Numeric/Hard-coded filtering (CGPA, Department, Year)")
        print("  - AI-powered qualitative analysis (Skills, Experience, Culture)")
        print("  - LangGraph workflow orchestration")
        print("  - DeepSeek R1 integration via OpenRouter")
    else:
        print("❌ [ATS-SETUP] ATS system setup failed")
        print("🔧 [ATS-SETUP] Please resolve the issues above and run setup again")
        sys.exit(1)

if __name__ == "__main__":
    main()
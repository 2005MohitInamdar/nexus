#!/usr/bin/env python3
"""
Complete verification script for Student Portal
This script verifies that all components are working correctly
"""

import requests
import json
import os
import sys
from datetime import datetime

def print_header(title):
    """Print a formatted header"""
    print("\n" + "=" * 60)
    print(f"🔍 {title}")
    print("=" * 60)

def print_status(message, success=True):
    """Print status message with emoji"""
    emoji = "✅" if success else "❌"
    print(f"{emoji} {message}")

def print_info(message):
    """Print info message"""
    print(f"ℹ️  {message}")

def test_backend_health():
    """Test backend health and basic endpoints"""
    print_header("BACKEND HEALTH CHECK")
    
    BASE_URL = "http://localhost:5000/api"
    
    try:
        # Health check
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        if response.status_code == 200:
            print_status("Backend server is running")
            health_data = response.json()
            print_info(f"Database status: {health_data.get('database', 'unknown')}")
            return True
        else:
            print_status(f"Backend health check failed: {response.status_code}", False)
            return False
    except Exception as e:
        print_status(f"Cannot connect to backend: {e}", False)
        return False

def test_authentication():
    """Test student authentication"""
    print_header("AUTHENTICATION TEST")
    
    BASE_URL = "http://localhost:5000/api"
    
    # Test student login
    login_data = {
        "email": "student@college.edu",
        "password": "password123"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/student/login", json=login_data, timeout=5)
        if response.status_code == 200:
            print_status("Student login successful")
            token = response.json().get('token')
            if token:
                print_status("JWT token received")
                return token
            else:
                print_status("No JWT token in response", False)
                return None
        else:
            print_status(f"Student login failed: {response.status_code}", False)
            print_info("Make sure test users exist. Run: python backend/setup_apply_functionality.py")
            return None
    except Exception as e:
        print_status(f"Authentication test failed: {e}", False)
        return None

def test_opportunities(token):
    """Test opportunities endpoints"""
    print_header("OPPORTUNITIES TEST")
    
    BASE_URL = "http://localhost:5000/api"
    headers = {"Authorization": f"Bearer {token}"}
    
    try:
        # Get opportunities
        response = requests.get(f"{BASE_URL}/student/opportunities", headers=headers, timeout=5)
        if response.status_code == 200:
            opportunities = response.json().get('opportunities', [])
            print_status(f"Opportunities endpoint working ({len(opportunities)} opportunities)")
            
            if opportunities:
                # Test opportunity details
                opp_id = opportunities[0]['id']
                response = requests.get(f"{BASE_URL}/student/opportunity/{opp_id}", headers=headers, timeout=5)
                if response.status_code == 200:
                    print_status("Opportunity details endpoint working")
                    return opportunities
                else:
                    print_status(f"Opportunity details failed: {response.status_code}", False)
            else:
                print_status("No opportunities found", False)
                print_info("Run: curl -X POST http://localhost:5000/api/test/create-sample-jobs")
            
            return opportunities
        else:
            print_status(f"Opportunities endpoint failed: {response.status_code}", False)
            return []
    except Exception as e:
        print_status(f"Opportunities test failed: {e}", False)
        return []

def test_apply_functionality(token, opportunities):
    """Test apply functionality"""
    print_header("APPLY FUNCTIONALITY TEST")
    
    if not opportunities:
        print_status("No opportunities to test apply functionality", False)
        return False
    
    BASE_URL = "http://localhost:5000/api"
    headers = {"Authorization": f"Bearer {token}"}
    
    try:
        opp_id = opportunities[0]['id']
        opp_title = opportunities[0]['title']
        
        print_info(f"Testing apply to: {opp_title} (ID: {opp_id})")
        
        response = requests.post(f"{BASE_URL}/student/opportunity/{opp_id}/apply", json={}, headers=headers, timeout=5)
        
        if response.status_code == 201:
            print_status("Apply functionality working - Application submitted")
            return True
        elif response.status_code == 400:
            error_msg = response.json().get('error', '')
            if 'Already applied' in error_msg:
                print_status("Apply functionality working - Already applied (expected)")
                return True
            else:
                print_status(f"Apply failed: {error_msg}", False)
                return False
        else:
            print_status(f"Apply failed: {response.status_code} - {response.text}", False)
            return False
    except Exception as e:
        print_status(f"Apply test failed: {e}", False)
        return False

def test_ai_features(token):
    """Test AI-powered features"""
    print_header("AI FEATURES TEST")
    
    BASE_URL = "http://localhost:5000/api"
    headers = {"Authorization": f"Bearer {token}"}
    
    ai_working = 0
    total_tests = 3
    
    # Test AI roadmap generation
    try:
        roadmap_data = {
            "target_skill": "Python Development",
            "duration": "2 months",
            "difficulty": "intermediate"
        }
        
        response = requests.post(f"{BASE_URL}/student/ai/roadmap", json=roadmap_data, headers=headers, timeout=15)
        if response.status_code == 201:
            print_status("AI Roadmap generation working")
            ai_working += 1
        else:
            print_status("AI Roadmap generation failed (API key might be missing)", False)
    except Exception as e:
        print_status(f"AI Roadmap test failed: {e}", False)
    
    # Test mock interview
    try:
        interview_data = {
            "interview_type": "hr",
            "difficulty": "medium",
            "num_questions": 3
        }
        
        response = requests.post(f"{BASE_URL}/student/mock-interview/start", json=interview_data, headers=headers, timeout=15)
        if response.status_code == 201:
            print_status("Mock Interview generation working")
            ai_working += 1
        else:
            print_status("Mock Interview generation failed (API key might be missing)", False)
    except Exception as e:
        print_status(f"Mock Interview test failed: {e}", False)
    
    # Test dashboard stats
    try:
        response = requests.get(f"{BASE_URL}/student/dashboard/stats", headers=headers, timeout=5)
        if response.status_code == 200:
            print_status("Dashboard stats working")
            ai_working += 1
        else:
            print_status("Dashboard stats failed", False)
    except Exception as e:
        print_status(f"Dashboard stats test failed: {e}", False)
    
    print_info(f"AI Features working: {ai_working}/{total_tests}")
    return ai_working >= 2  # At least 2 out of 3 should work

def test_frontend():
    """Test if frontend is accessible"""
    print_header("FRONTEND TEST")
    
    try:
        response = requests.get("http://localhost:4200", timeout=5)
        if response.status_code == 200:
            print_status("Frontend is accessible")
            return True
        else:
            print_status(f"Frontend returned status: {response.status_code}", False)
            return False
    except Exception as e:
        print_status(f"Frontend not accessible: {e}", False)
        print_info("Make sure Angular dev server is running: ng serve")
        return False

def check_api_keys():
    """Check if AI API keys are configured"""
    print_header("API KEYS CHECK")
    
    # Try to load .env file
    env_path = "backend/.env"
    if os.path.exists(env_path):
        print_status(".env file exists")
        
        with open(env_path, 'r') as f:
            content = f.read()
            
        if 'GROQ_API_KEY=' in content and len(content.split('GROQ_API_KEY=')[1].split('\n')[0].strip()) > 10:
            print_status("Groq API key configured")
        else:
            print_status("Groq API key missing or invalid", False)
            print_info("Get key from: https://console.groq.com/")
        
        if 'OPENROUTER_API_KEY=' in content and len(content.split('OPENROUTER_API_KEY=')[1].split('\n')[0].strip()) > 10:
            print_status("OpenRouter API key configured")
        else:
            print_status("OpenRouter API key missing or invalid", False)
            print_info("Get key from: https://openrouter.ai/")
    else:
        print_status(".env file missing", False)
        print_info("Copy backend/.env.example to backend/.env and configure")

def main():
    """Main verification function"""
    print("🚀 STUDENT PORTAL - COMPLETE VERIFICATION")
    print(f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Track overall success
    tests_passed = 0
    total_tests = 6
    
    # 1. Check API keys
    check_api_keys()
    
    # 2. Test backend health
    if test_backend_health():
        tests_passed += 1
    
    # 3. Test authentication
    token = test_authentication()
    if token:
        tests_passed += 1
        
        # 4. Test opportunities
        opportunities = test_opportunities(token)
        if opportunities:
            tests_passed += 1
            
            # 5. Test apply functionality
            if test_apply_functionality(token, opportunities):
                tests_passed += 1
        
        # 6. Test AI features
        if test_ai_features(token):
            tests_passed += 1
    
    # 7. Test frontend (bonus test)
    frontend_ok = test_frontend()
    
    # Final summary
    print_header("VERIFICATION SUMMARY")
    
    success_rate = (tests_passed / total_tests) * 100
    
    if tests_passed == total_tests:
        print_status(f"ALL TESTS PASSED ({tests_passed}/{total_tests}) - 🎉 SYSTEM READY!")
    elif tests_passed >= 4:
        print_status(f"MOSTLY WORKING ({tests_passed}/{total_tests}) - {success_rate:.0f}% success rate")
    else:
        print_status(f"ISSUES FOUND ({tests_passed}/{total_tests}) - {success_rate:.0f}% success rate", False)
    
    print("\n📋 COMPONENT STATUS:")
    print(f"   Backend API: {'✅' if tests_passed >= 1 else '❌'}")
    print(f"   Authentication: {'✅' if tests_passed >= 2 else '❌'}")
    print(f"   Opportunities: {'✅' if tests_passed >= 3 else '❌'}")
    print(f"   Apply Function: {'✅' if tests_passed >= 4 else '❌'}")
    print(f"   AI Features: {'✅' if tests_passed >= 5 else '❌'}")
    print(f"   Frontend: {'✅' if frontend_ok else '❌'}")
    
    if tests_passed < total_tests:
        print("\n🔧 NEXT STEPS:")
        if tests_passed < 1:
            print("   1. Start backend: cd backend && python app.py")
        if tests_passed < 2:
            print("   2. Setup test data: cd backend && python setup_apply_functionality.py")
        if tests_passed < 5:
            print("   3. Configure API keys in backend/.env")
        if not frontend_ok:
            print("   4. Start frontend: cd nexus && ng serve")
        
        print("\n📚 TROUBLESHOOTING:")
        print("   - Read: APPLY_FUNCTIONALITY_TROUBLESHOOTING.md")
        print("   - Run: python backend/diagnose_apply_issue.py")
        print("   - Check: STUDENT_PORTAL_COMPLETE_SETUP.md")
    else:
        print("\n🎯 READY TO USE:")
        print("   Frontend: http://localhost:4200")
        print("   Login: student@college.edu / password123")
        print("   Test all features in the Student Portal!")
    
    return tests_passed == total_tests

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
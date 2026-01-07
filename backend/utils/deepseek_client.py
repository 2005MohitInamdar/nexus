import os
import json
import requests
import logging
import time
from typing import Dict, Any, Optional, List

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OpenRouterAIClient:
    """
    Unified client for all AI operations using free models via OpenRouter
    """
    def __init__(self):
        self.api_key = os.getenv('OPENROUTER_API_KEY')
        self.base_url = "https://openrouter.ai/api/v1"
        
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY environment variable is required")
        
        logger.info("✅ OpenRouter AI client initialized successfully")
    
    def _make_api_call(self, prompt: str, temperature: float = 0.3, max_tokens: int = 2048) -> str:
        """
        Make API call to OpenRouter with retry logic and fallback models
        """
        # List of free models to try in order
        models = [
            "meta-llama/llama-3.2-3b-instruct:free",  # Primary model
            "microsoft/phi-3-mini-128k-instruct:free",  # Fallback 1
            "google/gemma-2-9b-it:free",  # Fallback 2
            "qwen/qwen-2-7b-instruct:free"  # Fallback 3
        ]
        
        for model_index, model in enumerate(models):
            try:
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "http://localhost:4200",
                    "X-Title": "Nexus Student Portal"
                }
                
                data = {
                    "model": model,
                    "messages": [
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "top_p": 1
                }
                
                logger.info(f"🔵 Making API call to {model} (attempt {model_index + 1}/{len(models)})")
                
                response = requests.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=data,
                    timeout=120
                )
                
                if response.status_code == 200:
                    response_data = response.json()
                    content = response_data['choices'][0]['message']['content'].strip()
                    logger.info(f"✅ Success with {model}: {len(content)} characters")
                    return content
                elif response.status_code == 429:
                    logger.warning(f"⚠️ Rate limited on {model}, trying next model...")
                    if model_index < len(models) - 1:
                        time.sleep(2)  # Brief delay before trying next model
                    continue
                else:
                    logger.error(f"❌ API error {response.status_code} on {model}: {response.text}")
                    continue
                    
            except Exception as e:
                logger.error(f"❌ Error with {model}: {e}")
                if model_index < len(models) - 1:
                    logger.info(f"🔄 Trying next model...")
                    continue
                else:
                    raise Exception(f"All models failed. Last error: {str(e)}")
        
        raise Exception("All available models are rate-limited or unavailable")
    
    def parse_resume_text(self, resume_text: str) -> Dict[str, Any]:
        """
        Parse resume text using OpenRouter AI and return structured data
        """
        try:
            prompt = f"""
Extract ALL information from this resume and return as JSON. Be thorough and extract EVERY experience, project, education, skill, certification, and achievement mentioned.

{resume_text}

Return this JSON structure with ALL entries found:
{{
    "name": "person's full name",
    "email": "email address", 
    "phone": "phone number",
    "education": [
        {{"institution": "school name", "degree": "degree type", "field_of_study": "major", "cgpa": 8.5}},
        // Include ALL education entries found
    ],
    "skills": ["skill1", "skill2", "skill3", "skill4"],
    "projects": [
        {{"title": "project name", "description": "brief description", "technologies": ["tech1", "tech2"]}},
        // Include ALL projects found, even small ones
    ],
    "experience": [
        {{"company": "company name", "position": "job title", "description": "job description", "is_current": true}},
        {{"company": "another company", "position": "another position", "description": "another description", "is_current": false}},
        // Include ALL work experience, internships, part-time jobs, freelance work
    ],
    "certifications": [
        {{"name": "cert name", "issuer": "organization"}},
        // Include ALL certifications found
    ],
    "achievements": ["achievement1", "achievement2"]
}}

IMPORTANT: 
- Extract EVERY work experience entry (full-time, part-time, internships, freelance)
- Extract EVERY project (major projects, minor projects, academic projects, personal projects)
- Extract ALL skills mentioned anywhere in the resume
- Extract ALL education entries (degrees, courses, certifications)
- Do not skip or combine entries - list each one separately
- Return only the JSON, no other text.
"""

            response_content = self._make_api_call(prompt, temperature=0.1, max_tokens=1024)
            
            # Try to parse the JSON response
            try:
                parsed_data = json.loads(response_content)
                logger.info("✅ Successfully parsed JSON response from Llama")
                return self._validate_and_clean_resume_data(parsed_data)
            except json.JSONDecodeError as e:
                logger.error(f"⚠️ Failed to parse JSON from Llama response: {e}")
                # Try to extract JSON from response if it contains extra text
                return self._extract_json_from_response(response_content)
                
        except Exception as e:
            logger.error(f"❌ Error parsing resume: {e}")
            raise Exception(f"Failed to parse resume with OpenRouter: {str(e)}")
    
    def generate_interview_questions(self, interview_type: str, difficulty: str, num_questions: int = 5) -> List[Dict[str, Any]]:
        """
        Generate interview questions using OpenRouter AI
        """
        try:
            prompt = f"""
Generate {num_questions} {interview_type} interview questions for {difficulty} difficulty level.

Interview Type: {interview_type}
Difficulty: {difficulty}

Return a JSON array of question objects with this structure:
[
    {{
        "question": "The interview question",
        "type": "{interview_type}",
        "expected_duration": 3,
        "hints": ["hint1", "hint2"]
    }}
]

Guidelines:
- For HR interviews: Focus on behavioral, situational, and soft skills questions
- For Technical interviews: Focus on role-specific technical concepts and problem-solving
- For DSA interviews: Focus on data structures, algorithms, and coding problems
- For Role-based interviews: Focus on specific job role requirements and scenarios

Return ONLY the JSON array, no additional text.
"""

            response_content = self._make_api_call(prompt, temperature=0.7, max_tokens=1024)
            
            try:
                questions = json.loads(response_content)
                logger.info(f"✅ Successfully parsed {len(questions)} questions from AI")
                return questions if isinstance(questions, list) else []
            except json.JSONDecodeError as e:
                logger.error(f"⚠️ Failed to parse questions JSON from OpenRouter: {e}")
                logger.error(f"🔍 Raw response: {response_content[:500]}...")
                
                # Try to extract JSON from response
                start_idx = response_content.find('[')
                end_idx = response_content.rfind(']') + 1
                if start_idx != -1 and end_idx != -1:
                    try:
                        json_str = response_content[start_idx:end_idx]
                        questions = json.loads(json_str)
                        logger.info(f"✅ Successfully extracted {len(questions)} questions from partial JSON")
                        return questions if isinstance(questions, list) else []
                    except Exception as extract_error:
                        logger.error(f"❌ Failed to extract JSON: {extract_error}")
                
                # Return fallback questions
                logger.info("🔄 Using fallback questions")
                return self._get_fallback_questions(interview_type, difficulty, num_questions)
                
        except Exception as e:
            logger.error(f"❌ Error generating interview questions: {e}")
            return self._get_fallback_questions(interview_type, difficulty, num_questions)
    
    def _get_fallback_questions(self, interview_type: str, difficulty: str, num_questions: int) -> List[Dict[str, Any]]:
        """
        Generate fallback questions when AI fails
        """
        fallback_questions = {
            'hr': [
                {
                    "question": "Tell me about yourself and your background.",
                    "type": interview_type,
                    "expected_duration": 3,
                    "hints": ["Focus on relevant experience", "Keep it concise", "Highlight key achievements"]
                },
                {
                    "question": "What are your greatest strengths?",
                    "type": interview_type,
                    "expected_duration": 2,
                    "hints": ["Provide specific examples", "Relate to the role", "Be authentic"]
                },
                {
                    "question": "Describe a challenging situation you faced and how you handled it.",
                    "type": interview_type,
                    "expected_duration": 4,
                    "hints": ["Use STAR method", "Focus on your actions", "Highlight the outcome"]
                },
                {
                    "question": "Where do you see yourself in 5 years?",
                    "type": interview_type,
                    "expected_duration": 3,
                    "hints": ["Show ambition", "Align with company goals", "Be realistic"]
                },
                {
                    "question": "Why do you want to work for our company?",
                    "type": interview_type,
                    "expected_duration": 3,
                    "hints": ["Research the company", "Show genuine interest", "Connect your values"]
                }
            ],
            'technical': [
                {
                    "question": "Explain the difference between HTTP and HTTPS.",
                    "type": interview_type,
                    "expected_duration": 3,
                    "hints": ["Focus on security", "Mention SSL/TLS", "Discuss use cases"]
                },
                {
                    "question": "What is the difference between SQL and NoSQL databases?",
                    "type": interview_type,
                    "expected_duration": 4,
                    "hints": ["Compare structure", "Discuss scalability", "Give examples"]
                },
                {
                    "question": "Explain object-oriented programming concepts.",
                    "type": interview_type,
                    "expected_duration": 5,
                    "hints": ["Cover encapsulation", "Discuss inheritance", "Mention polymorphism"]
                },
                {
                    "question": "How would you optimize a slow-performing web application?",
                    "type": interview_type,
                    "expected_duration": 4,
                    "hints": ["Consider database queries", "Think about caching", "Discuss code optimization"]
                },
                {
                    "question": "What is version control and why is it important?",
                    "type": interview_type,
                    "expected_duration": 3,
                    "hints": ["Explain Git basics", "Discuss collaboration", "Mention branching"]
                }
            ],
            'dsa': [
                {
                    "question": "Implement a function to reverse a linked list.",
                    "type": interview_type,
                    "expected_duration": 10,
                    "hints": ["Think iteratively first", "Consider recursive approach", "Handle edge cases"]
                },
                {
                    "question": "Find the maximum element in a binary tree.",
                    "type": interview_type,
                    "expected_duration": 8,
                    "hints": ["Use tree traversal", "Consider recursive solution", "Think about time complexity"]
                },
                {
                    "question": "Implement binary search algorithm.",
                    "type": interview_type,
                    "expected_duration": 7,
                    "hints": ["Array must be sorted", "Use two pointers", "Handle boundary conditions"]
                },
                {
                    "question": "Check if a string is a palindrome.",
                    "type": interview_type,
                    "expected_duration": 5,
                    "hints": ["Consider two-pointer approach", "Handle case sensitivity", "Think about space complexity"]
                },
                {
                    "question": "Find the first non-repeating character in a string.",
                    "type": interview_type,
                    "expected_duration": 6,
                    "hints": ["Use hash map", "Two-pass solution", "Consider character frequency"]
                }
            ],
            'role_based': [
                {
                    "question": "How would you handle a difficult client or customer?",
                    "type": interview_type,
                    "expected_duration": 4,
                    "hints": ["Show empathy", "Focus on problem-solving", "Maintain professionalism"]
                },
                {
                    "question": "Describe your experience working in a team.",
                    "type": interview_type,
                    "expected_duration": 3,
                    "hints": ["Give specific examples", "Highlight collaboration", "Show leadership skills"]
                },
                {
                    "question": "How do you prioritize tasks when you have multiple deadlines?",
                    "type": interview_type,
                    "expected_duration": 3,
                    "hints": ["Discuss time management", "Mention prioritization methods", "Show organization skills"]
                },
                {
                    "question": "Tell me about a time you had to learn something new quickly.",
                    "type": interview_type,
                    "expected_duration": 4,
                    "hints": ["Show adaptability", "Describe learning process", "Highlight results"]
                },
                {
                    "question": "How do you handle constructive criticism?",
                    "type": interview_type,
                    "expected_duration": 3,
                    "hints": ["Show openness to feedback", "Discuss growth mindset", "Give examples"]
                }
            ]
        }
        
        questions = fallback_questions.get(interview_type, fallback_questions['hr'])
        return questions[:num_questions]
    
    def evaluate_interview_response(self, question: str, response: str, interview_type: str) -> Dict[str, Any]:
        """
        Evaluate interview response using OpenRouter AI
        """
        try:
            prompt = f"""
Evaluate this interview response and provide detailed feedback.

Question: {question}
Response: {response}
Interview Type: {interview_type}

Provide evaluation as JSON:
{{
    "score": 85,
    "strengths": ["strength1", "strength2"],
    "weaknesses": ["weakness1", "weakness2"],
    "suggestions": ["suggestion1", "suggestion2"],
    "detailed_feedback": "Detailed feedback paragraph"
}}

Score should be 0-100. Be constructive and helpful in feedback.
Return ONLY the JSON object.
"""

            response_content = self._make_api_call(prompt, temperature=0.3, max_tokens=512)
            
            try:
                evaluation = json.loads(response_content)
                return evaluation
            except json.JSONDecodeError:
                # Try to extract JSON
                start_idx = response_content.find('{')
                end_idx = response_content.rfind('}') + 1
                if start_idx != -1 and end_idx != -1:
                    try:
                        evaluation = json.loads(response_content[start_idx:end_idx])
                        return evaluation
                    except:
                        pass
                
                return {
                    "score": 50,
                    "strengths": ["Response provided"],
                    "weaknesses": ["Could be more detailed"],
                    "suggestions": ["Provide more specific examples"],
                    "detailed_feedback": "Unable to evaluate response automatically."
                }
                
        except Exception as e:
            logger.error(f"❌ Error evaluating response: {e}")
            return {
                "score": 50,
                "strengths": [],
                "weaknesses": [],
                "suggestions": [],
                "detailed_feedback": f"Evaluation error: {str(e)}"
            }
    
    def generate_roadmap(self, target_skill: str, target_company: Optional[str] = None, 
                        duration: str = "3 months", difficulty: str = "intermediate") -> Dict[str, Any]:
        """
        Generate a personalized learning roadmap using OpenRouter AI
        """
        try:
            company_context = f" targeting {target_company}" if target_company else ""
            
            prompt = f"""
You are an expert career advisor and learning path designer. Create a comprehensive, personalized learning roadmap for someone who wants to master "{target_skill}"{company_context} within {duration}.

Target Skill: {target_skill}
Target Company: {target_company or "General industry"}
Duration: {duration}
Difficulty Level: {difficulty}

Generate a detailed roadmap as a JSON object with this exact structure:

{{
    "skill_breakdown": [
        {{
            "skill": "Specific skill name",
            "importance": "high|medium|low",
            "estimated_time": "2 weeks",
            "prerequisites": ["prerequisite1", "prerequisite2"]
        }}
    ],
    "learning_phases": [
        {{
            "phase_number": 1,
            "title": "Phase title",
            "description": "What you'll learn in this phase",
            "duration": "3 weeks",
            "topics": ["topic1", "topic2", "topic3"],
            "deliverables": ["deliverable1", "deliverable2"]
        }}
    ],
    "weekly_plan": [
        {{
            "week": 1,
            "focus_areas": ["area1", "area2"],
            "tasks": [
                {{
                    "task": "Specific task description",
                    "type": "theory|practice|project|assessment",
                    "estimated_time": "2 hours",
                    "priority": "high|medium|low"
                }}
            ],
            "estimated_hours": 15
        }}
    ],
    "practice_suggestions": [
        {{
            "category": "Coding Practice",
            "suggestions": ["suggestion1", "suggestion2"],
            "platforms": ["platform1", "platform2"]
        }}
    ],
    "resources": [
        {{
            "title": "Resource title",
            "type": "course|book|article|video|documentation",
            "url": "URL if available",
            "description": "Why this resource is valuable",
            "difficulty": "beginner|intermediate|advanced"
        }}
    ],
    "milestones": [
        {{
            "milestone": "Milestone description",
            "target_date": "Week 4",
            "criteria": ["criterion1", "criterion2"]
        }}
    ]
}}

Requirements:
1. Make it specific to {target_skill}
2. Consider {difficulty} difficulty level
3. Plan for {duration} timeline
4. Include practical, actionable tasks
5. Provide realistic time estimates
6. Include both theoretical and practical learning
7. Add relevant resources and practice platforms
8. Set measurable milestones

Return ONLY the JSON object, no additional text.
"""

            response_content = self._make_api_call(prompt, temperature=0.3, max_tokens=4000)
            
            # Parse JSON response
            try:
                roadmap_data = json.loads(response_content)
                return self._validate_and_enhance_roadmap(roadmap_data, target_skill, duration)
            except json.JSONDecodeError as e:
                logger.error(f"⚠️ Failed to parse JSON from OpenRouter: {e}")
                return self._extract_roadmap_json(response_content, target_skill, duration)
                
        except Exception as e:
            logger.error(f"❌ Error generating roadmap: {e}")
            return self._create_fallback_roadmap(target_skill, duration)
    
    def _extract_json_from_response(self, response: str) -> Dict[str, Any]:
        """
        Try to extract JSON from response that might contain extra text
        """
        try:
            start_idx = response.find('{')
            end_idx = response.rfind('}') + 1
            
            if start_idx != -1 and end_idx != -1:
                json_str = response[start_idx:end_idx]
                parsed_data = json.loads(json_str)
                return self._validate_and_clean_resume_data(parsed_data)
            else:
                raise ValueError("No JSON object found in response")
                
        except Exception as e:
            logger.error(f"❌ Failed to extract JSON from response: {e}")
            return {
                "name": "",
                "email": "",
                "phone": "",
                "education": [],
                "skills": [],
                "projects": [],
                "experience": [],
                "certifications": [],
                "achievements": [],
                "parsing_error": f"Failed to parse resume: {str(e)}"
            }
    
    def _validate_and_clean_resume_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate and clean the parsed resume data
        """
        logger.info(f"🔵 [RESUME-VALIDATION] Raw data before validation: {data}")
        
        required_fields = {
            "name": "",
            "email": "",
            "phone": "",
            "education": [],
            "skills": [],
            "projects": [],
            "experience": [],
            "certifications": [],
            "achievements": []
        }
        
        for field, default_value in required_fields.items():
            if field not in data:
                data[field] = default_value
        
        # Log array counts before cleaning
        logger.info(f"🔵 [RESUME-VALIDATION] Array counts before cleaning:")
        logger.info(f"  Education: {len(data.get('education', []))}")
        logger.info(f"  Skills: {len(data.get('skills', []))}")
        logger.info(f"  Projects: {len(data.get('projects', []))}")
        logger.info(f"  Experience: {len(data.get('experience', []))}")
        logger.info(f"  Certifications: {len(data.get('certifications', []))}")
        logger.info(f"  Achievements: {len(data.get('achievements', []))}")
        
        # Log detailed experience data
        if isinstance(data.get('experience'), list) and len(data['experience']) > 0:
            logger.info(f"🔵 [RESUME-VALIDATION] Experience entries:")
            for i, exp in enumerate(data['experience']):
                logger.info(f"  Experience {i+1}: {exp}")
        
        # Log detailed projects data
        if isinstance(data.get('projects'), list) and len(data['projects']) > 0:
            logger.info(f"🔵 [RESUME-VALIDATION] Project entries:")
            for i, proj in enumerate(data['projects']):
                logger.info(f"  Project {i+1}: {proj}")
        
        if isinstance(data.get('skills'), list):
            original_count = len(data['skills'])
            data['skills'] = list(set([skill.strip() for skill in data['skills'] if skill and skill.strip()]))
            logger.info(f"🔵 [RESUME-VALIDATION] Skills: {original_count} → {len(data['skills'])} after cleaning")
        
        if isinstance(data.get('achievements'), list):
            original_count = len(data['achievements'])
            data['achievements'] = [ach.strip() for ach in data['achievements'] if ach and ach.strip()]
            logger.info(f"🔵 [RESUME-VALIDATION] Achievements: {original_count} → {len(data['achievements'])} after cleaning")
        
        if isinstance(data.get('education'), list):
            for edu in data['education']:
                if isinstance(edu.get('cgpa'), str):
                    try:
                        cgpa_str = edu['cgpa'].replace('/10', '').replace('/4', '').strip()
                        edu['cgpa'] = float(cgpa_str) if cgpa_str else None
                    except (ValueError, AttributeError):
                        edu['cgpa'] = None
        
        if isinstance(data.get('experience'), list):
            for exp in data['experience']:
                if 'is_current' not in exp:
                    exp['is_current'] = exp.get('end_date', '').lower() in ['present', 'current', 'ongoing']
        
        # Log final array counts
        logger.info(f"🔵 [RESUME-VALIDATION] Final array counts:")
        logger.info(f"  Education: {len(data.get('education', []))}")
        logger.info(f"  Skills: {len(data.get('skills', []))}")
        logger.info(f"  Projects: {len(data.get('projects', []))}")
        logger.info(f"  Experience: {len(data.get('experience', []))}")
        logger.info(f"  Certifications: {len(data.get('certifications', []))}")
        logger.info(f"  Achievements: {len(data.get('achievements', []))}")
        
        logger.info("✅ Resume data validation and cleaning completed")
        return data
    
    def _extract_roadmap_json(self, response: str, target_skill: str, duration: str) -> Dict[str, Any]:
        """
        Try to extract JSON from roadmap response
        """
        try:
            start_idx = response.find('{')
            end_idx = response.rfind('}') + 1
            
            if start_idx != -1 and end_idx != -1:
                json_str = response[start_idx:end_idx]
                roadmap_data = json.loads(json_str)
                return self._validate_and_enhance_roadmap(roadmap_data, target_skill, duration)
            else:
                raise ValueError("No JSON object found in response")
                
        except Exception as e:
            logger.error(f"❌ Failed to extract roadmap JSON: {e}")
            return self._create_fallback_roadmap(target_skill, duration)
    
    def _validate_and_enhance_roadmap(self, roadmap_data: Dict[str, Any], 
                                    target_skill: str, duration: str) -> Dict[str, Any]:
        """
        Validate and enhance the roadmap data
        """
        required_fields = {
            "skill_breakdown": [],
            "learning_phases": [],
            "weekly_plan": [],
            "practice_suggestions": [],
            "resources": [],
            "milestones": []
        }
        
        for field, default_value in required_fields.items():
            if field not in roadmap_data:
                roadmap_data[field] = default_value
        
        if not roadmap_data["skill_breakdown"]:
            roadmap_data["skill_breakdown"] = [
                {
                    "skill": target_skill,
                    "importance": "high",
                    "estimated_time": duration,
                    "prerequisites": []
                }
            ]
        
        for i, phase in enumerate(roadmap_data.get("learning_phases", [])):
            if "phase_number" not in phase:
                phase["phase_number"] = i + 1
        
        for i, week in enumerate(roadmap_data.get("weekly_plan", [])):
            if "week" not in week:
                week["week"] = i + 1
        
        logger.info("✅ Roadmap validation and enhancement completed")
        return roadmap_data
    
    def _create_fallback_roadmap(self, target_skill: str, duration: str) -> Dict[str, Any]:
        """
        Create a basic fallback roadmap if AI generation fails
        """
        logger.info(f"⚠️ Creating fallback roadmap for {target_skill}")
        
        return {
            "skill_breakdown": [
                {
                    "skill": target_skill,
                    "importance": "high",
                    "estimated_time": duration,
                    "prerequisites": ["Basic programming knowledge"]
                }
            ],
            "learning_phases": [
                {
                    "phase_number": 1,
                    "title": f"Introduction to {target_skill}",
                    "description": f"Learn the fundamentals of {target_skill}",
                    "duration": "2 weeks",
                    "topics": [f"Basic {target_skill} concepts", "Getting started", "Best practices"],
                    "deliverables": ["Complete basic tutorial", "Build first project"]
                }
            ],
            "weekly_plan": [
                {
                    "week": 1,
                    "focus_areas": [f"Basic {target_skill}"],
                    "tasks": [
                        {
                            "task": f"Study {target_skill} fundamentals",
                            "type": "theory",
                            "estimated_time": "5 hours",
                            "priority": "high"
                        }
                    ],
                    "estimated_hours": 15
                }
            ],
            "practice_suggestions": [
                {
                    "category": "Hands-on Practice",
                    "suggestions": [f"Practice {target_skill} daily", "Build small projects"],
                    "platforms": ["GitHub", "Stack Overflow"]
                }
            ],
            "resources": [
                {
                    "title": f"Official {target_skill} Documentation",
                    "type": "documentation",
                    "url": "",
                    "description": f"Comprehensive guide to {target_skill}",
                    "difficulty": "beginner"
                }
            ],
            "milestones": [
                {
                    "milestone": f"Complete basic {target_skill} project",
                    "target_date": "Week 2",
                    "criteria": ["Project runs successfully"]
                }
            ],
            "generation_note": "This is a fallback roadmap. For better results, please check your OpenRouter API configuration."
        }
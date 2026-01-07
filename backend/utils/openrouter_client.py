import os
import json
import requests
import logging
from typing import Dict, Any, Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OpenRouterRoadmapGenerator:
    def __init__(self):
        self.api_key = os.getenv('OPENROUTER_API_KEY')
        self.base_url = "https://openrouter.ai/api/v1"
        
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY environment variable is required")
    
    def generate_roadmap(self, target_skill: str, target_company: Optional[str] = None, 
                        duration: str = "3 months", difficulty: str = "intermediate") -> Dict[str, Any]:
        """
        Generate a personalized learning roadmap using DeepSeek R1 via OpenRouter
        """
        try:
            # Create detailed prompt for roadmap generation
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

            # Make API call to OpenRouter
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "http://localhost:4200",  # Your app URL
                "X-Title": "Nexus Student Portal"
            }
            
            data = {
                "model": "deepseek/deepseek-r1",  # Using DeepSeek R1
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "temperature": 0.3,  # Lower temperature for more structured output
                "max_tokens": 4000,
                "top_p": 1,
                "frequency_penalty": 0,
                "presence_penalty": 0
            }
            
            logger.info(f"Generating roadmap for {target_skill} using DeepSeek R1")
            
            response = requests.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=data,
                timeout=60
            )
            
            if response.status_code != 200:
                logger.error(f"OpenRouter API error: {response.status_code} - {response.text}")
                raise Exception(f"OpenRouter API error: {response.status_code}")
            
            response_data = response.json()
            content = response_data['choices'][0]['message']['content'].strip()
            
            logger.info(f"Received roadmap response: {len(content)} characters")
            
            # Parse JSON response
            try:
                roadmap_data = json.loads(content)
                return self._validate_and_enhance_roadmap(roadmap_data, target_skill, duration)
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse JSON from OpenRouter: {e}")
                return self._extract_json_from_response(content, target_skill, duration)
                
        except Exception as e:
            logger.error(f"Error generating roadmap: {e}")
            return self._create_fallback_roadmap(target_skill, duration)
    
    def _extract_json_from_response(self, response: str, target_skill: str, duration: str) -> Dict[str, Any]:
        """
        Try to extract JSON from response that might contain extra text
        """
        try:
            # Look for JSON object in the response
            start_idx = response.find('{')
            end_idx = response.rfind('}') + 1
            
            if start_idx != -1 and end_idx != -1:
                json_str = response[start_idx:end_idx]
                roadmap_data = json.loads(json_str)
                return self._validate_and_enhance_roadmap(roadmap_data, target_skill, duration)
            else:
                raise ValueError("No JSON object found in response")
                
        except Exception as e:
            logger.error(f"Failed to extract JSON from response: {e}")
            return self._create_fallback_roadmap(target_skill, duration)
    
    def _validate_and_enhance_roadmap(self, roadmap_data: Dict[str, Any], 
                                    target_skill: str, duration: str) -> Dict[str, Any]:
        """
        Validate and enhance the roadmap data
        """
        # Ensure all required fields exist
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
        
        # Validate and enhance skill breakdown
        if not roadmap_data["skill_breakdown"]:
            roadmap_data["skill_breakdown"] = [
                {
                    "skill": target_skill,
                    "importance": "high",
                    "estimated_time": duration,
                    "prerequisites": []
                }
            ]
        
        # Ensure learning phases have proper numbering
        for i, phase in enumerate(roadmap_data.get("learning_phases", [])):
            if "phase_number" not in phase:
                phase["phase_number"] = i + 1
        
        # Ensure weekly plan has proper week numbering
        for i, week in enumerate(roadmap_data.get("weekly_plan", [])):
            if "week" not in week:
                week["week"] = i + 1
        
        logger.info("Roadmap validation and enhancement completed")
        return roadmap_data
    
    def _create_fallback_roadmap(self, target_skill: str, duration: str) -> Dict[str, Any]:
        """
        Create a basic fallback roadmap if AI generation fails
        """
        logger.info(f"Creating fallback roadmap for {target_skill}")
        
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
                },
                {
                    "phase_number": 2,
                    "title": f"Intermediate {target_skill}",
                    "description": f"Dive deeper into {target_skill} concepts",
                    "duration": "4 weeks",
                    "topics": [f"Advanced {target_skill}", "Real-world applications", "Problem solving"],
                    "deliverables": ["Build intermediate project", "Complete practice exercises"]
                },
                {
                    "phase_number": 3,
                    "title": f"Advanced {target_skill}",
                    "description": f"Master advanced {target_skill} techniques",
                    "duration": "6 weeks",
                    "topics": ["Expert-level concepts", "Industry best practices", "Performance optimization"],
                    "deliverables": ["Build portfolio project", "Contribute to open source"]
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
                        },
                        {
                            "task": "Complete practice exercises",
                            "type": "practice",
                            "estimated_time": "8 hours",
                            "priority": "high"
                        }
                    ],
                    "estimated_hours": 15
                }
            ],
            "practice_suggestions": [
                {
                    "category": "Hands-on Practice",
                    "suggestions": [f"Practice {target_skill} daily", "Build small projects", "Join online communities"],
                    "platforms": ["GitHub", "Stack Overflow", "Reddit"]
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
                    "criteria": ["Project runs successfully", "Code follows best practices"]
                }
            ],
            "generation_note": "This is a fallback roadmap. For better results, please check your OpenRouter API configuration."
        }
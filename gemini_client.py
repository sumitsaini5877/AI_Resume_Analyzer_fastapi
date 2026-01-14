from dotenv import load_dotenv
import google.generativeai as genai
import os
import json

# Load environment variables
load_dotenv()

# Configure Gemini API
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

# Use fast + cost-effective model
model = genai.GenerativeModel(
    model_name="gemini-2.5-flash",
    generation_config={
        "temperature": 0.2,          # Low randomness → consistent JSON
       
    }
)


def analyze_resume(resume_text: str, job_desc: str) -> str:
    """
    Analyze resume against job description using Gemini.
    Returns STRICT JSON string.
    """

#     prompt = f"""
# You are an ATS resume analyzer.

# RULES:
# - Respond ONLY in valid JSON
# - Do NOT include explanations
# - Do NOT include markdown
# - JSON keys must match exactly

# JSON FORMAT:
# {{
#   "matched_skills": ["skill1", "skill2"],
#   "missing_skills": ["skill3"],
#   "score": 0
# }}

# RESUME TEXT:
# {resume_text}

# JOB DESCRIPTION:
# {job_desc}
# """
    # prompt = f"""
    # Extract skills from the resume below.
    # Match with job description.
    # Return JSON with:
    # skills, matched_skills, missing_skills, score (0-100)

    # Resume:
    # {resume_text}

    # Job:
    # {job_desc}
    # """
    # prompt = f"""
    # You are an ATS resume analyzer.

    # RULES (VERY IMPORTANT):
    # - Return ONLY valid JSON
    # - Do NOT include explanations
    # - Do NOT include markdown
    # - Score MUST be an INTEGER between 0 and 100 (inclusive)

    # JSON FORMAT:
    # {{
    # "skills": [],
    # "matched_skills": [],
    # "missing_skills": [],
    # "score": 0
    # }}

    # Resume:
    # {resume_text}

    # Job Description:
    # {job_desc}
    # """
    prompt = f"""
    You are an ATS resume analyzer.

    RULES:
    - Return ONLY valid JSON
    - Do NOT include explanations
    - Do NOT include markdown
    - Score MUST be an INTEGER between 0 and 100

    SCORING LOGIC:
    - Skills match: 70%
    - Experience relevance: 30%
    - Do NOT give 100 unless skills AND experience fully match

    JSON FORMAT:
    {{
    "skills": [],
    "matched_skills": [],
    "missing_skills": [],
    "experience_years": 0,
    "score": 0
    }}

    Resume:
    {resume_text}

    Job Description:
    {job_desc}
    """


    try:
        response = model.generate_content(prompt)

        # Basic empty response check
        if not response or not response.text:
            raise ValueError("Empty AI response")
        print("the response is " , response)
        return response.text

    except Exception as e:
        # Fallback safe response
        print("Error in client",e)
        return json.dumps({
            "matched_skills": [],
            "missing_skills": [],
            "score": 0
        })

# from fastapi import FastAPI, UploadFile, File, Form, HTTPException
# import pdfplumber
# import json
# from gemini_client import analyze_resume

# # Initialize FastAPI application
# app = FastAPI()

# # Maximum allowed resume file size (in MB)
# MAX_FILE_SIZE_MB = 5


# @app.post("/analyze")
# async def analyze(
#     file: UploadFile = File(...),
#     job_desc: str = Form(...)
# ):
#     """
#     Analyze a resume PDF against a job description.
#     - Validates input
#     - Extracts text from PDF
#     - Calls AI service
#     - Returns structured score and skill analysis
#     """

#     # ---------------------------------------------------
#     # 1️⃣ Validate file type (allow only PDF files)
#     # ---------------------------------------------------
#     if not file.filename.lower().endswith(".pdf"):
#         raise HTTPException(
#             status_code=400,
#             detail="Only PDF files are allowed"
#         )

#     # ---------------------------------------------------
#     # 2️⃣ Validate job description input
#     # ---------------------------------------------------
#     if not job_desc or len(job_desc.strip()) < 20:
#         raise HTTPException(
#             status_code=400,
#             detail="Job description must be at least 20 characters"
#         )

#     # ---------------------------------------------------
#     # 3️⃣ Validate file size
#     # ---------------------------------------------------
#     # Move file pointer to end to calculate size
#     file.file.seek(0, 2)
#     size_mb = file.file.tell() / (1024 * 1024)
#     file.file.seek(0)

#     if size_mb > MAX_FILE_SIZE_MB:
#         raise HTTPException(
#             status_code=400,
#             detail="File size exceeds 5MB limit"
#         )

#     # ---------------------------------------------------
#     # 4️⃣ Safely extract text from PDF
#     # ---------------------------------------------------
#     try:
#         with pdfplumber.open(file.file) as pdf:
#             pages = [
#                 page.extract_text()
#                 for page in pdf.pages
#                 if page.extract_text()
#             ]
#             text = " ".join(pages)
#     except Exception:
#         raise HTTPException(
#             status_code=500,
#             detail="Failed to extract text from PDF"
#         )

#     # Ensure extracted text is not empty
#     if not text.strip():
#         raise HTTPException(
#             status_code=400,
#             detail="PDF contains no readable text"
#         )

#     # ---------------------------------------------------
#     # 5️⃣ Call AI service and validate response
#     # ---------------------------------------------------
#     try:
#         ai_response = analyze_resume(text, job_desc)
#         result = json.loads(ai_response)
#     except json.JSONDecodeError:
#         raise HTTPException(
#             status_code=500,
#             detail="Invalid AI response format"
#         )
#     except Exception:
#         raise HTTPException(
#             status_code=500,
#             detail="AI service failed"
#         )

#     # ---------------------------------------------------
#     # 6️⃣ Validate AI output structure
#     # ---------------------------------------------------
#     required_keys = {"matched_skills", "missing_skills", "score"}
#     if not required_keys.issubset(result.keys()):
#         raise HTTPException(
#             status_code=500,
#             detail="Incomplete AI response"
#         )

#     # ---------------------------------------------------
#     # 7️⃣ Return clean, structured response
#     # ---------------------------------------------------
#     return {
#         "score": result["score"],
#         "matched_skills": result["matched_skills"],
#         "missing_skills": result["missing_skills"]
#     }


from fastapi import FastAPI, UploadFile, File, Form, HTTPException
import pdfplumber
import json
from gemini_client import analyze_resume

# Initialize FastAPI application
app = FastAPI()

# Maximum allowed resume file size (in MB)
MAX_FILE_SIZE_MB = 5




def clean_ai_json(text: str) -> str:
    """
    Removes markdown code fences from AI responses.
    """
    text = text.strip()

    if text.startswith("```"):
        text = text.split("```")[1]

    if text.endswith("```"):
        text = text.rsplit("```", 1)[0]

    return text.strip()



@app.post("/analyze")
async def analyze(
    file: UploadFile = File(...),
    job_desc: str = Form(...)
):
    """
    Analyze a resume PDF against a job description.
    - Validates input
    - Extracts text from PDF
    - Calls AI service (Gemini)
    - Returns score, experience, and skill match
    """

    # ---------------------------------------------------
    # 1️⃣ Validate file type (PDF only)
    # ---------------------------------------------------
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    # ---------------------------------------------------
    # 2️⃣ Validate job description
    # ---------------------------------------------------
    if not job_desc or len(job_desc.strip()) < 20:
        raise HTTPException(
            status_code=400,
            detail="Job description must be at least 20 characters"
        )

    # ---------------------------------------------------
    # 3️⃣ Validate file size
    # ---------------------------------------------------
    file.file.seek(0, 2)  # move pointer to end
    size_mb = file.file.tell() / (1024 * 1024)
    file.file.seek(0)

    if size_mb > MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=400,
            detail="File size exceeds 5MB limit"
        )

    # ---------------------------------------------------
    # 4️⃣ Extract text from PDF safely
    # ---------------------------------------------------
    try:
        with pdfplumber.open(file.file) as pdf:
            pages = [
                page.extract_text()
                for page in pdf.pages
                if page.extract_text()
            ]
            text = " ".join(pages)
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Failed to extract text from PDF"
        )

    if not text.strip():
        raise HTTPException(
            status_code=400,
            detail="PDF contains no readable text"
        )

    # ---------------------------------------------------
    # 5️⃣ Call AI service and parse JSON
    # ---------------------------------------------------
    try:
        ai_response = analyze_resume(text, job_desc)

        # 🔧 CLEAN MARKDOWN FROM AI RESPONSE
        ai_response = clean_ai_json(ai_response)  
        # Detect truncated AI response (important)
        if not ai_response.strip().endswith("}"):
            raise HTTPException(
                status_code=500,
                detail="AI response was truncated"
            )

        result = json.loads(ai_response)
    
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=500,
            detail="Invalid AI response format"
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="AI service failed"
        )

    # ---------------------------------------------------
    # 6️⃣ Validate AI response structure
    # ---------------------------------------------------
    required_keys = {
        "matched_skills",
        "missing_skills",
        "score",
        "experience_years"
    }

    if not required_keys.issubset(result.keys()):
        raise HTTPException(
            status_code=500,
            detail="Incomplete AI response"
        )

    # ---------------------------------------------------
    # 7️⃣ Validate & normalize values
    # ---------------------------------------------------
    score = result["score"]
    experience = result["experience_years"]

    # Validate score
    if not isinstance(score, int) or not (0 <= score <= 100):
        raise HTTPException(
            status_code=500,
            detail="Invalid score value from AI"
        )

    # Validate experience
    if not isinstance(experience, int) or experience < 0:
        raise HTTPException(
            status_code=500,
            detail="Invalid experience value from AI"
        )

    # Normalize score using experience (industry-style)
    if experience < 3 and score > 90:
        score = 90

    # ---------------------------------------------------
    # 8️⃣ Final clean response
    # ---------------------------------------------------
    return {
        "score": score,
        "experience_years": experience,
        "matched_skills": result["matched_skills"],
        "missing_skills": result["missing_skills"]
    }

from fastapi import FastAPI,Query, Body, Form
from fastapi.middleware.cors import CORSMiddleware
from supabase import create_client, Client
from dotenv import load_dotenv
import os
import re
import uuid
import httpx
import requests
import PyPDF2

load_dotenv()

app = FastAPI()

# --- CORS MIDDLEWARE ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- SUPABASE INITIALIZATION ---
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Supabase URL or Key not set")

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# ADZUNA CONFIG
ADZUNA_APP_ID = os.getenv("ADZUNA_APP_ID", "a0eb6a9b")
ADZUNA_APP_KEY = os.getenv("ADZUNA_APP_KEY", "ac62c26aae2cd26e0ae8ac84524f71fd")

# ATS SKILL DICTIONARY
SKILL_LIBRARY = {
    "javascript": 90,
    "react": 85,
    "node": 70,
    "python": 65,
    "sql": 60,
    "typescript": 75,
    "django": 70,
    "java": 80,
    "c++": 70,
    "docker": 85,
    "kubernetes": 80,
    "aws": 85,
    "supabase": 80
}

# --- HELPER FUNCTIONS ---
def is_valid_uuid(value: str) -> bool:
    try:
        uuid.UUID(str(value))
        return True
    except ValueError:
        return False

def extract_text_from_pdf(file_path):
    text = ""
    try:
        with open(file_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                text += page.extract_text() + " "
    except Exception as e:
        print("Error reading PDF:", e)
    return text.lower()

def analyze_skills_ats(text):
    matched = []
    missing = []
    for skill, value in SKILL_LIBRARY.items():
        if skill in text:
            matched.append({"name": skill.title(), "value": value})
        else:
            missing.append({"name": skill.title(), "value": value})
    return matched, missing

def calculate_ats_metrics(matched_skills, missing_skills, text):
    total_skills = len(matched_skills) + len(missing_skills)
    
    # 1. Keyword Match Score
    keyword_match = round((len(matched_skills) / total_skills) * 100) if total_skills > 0 else 0
    
    # 2. Formatting Score (Checks standard resume headers)
    formatting_score = 50
    essential_headers = ["experience", "education", "skills", "projects"]
    for header in essential_headers:
        if header in text:
            formatting_score += 12.5
    formatting_score = min(100, round(formatting_score))
    
    # 3. Experience Relevance (Checks action verbs)
    action_verbs = ["built", "developed", "managed", "created", "designed", "implemented", "led", "increased"]
    found_verbs = sum(1 for verb in action_verbs if verb in text)
    experience_relevance = min(100, round((found_verbs / len(action_verbs)) * 100))
    
    # 4. Overall Weighted ATS Score
    overall_score = round((keyword_match * 0.5) + (formatting_score * 0.25) + (experience_relevance * 0.25))
    
    return {
        "overallScore": overall_score,
        "keywordMatch": keyword_match,
        "formattingScore": formatting_score,
        "experienceRelevance": experience_relevance
    }

@app.get("/api/job-market")
async def get_job_market_data(
    region: str = Query("India"), 
    search: str = Query("")
):
    # --- Example Integration with Adzuna / JSearch or Mock Live Aggregation ---
    # Here you can query live endpoints or aggregate job listings from your Database.
    
    # Custom dynamics based on region and query
    total_openings = 14250 if region == "India" else (8900 if region == "Remote" else 45200)
    
    return {
        "summary": {
            "totalOpenings": total_openings,
            "newThisWeek": int(total_openings * 0.18),
            "hiringCompanies": int(total_openings * 0.09),
            "hotDemandRoles": int(total_openings * 0.035),
        },
        "topSkills": [
            {"name": "React.js / Next.js", "demand": 94, "growth": "+18%", "count": "4,210 jobs"},
            {"name": "TypeScript / JavaScript", "demand": 89, "growth": "+14%", "count": "3,890 jobs"},
            {"name": "Python / AI Engineering", "demand": 85, "growth": "+26%", "count": "3,450 jobs"},
            {"name": "Node.js / FastAPI", "demand": 81, "growth": "+12%", "count": "3,120 jobs"},
            {"name": "PostgreSQL & Vector DBs", "demand": 72, "growth": "+15%", "count": "2,400 jobs"},
        ],
        "topRoles": [
            {"role": "Full Stack Developer", "openings": "2,850", "salary": "₹8–24 LPA", "heat": "Very High"},
            {"role": "AI / ML Engineer", "openings": "2,100", "salary": "₹12–38 LPA", "heat": "Extreme"},
            {"role": "Frontend Engineer", "openings": "1,987", "salary": "₹6–18 LPA", "heat": "High"},
            {"role": "Backend Developer", "openings": "1,765", "salary": "₹7–20 LPA", "heat": "High"},
            {"role": "DevOps / Cloud Engineer", "openings": "1,420", "salary": "₹10–28 LPA", "heat": "Very High"},
        ],
        "topCompanies": [
            {"name": "TCS", "openings": "1,420", "tag": "Enterprise", "rate": "Hiring Fast"},
            {"name": "Infosys", "openings": "1,050", "tag": "Enterprise", "rate": "Active"},
            {"name": "Accenture", "openings": "890", "tag": "Consulting", "rate": "Hiring Fast"},
            {"name": "Google", "openings": "310", "tag": "Product / Tech", "rate": "Selective"},
            {"name": "Microsoft", "openings": "280", "tag": "Product / Tech", "rate": "Active"},
        ],
        "insights": [
            f"Active job market postings in {region} expanded over the last 30 days.",
            "AI / ML & Full-Stack roles are experiencing the steepest hiring volume.",
            "Key tech hubs like Bangalore, Pune, and Hyderabad account for the largest share of tech listings.",
            "Remote opportunities represent ~22% of total active engineering openings."
        ]
    }

def generate_insights(metrics, missing_skills):
    insights = []
    if metrics["keywordMatch"] < 70:
        missing_names = [s["name"] for s in missing_skills[:3]]
        insights.append(f"Missing key technical keywords: {', '.join(missing_names) if missing_names else 'None'}.")
    if metrics["formattingScore"] < 80:
        insights.append("Ensure clear section headings like 'Work Experience', 'Skills', and 'Education'.")
    if metrics["experienceRelevance"] < 60:
        insights.append("Use strong action verbs (e.g., Developed, Managed, Created) and quantify your achievements.")
    if not insights:
        insights.append("Excellent ATS alignment! Your resume passes standard parsing checks.")
    return insights

# --- ATS ANALYZE ROUTE ---
@app.post("/analyzeResume")
async def analyze_resume(payload: dict = Body(...)):
    url = payload.get("url")
    user_id = payload.get("user_id") # Optional Supabase Auth user_id

    if not url:
        return {"score": 0, "breakdown": {}, "matchedSkills": [], "missingSkills": [], "insights": ["No resume URL provided."]}

    # 1. Download file from Supabase public URL
    temp_path = "temp_resume.pdf"
    res = requests.get(url)
    with open(temp_path, "wb") as f:
        f.write(res.content)

    # 2. Extract text & process ATS metrics
    text = extract_text_from_pdf(temp_path)
    matched_skills, missing_skills = analyze_skills_ats(text)
    metrics = calculate_ats_metrics(matched_skills, missing_skills, text)
    insights = generate_insights(metrics, missing_skills)

    # 3. Store in Supabase (`career_scores`)
    career_entry = supabase.table("career_scores").insert({
        "user_id": user_id if is_valid_uuid(user_id) else None,
        "resume_url": url,
        "score": metrics["overallScore"],
        "keyword_match": metrics["keywordMatch"],
        "formatting_score": metrics["formattingScore"],
        "experience_relevance": metrics["experienceRelevance"]
    }).execute()

    career_score_id = career_entry.data[0]["id"] if career_entry.data else None

    # 4. Save detailed Skill Audits & Insights if score created
    if career_score_id:
        # Insert Matched & Missing Skills
        audits_data = [
            {"career_score_id": career_score_id, "skill_name": s["name"], "status": "matched"}
            for s in matched_skills
        ] + [
            {"career_score_id": career_score_id, "skill_name": s["name"], "status": "missing"}
            for s in missing_skills
        ]
        if audits_data:
            supabase.table("ats_skill_audits").insert(audits_data).execute()

        # Insert Insights
        insights_data = [
            {"career_score_id": career_score_id, "insight": tip}
            for tip in insights
        ]
        if insights_data:
            supabase.table("ats_insights").insert(insights_data).execute()

    # 5. Clean up temporary local file
    if os.path.exists(temp_path):
        os.remove(temp_path)

    # 6. Response for Frontend Dashboard
    return {
        "score": metrics["overallScore"],
        "breakdown": {
            "keywordMatch": metrics["keywordMatch"],
            "formattingScore": metrics["formattingScore"],
            "experienceRelevance": metrics["experienceRelevance"]
        },
        "matchedSkills": [s["name"] for s in matched_skills],
        "missingSkills": [s["name"] for s in missing_skills],
        "insights": insights
    }

# --- OTHER DASHBOARD & ROADMAP ENDPOINTS ---

@app.get("/test")
async def test():
    try:
        result = supabase.table("skills").select("*").limit(1).execute()
        return {"data": result.data}
    except Exception as e:
        return {"error": str(e), "url": SUPABASE_URL, "key_loaded": bool(SUPABASE_KEY)}

@app.post("/adzunaJobs")
async def adzuna_jobs(payload: dict = Body(...)):
    role = payload.get("role")
    location = payload.get("location")
    career_score_id = payload.get("career_score_id")
    page = payload.get("page", 1)

    if not career_score_id or not is_valid_uuid(career_score_id):
        career_score_id = str(uuid.uuid4())

    if not role or not location:
        return {"status": "error", "message": "Role and location are required", "jobs": []}

    api_url = f"https://api.adzuna.com/v1/api/jobs/in/search/{page}"
    params = {
        "app_id": ADZUNA_APP_ID,
        "app_key": ADZUNA_APP_KEY,
        "results_per_page": 10,
        "what": role,
        "where": location,
    }

    res = requests.get(api_url, params=params)
    adzuna_data = res.json()
    jobs = adzuna_data.get("results", [])

    return {
        "status": "success",
        "jobs_added": len(jobs),
        "jobs": [
            {
                "adzuna_id": job.get("id"),
                "company": job.get("company", {}).get("display_name", "Unknown"),
                "role": job.get("title"),
                "salary": f"{job.get('salary_min', 'N/A')} - {job.get('salary_max', 'N/A')}",
                "location": job.get("location", {}).get("display_name", "N/A"),
                "url": job.get("redirect_url"),
            }
            for job in jobs
        ],
    }

@app.post("/analyzeProfile")
async def analyze_profile(payload: dict = Body(...)):
    score_raw = payload.get("score")

    if score_raw is None or str(score_raw).strip() == "":
        return {"error": "Score is missing or empty"}

    try:
        score = int(score_raw)
        score = max(1, min(100, score))
    except ValueError:
        return {"error": "Score must be a valid number"}

    career_res = supabase.table("career_scores").select("*").execute()

    if not career_res.data:
        return {"error": "No career score templates available in database"}

    closest_career = min(
        career_res.data,
        key=lambda row: abs(row.get("score", 0) - score)
    )

    career_id = closest_career["id"]

    roles = supabase.table("career_roles").select("*").eq("career_score_id", career_id).execute().data
    jobs = supabase.table("career_jobs").select("*").eq("career_score_id", career_id).execute().data
    improve = supabase.table("career_improve_skills").select("*").eq("career_score_id", career_id).execute().data

    return {
        "profilesCompared": closest_career.get("profiles_compared", 0),
        "overallMatch": closest_career.get("overall_match", 0),
        "skillMatch": closest_career.get("skill_match", 0),
        "avgSalaryRange": closest_career.get("avg_salary_range", "N/A"),
        "topRoles": roles or [],
        "jobs": jobs or [],
        "improve": improve or []
    }

@app.post("/generateRoadmap")
async def generate_roadmap(payload: dict = Body(...)):
    selected = payload.get("selectedSkills", [])

    result = supabase.table("skills").select("*").in_("title", selected).execute()

    nodes = []
    for row in result.data:
        nodes.append({
            "id": row.get("id"),
            "title": row.get("title"),
            "category": row.get("category"),
            "reason": row.get("reason"),
            "topics": row.get("topics", []),
            "importance": row.get("importance"),
            "industry_demand": row.get("industry_demand"),
            "duration": row.get("duration"),
            "difficulty": row.get("difficulty"),
            "resources": row.get("resources", {}),
            "project": row.get("project"),
            "interviewPrep": row.get("interview_prep", [])
        })

    roadmap = {
        "categories": ["Foundation", "Intermediate", "Advanced", "Job Ready"],
        "nodes": nodes,
        "edges": []
    }

    return {"roadmap": roadmap}




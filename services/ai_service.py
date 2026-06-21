import os
import json
from groq import Groq

GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")


def analyze_resume(
    resume_text: str,
    jd_text: str,
    sections: dict,
    match_score: float,
    missing_keywords: list,
) -> dict:
    """
    Send resume + JD to Groq and get structured section-by-section feedback.
    Returns dict with summary, section_feedback, rewrite_suggestions, strengths, gaps.
    """
    client = Groq(api_key=GROQ_API_KEY)

    skills_text    = sections.get("skills", "Not detected")[:500]
    exp_text       = sections.get("experience", "Not detected")[:600]
    projects_text  = sections.get("projects", "Not detected")[:500]
    edu_text       = sections.get("education", "Not detected")[:300]

    missing_str = ", ".join(missing_keywords[:15]) if missing_keywords else "None"
    jd_preview  = jd_text[:800]

    prompt = f"""You are a senior technical recruiter and resume coach. Analyze this resume against the job description and return structured feedback.

JOB DESCRIPTION (first 800 chars):
{jd_preview}

RESUME SECTIONS DETECTED:
Skills: {skills_text}
Experience: {exp_text}
Projects: {projects_text}
Education: {edu_text}

TF-IDF MATCH SCORE: {match_score}%
TOP MISSING JD KEYWORDS: {missing_str}

Respond ONLY with a valid JSON object (no markdown, no extra text):
{{
  "summary": "2-3 sentence overall assessment of this resume for this specific JD",
  "strengths": ["strength 1", "strength 2", "strength 3"],
  "gaps": ["gap 1", "gap 2", "gap 3"],
  "section_feedback": {{
    "skills": "Specific feedback on the skills section vs JD requirements",
    "experience": "Specific feedback on the experience section",
    "projects": "Specific feedback on the projects section",
    "education": "Specific feedback on the education section"
  }},
  "rewrite_suggestions": [
    "Specific rewrite suggestion 1 — include example wording",
    "Specific rewrite suggestion 2 — include example wording",
    "Specific rewrite suggestion 3 — include example wording",
    "Specific rewrite suggestion 4 — include example wording"
  ]
}}

Be direct, specific, and reference actual content from the resume and JD. Do not be generic."""

    chat_completion = client.chat.completions.create(
        messages=[
            {
                "role": "user",
                "content": prompt,
            }
        ],
        model=GROQ_MODEL,
        response_format={"type": "json_object"},
        max_tokens=1000,
    )

    raw = chat_completion.choices[0].message.content.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()

    data = json.loads(raw)

    return {
        "summary":              data.get("summary", ""),
        "strengths":            data.get("strengths", []),
        "gaps":                 data.get("gaps", []),
        "section_feedback":     data.get("section_feedback", {}),
        "rewrite_suggestions":  data.get("rewrite_suggestions", []),
    }

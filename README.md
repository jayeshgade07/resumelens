# 🔍 ResumeLens — AI Resume vs JD Matcher

> A Flask web app that parses resume PDFs, computes TF-IDF keyword match scores against job descriptions using NumPy, and generates AI-powered section-by-section feedback via the Groq API — with a shareable report URL and CSV export.

**Live demo:** `https://your-app.render.com` (example host)

---

## 📸 Features

| Feature | Details |
|---|---|
| 📄 PDF Upload | PyPDF2 extracts text from any resume PDF (multi-page supported) |
| 📐 TF-IDF Scoring | NumPy computes cosine similarity between resume and JD vectors |
| 🎯 Keyword Gap Analysis | Shows matched vs missing JD keywords by TF-IDF weight |
| 📡 Radar Chart | Chart.js 5-axis radar — Skills, Experience, Projects, Education, Formatting |
| 🤖 AI Section Feedback | Groq (Llama-3) scores each section and writes specific rewrite suggestions |
| 💾 database History | Every analysis stored in SQLite/PostgreSQL — track improvement over multiple submissions |
| 📥 CSV Export | Download keyword table as CSV (demonstrates Pandas-style data output) |
| 🔗 Shareable URL | Permanent link per report — send to mentors or career advisors |

---

## 🏗️ Project Structure

```
resumelens/
├── app.py                    # Flask app factory
├── models.py                 # SQLAlchemy ORM (MatchAnalysis model)
├── routes.py                 # All Flask routes (Blueprint)
├── services/
│   ├── pdf_service.py        # PyPDF2 text extraction + section detection
│   ├── scorer.py             # NumPy TF-IDF vectorization + cosine similarity
│   └── ai_service.py         # Groq API — section feedback pipeline
├── templates/
│   ├── base.html             # Base layout with navbar
│   ├── index.html            # Landing page with upload form
│   ├── report.html           # Full report (radar chart + AI feedback)
│   └── history.html          # Past analyses table
├── static/css/style.css      # All styles (responsive)
├── uploads/                  # Temp PDF storage (auto-cleaned)
├── requirements.txt
├── Procfile                  # Railway/Gunicorn deployment
├── railway.toml
└── .env.example
```

---

## ⚙️ How TF-IDF Works (NumPy Implementation)

ResumeLens implements TF-IDF from scratch using NumPy — no sklearn shortcut.

```
TF (Term Frequency)  = count of term in document / total terms in document
IDF (Inverse Doc Frequency) = log((N + 1) / (df + 1)) + 1   [smoothed]
TF-IDF vector = TF × IDF for each term in vocabulary
Similarity = cosine(resume_vector, jd_vector) = dot(v1, v2) / (||v1|| × ||v2||)
```

This approach:
1. Builds a shared vocabulary from both documents
2. Computes weighted term vectors using `numpy.zeros()`, `numpy.dot()`, `numpy.linalg.norm()`
3. Finds top JD keywords by weight, then checks which are present/absent in the resume

---

## 🚀 Local Setup

```bash
git clone https://github.com/YOUR_USERNAME/resumelens.git
cd resumelens
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env           # Add your GROQ_API_KEY and SECRET_KEY
python app.py
# Open http://localhost:5000
```

---

## ☁️ Deployment (e.g., Render, Koyeb)

1. Push code to GitHub
2. Link your repository to Render or Koyeb as a new Web Service.
3. Add environment variables:
   - `GROQ_API_KEY`
   - `DATABASE_URL` (e.g. Neon serverless PostgreSQL connection string)
   - `SECRET_KEY`
4. The service will auto-detect the configuration and deploy ✅

---

## 🗄️ Database Schema

**`match_analyses` table**

| Column | Type | Description |
|---|---|---|
| id | Integer PK | Auto-increment |
| slug | String UNIQUE | URL identifier |
| resume_filename | String | Original PDF filename |
| jd_snippet | String(300) | First 300 chars of JD |
| overall_match_score | Float | TF-IDF cosine similarity × 100 |
| score_skills | Integer | Skills section score (0-100) |
| score_experience | Integer | Experience section score |
| score_education | Integer | Education section score |
| score_projects | Integer | Projects section score |
| score_formatting | Integer | Formatting/structure score |
| missing_keywords | Text (JSON) | Top JD keywords absent in resume |
| matched_keywords | Text (JSON) | Top JD keywords found in resume |
| ai_summary | Text | Overall AI assessment |
| ai_section_feedback | Text (JSON) | Per-section Groq feedback |
| ai_rewrite_suggestions | Text (JSON) | Actionable rewrite tips |
| ai_strengths | Text (JSON) | Resume strengths list |
| ai_gaps | Text (JSON) | Resume gaps list |

---

## 🔌 API Endpoints

| Method | URL | Description |
|---|---|---|
| GET | `/` | Landing + upload form |
| POST | `/analyze` | Process PDF + JD, redirect to report |
| GET | `/report/<slug>` | HTML report dashboard |
| GET | `/report/<slug>/export` | Download keywords as CSV |
| GET | `/api/report/<slug>` | JSON API response |
| GET | `/history` | All past analyses |

---

## 🎤 Interview Questions & Answers

### Q1: What is TF-IDF and why did you use it?
> "TF-IDF stands for Term Frequency–Inverse Document Frequency. TF measures how often a word appears in a document; IDF penalizes words that appear in many documents (like 'the', 'and'). Multiplying them gives each word a weight that reflects its importance to that specific document. I chose it because it's the standard NLP technique for measuring document similarity — the same algorithm used in search engines. Implementing it with NumPy (instead of using sklearn) forced me to understand the math: building vocabulary arrays, computing dot products, and calculating L2 norms for cosine similarity."

### Q2: Why NumPy and not sklearn's TfidfVectorizer?
> "sklearn would have been one line of code. Using NumPy showed I understand what's happening underneath: `numpy.zeros()` for the vectors, `numpy.dot()` for the inner product, `numpy.linalg.norm()` for the magnitude. Any interviewer can tell the difference between someone who imports a black box and someone who can explain the math."

### Q3: How does your PDF section detection work?
> "I use regex pattern matching on line-by-line text output from PyPDF2. I scan for common section header patterns — 'Skills', 'Experience', 'Work History', etc. — using `re.search()` with case-insensitive flags. Lines shorter than 60 characters that match a pattern are treated as headers; everything following goes into that section's bucket until the next header appears."

### Q4: How does SQLAlchemy ORM help here?
> "The `MatchAnalysis` model uses `@property` decorators to transparently serialize/deserialize JSON columns. When I write `analysis.missing_keywords = ['docker', 'k8s']`, the setter calls `json.dumps()` and stores it as a string. The getter calls `json.loads()` on read. The template just uses `a.missing_keywords` like a Python list — it never knows JSON is involved."

### Q5: What's the CSV export doing exactly?
> "I use Python's built-in `csv.writer` with an `io.StringIO` buffer — so I never write to disk. I write rows of `['Matched', keyword]` and `['Missing', keyword]`, encode it to bytes, and return it via Flask's `send_file()` with `as_attachment=True`. It demonstrates data export — the same pattern used in real data pipelines."

### Q6: How would you improve accuracy of the match score?
> "Three ways: (1) Use sentence-transformers (BERT embeddings) instead of TF-IDF for semantic similarity — catches synonyms like 'ML' vs 'machine learning'. (2) Add named entity recognition to specifically extract skill names, not just raw tokens. (3) Weight different resume sections differently — a skills section match should count more than an education match for most tech roles."

---

## 🛠️ Tech Stack

- Python 3.11, Flask 3.0
- PyPDF2 3.0 — PDF text extraction
- NumPy 1.26 — TF-IDF vectorization, cosine similarity
- Pandas 2.2 — (available for data frame operations / CSV export)
- SQLite / PostgreSQL + SQLAlchemy ORM
- Groq API (`llama-3.3-70b-versatile` / `mixtral-8x7b-32768`)
- Chart.js 4.4 — radar chart
- Render / Koyeb + Gunicorn — deployment

---

## 📄 License

MIT License

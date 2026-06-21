import os
import uuid
import json
from flask import Blueprint, render_template, request, redirect, url_for, jsonify, current_app, send_file
from werkzeug.utils import secure_filename
from models import db, MatchAnalysis
from services.pdf_service import extract_text_from_pdf, detect_sections, clean_text
from services.scorer import get_keyword_overlap, score_sections
from services.ai_service import analyze_resume
import io
import csv

main_bp = Blueprint("main", __name__)

ALLOWED_EXTENSIONS = {"pdf"}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


@main_bp.route("/", methods=["GET"])
def index():
    recent = MatchAnalysis.query.order_by(MatchAnalysis.created_at.desc()).limit(6).all()
    return render_template("index.html", recent=recent)


@main_bp.route("/analyze", methods=["POST"])
def analyze():
    # Validate inputs
    if "resume" not in request.files:
        return render_template("index.html", error="Please upload a resume PDF.", recent=[])

    file = request.files["resume"]
    jd_text = request.form.get("jd_text", "").strip()

    if not file or not allowed_file(file.filename):
        return render_template("index.html", error="Only PDF files are supported.", recent=[])
    if len(jd_text) < 50:
        return render_template("index.html", error="Please paste a job description (at least 50 characters).", recent=[])

    try:
        # Save uploaded PDF temporarily
        filename = secure_filename(file.filename)
        slug = uuid.uuid4().hex[:10]
        save_path = os.path.join(current_app.config["UPLOAD_FOLDER"], f"{slug}_{filename}")
        file.save(save_path)

        # Extract and clean text
        raw_text = extract_text_from_pdf(save_path)
        if not raw_text.strip():
            return render_template("index.html", error="Could not extract text from PDF. Ensure it's not a scanned image.", recent=[])

        resume_text = clean_text(raw_text)
        jd_clean    = clean_text(jd_text)

        # Detect resume sections
        sections = detect_sections(raw_text)

        # TF-IDF scoring with NumPy
        overlap = get_keyword_overlap(resume_text, jd_clean)
        section_scores = score_sections(sections, jd_clean)

        # AI analysis
        ai_result = analyze_resume(
            resume_text=resume_text,
            jd_text=jd_clean,
            sections=sections,
            match_score=overlap["overall_score"],
            missing_keywords=overlap["missing_keywords"],
        )

        # Persist to DB
        analysis = MatchAnalysis(
            slug=slug,
            resume_filename=filename,
            jd_snippet=jd_text[:300],
            overall_match_score=overlap["overall_score"],
            score_skills=section_scores.get("score_skills", 0),
            score_experience=section_scores.get("score_experience", 0),
            score_education=section_scores.get("score_education", 0),
            score_projects=section_scores.get("score_projects", 0),
            score_formatting=section_scores.get("score_formatting", 0),
            ai_summary=ai_result["summary"],
        )
        analysis.missing_keywords       = overlap["missing_keywords"]
        analysis.matched_keywords       = overlap["matched_keywords"]
        analysis.ai_section_feedback    = ai_result["section_feedback"]
        analysis.ai_rewrite_suggestions = ai_result["rewrite_suggestions"]
        analysis.ai_strengths           = ai_result["strengths"]
        analysis.ai_gaps                = ai_result["gaps"]

        db.session.add(analysis)
        db.session.commit()

        # Clean up temp file
        try:
            os.remove(save_path)
        except Exception:
            pass

        return redirect(url_for("main.report", slug=slug))

    except Exception as e:
        return render_template("index.html", error=f"Analysis failed: {str(e)}", recent=[])


@main_bp.route("/report/<slug>")
def report(slug):
    analysis = MatchAnalysis.query.filter_by(slug=slug).first_or_404()
    return render_template("report.html", a=analysis)


@main_bp.route("/report/<slug>/export")
def export_csv(slug):
    """Export keyword analysis as CSV."""
    analysis = MatchAnalysis.query.filter_by(slug=slug).first_or_404()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Type", "Keyword"])
    for kw in analysis.matched_keywords:
        writer.writerow(["Matched", kw])
    for kw in analysis.missing_keywords:
        writer.writerow(["Missing", kw])

    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode()),
        mimetype="text/csv",
        as_attachment=True,
        download_name=f"resumelens_{slug}_keywords.csv",
    )


@main_bp.route("/api/report/<slug>")
def api_report(slug):
    analysis = MatchAnalysis.query.filter_by(slug=slug).first_or_404()
    return jsonify({
        "slug": analysis.slug,
        "overall_match_score": analysis.overall_match_score,
        "radar_scores": {
            "skills": analysis.score_skills,
            "experience": analysis.score_experience,
            "education": analysis.score_education,
            "projects": analysis.score_projects,
            "formatting": analysis.score_formatting,
        },
        "matched_keywords": analysis.matched_keywords,
        "missing_keywords": analysis.missing_keywords,
        "ai_summary": analysis.ai_summary,
        "ai_strengths": analysis.ai_strengths,
        "ai_gaps": analysis.ai_gaps,
        "section_feedback": analysis.ai_section_feedback,
        "rewrite_suggestions": analysis.ai_rewrite_suggestions,
    })


@main_bp.route("/history")
def history():
    analyses = MatchAnalysis.query.order_by(MatchAnalysis.created_at.desc()).limit(50).all()
    return render_template("history.html", analyses=analyses)

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json

db = SQLAlchemy()


class MatchAnalysis(db.Model):
    """Stores each resume vs JD analysis result."""

    __tablename__ = "match_analyses"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(100), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Input metadata
    resume_filename = db.Column(db.String(255), nullable=False)
    jd_snippet = db.Column(db.String(300), nullable=False)   # first 300 chars of JD

    # TF-IDF computed scores
    overall_match_score = db.Column(db.Float, nullable=False, default=0.0)
    _missing_keywords = db.Column("missing_keywords", db.Text, nullable=False, default="[]")
    _matched_keywords = db.Column("matched_keywords", db.Text, nullable=False, default="[]")

    # Section scores (0-100 each)
    score_skills = db.Column(db.Integer, default=0)
    score_experience = db.Column(db.Integer, default=0)
    score_education = db.Column(db.Integer, default=0)
    score_projects = db.Column(db.Integer, default=0)
    score_formatting = db.Column(db.Integer, default=0)

    # AI output
    ai_summary = db.Column(db.Text, nullable=False, default="")
    _ai_section_feedback = db.Column("ai_section_feedback", db.Text, nullable=False, default="{}")
    _ai_rewrite_suggestions = db.Column("ai_rewrite_suggestions", db.Text, nullable=False, default="[]")
    _ai_strengths = db.Column("ai_strengths", db.Text, nullable=False, default="[]")
    _ai_gaps = db.Column("ai_gaps", db.Text, nullable=False, default="[]")

    @property
    def missing_keywords(self):
        return json.loads(self._missing_keywords)

    @missing_keywords.setter
    def missing_keywords(self, v):
        self._missing_keywords = json.dumps(v)

    @property
    def matched_keywords(self):
        return json.loads(self._matched_keywords)

    @matched_keywords.setter
    def matched_keywords(self, v):
        self._matched_keywords = json.dumps(v)

    @property
    def ai_section_feedback(self):
        return json.loads(self._ai_section_feedback)

    @ai_section_feedback.setter
    def ai_section_feedback(self, v):
        self._ai_section_feedback = json.dumps(v)

    @property
    def ai_rewrite_suggestions(self):
        return json.loads(self._ai_rewrite_suggestions)

    @ai_rewrite_suggestions.setter
    def ai_rewrite_suggestions(self, v):
        self._ai_rewrite_suggestions = json.dumps(v)

    @property
    def ai_strengths(self):
        return json.loads(self._ai_strengths)

    @ai_strengths.setter
    def ai_strengths(self, v):
        self._ai_strengths = json.dumps(v)

    @property
    def ai_gaps(self):
        return json.loads(self._ai_gaps)

    @ai_gaps.setter
    def ai_gaps(self, v):
        self._ai_gaps = json.dumps(v)

    @property
    def radar_scores(self):
        return [
            self.score_skills,
            self.score_experience,
            self.score_education,
            self.score_projects,
            self.score_formatting,
        ]

    def __repr__(self):
        return f"<MatchAnalysis slug={self.slug} score={self.overall_match_score}>"

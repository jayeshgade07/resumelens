import re
import math
import numpy as np
from collections import Counter


# Common English stopwords to filter out
STOPWORDS = {
    "a","an","the","and","or","but","in","on","at","to","for","of","with",
    "by","from","up","about","into","through","is","are","was","were","be",
    "been","being","have","has","had","do","does","did","will","would","could",
    "should","may","might","shall","can","need","dare","ought","used","i","you",
    "he","she","it","we","they","me","him","her","us","them","my","your","his",
    "its","our","their","this","that","these","those","who","which","what",
    "as","if","when","than","then","so","yet","both","either","not","no","nor",
    "just","also","more","most","other","some","such","only","own","same","than",
    "too","very","s","t","don","ll","re","ve","m","d","all","any","each","few",
}


def tokenize(text: str) -> list:
    """Lowercase, split on non-word chars, remove stopwords and short tokens."""
    tokens = re.findall(r"\b[a-zA-Z][a-zA-Z0-9+#.]*\b", text.lower())
    return [t for t in tokens if t not in STOPWORDS and len(t) > 1]


def compute_tfidf_vectors(doc1: str, doc2: str) -> tuple:
    """
    Compute TF-IDF vectors for two documents using NumPy.
    Returns (vec1, vec2, vocabulary).

    TF  = term_count / total_terms  (frequency in document)
    IDF = log(N / df)               (N=2 docs, df=docs containing term)
    """
    tokens1 = tokenize(doc1)
    tokens2 = tokenize(doc2)

    # Build vocabulary from union of both docs
    vocab = sorted(set(tokens1) | set(tokens2))
    word_to_idx = {w: i for i, w in enumerate(vocab)}
    N = len(vocab)

    # Term frequency
    def tf_vector(tokens):
        count = Counter(tokens)
        total = len(tokens) if tokens else 1
        vec = np.zeros(N, dtype=np.float64)
        for word, cnt in count.items():
            if word in word_to_idx:
                vec[word_to_idx[word]] = cnt / total
        return vec

    tf1 = tf_vector(tokens1)
    tf2 = tf_vector(tokens2)

    # IDF: log(N_docs / (1 + df)) — smoothed
    df = np.zeros(N, dtype=np.float64)
    for i, word in enumerate(vocab):
        doc_count = (word in set(tokens1)) + (word in set(tokens2))
        df[i] = doc_count

    idf = np.log((2.0 + 1) / (df + 1)) + 1.0  # sklearn-style smooth IDF

    tfidf1 = tf1 * idf
    tfidf2 = tf2 * idf

    return tfidf1, tfidf2, vocab


def cosine_similarity(vec1: np.ndarray, vec2: np.ndarray) -> float:
    """Cosine similarity between two NumPy vectors."""
    norm1 = np.linalg.norm(vec1)
    norm2 = np.linalg.norm(vec2)
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return float(np.dot(vec1, vec2) / (norm1 * norm2))


def get_keyword_overlap(resume_text: str, jd_text: str) -> dict:
    """
    Full TF-IDF analysis:
    - Overall cosine similarity score (0-100)
    - Matched keywords (important JD words found in resume)
    - Missing keywords (important JD words absent from resume)
    """
    tfidf_resume, tfidf_jd, vocab = compute_tfidf_vectors(resume_text, jd_text)

    similarity = cosine_similarity(tfidf_resume, tfidf_jd)
    overall_score = round(min(similarity * 150, 100), 1)  # scale to 0-100

    # Find top JD keywords by TF-IDF weight
    jd_token_set = set(tokenize(jd_text))
    resume_token_set = set(tokenize(resume_text))

    # Top 40 JD keywords ranked by TF-IDF weight
    jd_keyword_scores = []
    for i, word in enumerate(vocab):
        if word in jd_token_set and tfidf_jd[i] > 0:
            jd_keyword_scores.append((word, float(tfidf_jd[i])))

    jd_keyword_scores.sort(key=lambda x: -x[1])
    top_jd_keywords = [w for w, _ in jd_keyword_scores[:40]]

    matched = [kw for kw in top_jd_keywords if kw in resume_token_set]
    missing = [kw for kw in top_jd_keywords if kw not in resume_token_set]

    return {
        "overall_score": overall_score,
        "matched_keywords": matched[:20],
        "missing_keywords": missing[:20],
        "vocab_size": len(vocab),
    }


def score_sections(sections: dict, jd_text: str) -> dict:
    """
    Score each resume section against the JD using cosine similarity.
    Returns scores 0-100 per section.
    """
    section_scores = {}
    jd_tokens = tokenize(jd_text)

    section_map = {
        "skills": "score_skills",
        "experience": "score_experience",
        "education": "score_education",
        "projects": "score_projects",
    }

    for section, key in section_map.items():
        section_text = sections.get(section, "")
        if not section_text.strip():
            section_scores[key] = 30  # default if section not found
            continue
        v1, v2, _ = compute_tfidf_vectors(section_text, jd_text)
        sim = cosine_similarity(v1, v2)
        section_scores[key] = min(int(sim * 160), 100)

    # Formatting score — heuristic based on section detection
    detected = sum(1 for s in ["skills", "experience", "education", "projects"]
                   if sections.get(s, "").strip())
    section_scores["score_formatting"] = min(detected * 22 + 12, 100)

    return section_scores

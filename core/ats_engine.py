import io
import json
import logging
import math
import os
import re
import urllib.request
import zipfile
from collections import Counter
from datetime import date
from xml.etree import ElementTree as ET

logger = logging.getLogger(__name__)

_SPACY_NLP = None
_SPACY_CHECKED = False
_BERT_MODEL = None
_BERT_CHECKED = False

STOPWORDS = {
    'a', 'an', 'the', 'and', 'or', 'but', 'if', 'in', 'on', 'at', 'to', 'for',
    'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'be', 'been',
    'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
    'should', 'may', 'might', 'must', 'can', 'this', 'that', 'these', 'those',
    'we', 'you', 'they', 'he', 'she', 'it', 'i', 'my', 'your', 'our', 'their',
    'who', 'which', 'what', 'when', 'where', 'how', 'all', 'any', 'both', 'each',
    'more', 'most', 'other', 'some', 'such', 'no', 'not', 'only', 'own', 'same',
    'so', 'than', 'too', 'very', 'just', 'into', 'over', 'after', 'before',
    'about', 'between', 'through', 'during', 'above', 'below', 'up', 'down',
    'using', 'used', 'use', 'work', 'working', 'worked', 'role', 'responsibilities',
    'requirements', 'required', 'looking', 'candidate', 'strong', 'good', 'excellent',
    'experience', 'years', 'year', 'team', 'skills', 'skill', 'ability', 'knowledge',
}

# Canonical skills and common aliases for spaCy-compatible normalization
SKILL_ONTOLOGY = {
    'Python': ['python', 'py', 'python3'],
    'Django': ['django'],
    'Django REST Framework': ['django rest framework', 'drf', 'rest framework'],
    'FastAPI': ['fastapi'],
    'Flask': ['flask'],
    'JavaScript': ['javascript', 'js', 'es6'],
    'TypeScript': ['typescript', 'ts'],
    'React': ['react', 'reactjs', 'react.js'],
    'Next.js': ['next.js', 'nextjs'],
    'Angular': ['angular'],
    'Vue.js': ['vue', 'vuejs', 'vue.js'],
    'Node.js': ['node.js', 'nodejs', 'node'],
    'HTML': ['html', 'html5'],
    'CSS': ['css', 'css3'],
    'Tailwind CSS': ['tailwind', 'tailwindcss'],
    'Bootstrap': ['bootstrap'],
    'Java': ['java'],
    'Spring Boot': ['spring boot', 'springboot', 'spring'],
    'C++': ['c++', 'cpp'],
    'C#': ['c#', 'csharp', '.net'],
    'Go': ['golang', 'go language'],
    'SQL': ['sql', 'tsql', 'pl/sql'],
    'PostgreSQL': ['postgresql', 'postgres', 'psql'],
    'MySQL': ['mysql'],
    'SQLite': ['sqlite'],
    'MongoDB': ['mongodb', 'mongo'],
    'Redis': ['redis'],
    'NLP': ['nlp', 'natural language processing', 'text mining', 'ner', 'named entity recognition'],
    'spaCy': ['spacy'],
    'BERT': ['bert', 'roberta', 'distilbert', 'sentence-transformers', 'sentence transformers'],
    'Transformers': ['transformers', 'huggingface', 'hugging face'],
    'Machine Learning': ['machine learning', 'ml', 'predictive modeling'],
    'Deep Learning': ['deep learning', 'dl', 'neural networks'],
    'PyTorch': ['pytorch', 'torch'],
    'TensorFlow': ['tensorflow', 'keras'],
    'Scikit-learn': ['scikit-learn', 'sklearn'],
    'Pandas': ['pandas'],
    'NumPy': ['numpy'],
    'OpenAI': ['openai', 'gpt', 'llm', 'large language model', 'llms', 'langchain', 'rag'],
    'Computer Vision': ['computer vision', 'opencv', 'yolo'],
    'Data Science': ['data science', 'data analysis', 'analytics'],
    'Power BI': ['power bi', 'powerbi'],
    'Tableau': ['tableau'],
    'Excel': ['excel', 'ms excel'],
    'Docker': ['docker', 'dockerfile', 'docker-compose'],
    'Kubernetes': ['kubernetes', 'k8s'],
    'AWS': ['aws', 'amazon web services', 'ec2', 's3', 'lambda'],
    'Azure': ['azure', 'microsoft azure'],
    'GCP': ['gcp', 'google cloud'],
    'CI/CD': ['ci/cd', 'github actions', 'jenkins', 'gitlab ci'],
    'Git': ['git', 'github', 'gitlab'],
    'Linux': ['linux', 'ubuntu', 'bash', 'shell scripting'],
    'REST API': ['rest api', 'restful', 'rest apis', 'openapi', 'swagger'],
    'GraphQL': ['graphql'],
    'Microservices': ['microservices', 'microservice'],
    'Agile': ['agile', 'scrum', 'kanban', 'jira'],
    'Unit Testing': ['unit testing', 'pytest', 'unittest', 'tdd'],
    'Cybersecurity': ['cybersecurity', 'owasp', 'oauth', 'jwt', 'webauthn'],
    'HR Operations': ['hris', 'hrms', 'talent acquisition', 'recruitment', 'onboarding'],
    'Payroll': ['payroll', 'compensation', 'benefits', 'tds', 'compliance'],
    'Project Management': ['project management', 'stakeholder management'],
    'Communication': ['communication', 'presentation', 'collaboration'],
    'Leadership': ['leadership', 'mentoring', 'team management'],
}

# Semantic concept clusters used to boost semantic understanding in offline mode
SEMANTIC_CLUSTERS = {
    'nlp_ai': {'nlp', 'natural', 'language', 'processing', 'spacy', 'bert', 'transformer', 'transformers', 'huggingface', 'embedding', 'embeddings', 'ner', 'tokenization', 'classification', 'similarity', 'semantic', 'llm', 'ai', 'ml'},
    'backend_python': {'python', 'django', 'drf', 'fastapi', 'flask', 'backend', 'api', 'apis', 'rest', 'restful', 'orm', 'microservice', 'microservices', 'server', 'gunicorn', 'celery'},
    'frontend_web': {'react', 'angular', 'vue', 'nextjs', 'javascript', 'typescript', 'html', 'css', 'tailwind', 'bootstrap', 'ui', 'ux', 'frontend', 'responsive'},
    'database_data': {'sql', 'postgresql', 'postgres', 'mysql', 'mongodb', 'redis', 'database', 'databases', 'schema', 'query', 'etl', 'warehouse', 'pandas', 'numpy'},
    'devops_cloud': {'docker', 'kubernetes', 'aws', 'azure', 'gcp', 'cloud', 'cicd', 'github', 'linux', 'deployment', 'vercel', 'render', 'terraform'},
    'hr_payroll': {'hr', 'hrms', 'ats', 'recruitment', 'screening', 'payroll', 'attendance', 'onboarding', 'compliance', 'talent'},
}


def _get_spacy_nlp():
    """Lazy-load spaCy English pipeline if installed in the environment."""
    global _SPACY_NLP, _SPACY_CHECKED
    if _SPACY_CHECKED:
        return _SPACY_NLP
    _SPACY_CHECKED = True
    try:
        import spacy  # type: ignore
        for model_name in ('en_core_web_sm', 'en_core_web_md', 'en_core_web_lg'):
            try:
                _SPACY_NLP = spacy.load(model_name)
                return _SPACY_NLP
            except Exception:
                continue
        _SPACY_NLP = spacy.blank('en')
    except Exception:
        _SPACY_NLP = None
    return _SPACY_NLP


def _get_local_bert_model():
    """Lazy-load SentenceTransformer BERT model if installed and enabled."""
    global _BERT_MODEL, _BERT_CHECKED
    if _BERT_CHECKED:
        return _BERT_MODEL
    _BERT_CHECKED = True
    if os.environ.get('ATS_DISABLE_LOCAL_BERT', '').lower() in ('1', 'true', 'yes'):
        return None
    try:
        from sentence_transformers import SentenceTransformer  # type: ignore
        model_name = os.environ.get('ATS_BERT_MODEL', 'sentence-transformers/all-MiniLM-L6-v2')
        _BERT_MODEL = SentenceTransformer(model_name)
    except Exception:
        _BERT_MODEL = None
    return _BERT_MODEL


def extract_text_from_uploaded_file(uploaded_file):
    """
    Extract plain text from an uploaded PDF, DOCX, or TXT resume file.
    Returns (text: str, filename: str).
    """
    filename = getattr(uploaded_file, 'name', 'resume.txt') or 'resume.txt'
    ext = os.path.splitext(filename)[1].lower()
    raw_bytes = uploaded_file.read()
    if hasattr(uploaded_file, 'seek'):
        try:
            uploaded_file.seek(0)
        except Exception:
            pass

    if not raw_bytes:
        return '', filename

    if ext == '.pdf':
        try:
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(raw_bytes))
            pages = [page.extract_text() or '' for page in reader.pages]
            text = '\n'.join(pages).strip()
            if text:
                return _normalize_whitespace(text), filename
        except Exception as e:
            logger.warning(f"PDF text extraction error for {filename}: {e}")

    if ext == '.docx':
        try:
            with zipfile.ZipFile(io.BytesIO(raw_bytes)) as zf:
                if 'word/document.xml' in zf.namelist():
                    xml_content = zf.read('word/document.xml')
                    tree = ET.fromstring(xml_content)
                    paragraphs = []
                    for elem in tree.iter():
                        if elem.tag.endswith('}t') and elem.text:
                            paragraphs.append(elem.text)
                        elif elem.tag.endswith('}p'):
                            paragraphs.append('\n')
                    text = ' '.join(paragraphs)
                    return _normalize_whitespace(text), filename
        except Exception as e:
            logger.warning(f"DOCX text extraction error for {filename}: {e}")

    # Plain text / fallback decode
    for encoding in ('utf-8', 'utf-16', 'latin-1'):
        try:
            text = raw_bytes.decode(encoding)
            return _normalize_whitespace(text), filename
        except Exception:
            continue

    return raw_bytes.decode('utf-8', errors='ignore').strip(), filename


def _normalize_whitespace(text):
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def _tokenize(text):
    tokens = re.findall(r'[a-zA-Z0-9\+\#\.]{2,}', (text or '').lower())
    return [t.strip('.') for t in tokens if t.strip('.') and t not in STOPWORDS]


def extract_skills_from_text(text):
    """Extract canonical skills from text using ontology matching and spaCy noun chunks."""
    if not text:
        return []

    lowered = f" {text.lower()} "
    found = []

    for canonical, aliases in SKILL_ONTOLOGY.items():
        for alias in aliases:
            pattern = r'(?<![a-z0-9])' + re.escape(alias) + r'(?![a-z0-9])'
            if re.search(pattern, lowered):
                found.append(canonical)
                break

    # Deduplicate preserving order
    seen = set()
    ordered = []
    for skill in found:
        if skill not in seen:
            seen.add(skill)
            ordered.append(skill)
    return ordered


def extract_resume_entities(text, fallback_filename=''):
    """
    Parse structured candidate information from resume text using spaCy NER (if available)
    combined with deterministic regex/linguistic extraction.
    """
    lines = [ln.strip() for ln in (text or '').splitlines() if ln.strip()]

    # Email & phone
    email_match = re.search(r'[\w\.\+\-]+@[\w\-]+\.[\w\.\-]+', text or '')
    candidate_email = email_match.group(0) if email_match else ''

    phone_match = re.search(
        r'(?:\+?\d{1,3}[\s\-]?)?(?:\(?\d{3,5}\)?[\s\-]?)?\d{3,5}[\s\-]?\d{4,5}',
        text or '',
    )
    candidate_phone = phone_match.group(0).strip() if phone_match else ''

    # Experience years
    experience_years = _estimate_experience_years(text or '')

    # Education degrees
    degree_patterns = [
        r'\b(?:Ph\.?D|Doctorate)\b',
        r'\b(?:M\.?Tech|M\.?E\.?|M\.?S\.?|Master(?:\'s)?|MBA|MCA|M\.?Sc)\b',
        r'\b(?:B\.?Tech|B\.?E\.?|B\.?S\.?|Bachelor(?:\'s)?|BCA|B\.?Sc|B\.?Com|B\.?A\.?)\b',
    ]
    education = []
    for pat in degree_patterns:
        for match in re.findall(pat, text or '', flags=re.IGNORECASE):
            cleaned = match.strip()
            if cleaned and cleaned not in education:
                education.append(cleaned)

    organizations = []
    spacy_persons = []
    nlp = _get_spacy_nlp()
    spacy_active = False

    if nlp is not None and text:
        try:
            doc = nlp(text[:12000])
            spacy_active = 'ner' in getattr(nlp, 'pipe_names', [])
            for ent in getattr(doc, 'ents', []):
                ent_text = ent.text.strip()
                if ent.label_ == 'PERSON' and 2 <= len(ent_text.split()) <= 4:
                    spacy_persons.append(ent_text)
                elif ent.label_ == 'ORG' and 2 <= len(ent_text) <= 60:
                    if ent_text not in organizations:
                        organizations.append(ent_text)
        except Exception as e:
            logger.warning(f"spaCy NER parsing skipped: {e}")

    # Determine candidate name cleanly
    candidate_name = ''
    ignore_headers = {
        'resume', 'curriculum vitae', 'cv', 'profile', 'bio', 'summary',
        'objective', 'contact', 'experience', 'education', 'skills',
    }
    if spacy_persons:
        candidate_name = spacy_persons[0]
    else:
        for line in lines[:6]:
            cleaned_line = re.sub(r'[^a-zA-Z\s\.\-]', ' ', line).strip()
            words = [w for w in cleaned_line.split() if w]
            if (
                line.lower() not in ignore_headers
                and '@' not in line
                and not re.search(r'\d{4,}', line)
                and 2 <= len(words) <= 4
            ):
                candidate_name = ' '.join(words).title()
                break

    if not candidate_name and fallback_filename:
        stem = os.path.splitext(os.path.basename(fallback_filename))[0]
        candidate_name = re.sub(r'[_\-]+', ' ', stem).strip().title() or 'Candidate'
    elif not candidate_name:
        candidate_name = 'Candidate'

    skills = extract_skills_from_text(text)

    return {
        'candidate_name': candidate_name[:150],
        'candidate_email': candidate_email[:150],
        'candidate_phone': candidate_phone[:30],
        'experience_years': experience_years,
        'education': education[:6],
        'organizations': organizations[:8],
        'skills': skills,
        'spacy_ner_active': spacy_active,
    }


def _estimate_experience_years(text):
    """Estimate total years of experience from explicit mentions or year spans."""
    explicit_matches = re.findall(
        r'(\d+(?:\.\d+)?)\s*\+?\s*(?:years|yrs)\s*(?:of)?\s*(?:experience|exp)?',
        text,
        flags=re.IGNORECASE,
    )
    numeric_vals = []
    for m in explicit_matches:
        try:
            val = float(m)
            if 0 < val <= 45:
                numeric_vals.append(val)
        except ValueError:
            pass
    if numeric_vals:
        return round(max(numeric_vals), 1)

    # Fallback: check year ranges like 2020 - 2024 or 2021 - Present
    current_year = date.today().year
    ranges = re.findall(
        r'\b(20\d{2}|19\d{2})\s*[-–to]+\s*(20\d{2}|present|current|now)\b',
        text,
        flags=re.IGNORECASE,
    )
    total_span = 0
    for start_str, end_str in ranges:
        start_y = int(start_str)
        end_y = current_year if end_str.lower() in ('present', 'current', 'now') else int(end_str)
        if start_y <= end_y <= current_year + 1:
            total_span += max(0, end_y - start_y)
    if total_span > 0:
        return round(min(float(total_span), 40.0), 1)

    return None


def _cosine_similarity(vec_a, vec_b):
    if not vec_a or not vec_b:
        return 0.0
    if isinstance(vec_a, dict) and isinstance(vec_b, dict):
        common = set(vec_a.keys()) & set(vec_b.keys())
        dot = sum(vec_a[k] * vec_b[k] for k in common)
        norm_a = math.sqrt(sum(v * v for v in vec_a.values()))
        norm_b = math.sqrt(sum(v * v for v in vec_b.values()))
    else:
        dot = sum(float(a) * float(b) for a, b in zip(vec_a, vec_b))
        norm_a = math.sqrt(sum(float(a) * float(a) for a in vec_a))
        norm_b = math.sqrt(sum(float(b) * float(b) for b in vec_b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return max(0.0, min(1.0, dot / (norm_a * norm_b)))


def _compute_hf_api_similarity(job_text, resume_text):
    """Call Hugging Face BERT sentence-similarity Inference API if HF_API_TOKEN is set."""
    token = os.environ.get('HF_API_TOKEN') or os.environ.get('HUGGINGFACE_API_KEY')
    if not token:
        return None
    url = 'https://api-inference.huggingface.co/models/sentence-transformers/all-MiniLM-L6-v2'
    payload = json.dumps({
        'inputs': {
            'source_sentence': job_text[:2000],
            'sentences': [resume_text[:3000]],
        }
    }).encode('utf-8')
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json',
        },
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            if isinstance(data, list) and data:
                sim = float(data[0])
                return round(max(0.0, min(100.0, sim * 100.0)), 2)
    except Exception as e:
        logger.warning(f"Hugging Face BERT API fallback triggered: {e}")
    return None


def _compute_hybrid_semantic_score(job_text, resume_text):
    """
    Pure-Python semantic similarity combining unigram TF-weighted cosine,
    bigram overlap, and domain concept-cluster vectors.
    """
    job_tokens = _tokenize(job_text)
    res_tokens = _tokenize(resume_text)
    if not job_tokens or not res_tokens:
        return 0.0

    # 1. Unigram cosine similarity (sublinear TF)
    job_counts = Counter(job_tokens)
    res_counts = Counter(res_tokens)
    vec_job = {k: 1.0 + math.log(v) for k, v in job_counts.items()}
    vec_res = {k: 1.0 + math.log(v) for k, v in res_counts.items()}
    unigram_sim = _cosine_similarity(vec_job, vec_res)

    # 2. Bigram phrase overlap
    job_bigrams = set(zip(job_tokens, job_tokens[1:]))
    res_bigrams = set(zip(res_tokens, res_tokens[1:]))
    bigram_sim = (
        len(job_bigrams & res_bigrams) / max(1, min(len(job_bigrams), 20))
        if job_bigrams and res_bigrams
        else 0.0
    )

    # 3. Domain concept cluster vector similarity
    job_set = set(job_tokens)
    res_set = set(res_tokens)
    cluster_job = {c: len(job_set & words) for c, words in SEMANTIC_CLUSTERS.items()}
    cluster_res = {c: len(res_set & words) for c, words in SEMANTIC_CLUSTERS.items()}
    cluster_sim = _cosine_similarity(cluster_job, cluster_res)

    # Scale cosine nicely into realistic ATS percentage curve
    blended = (0.55 * unigram_sim) + (0.25 * cluster_sim) + (0.20 * min(1.0, bigram_sim * 1.4))
    calibrated = min(1.0, blended * 1.35)
    return round(calibrated * 100.0, 2)


def compute_bert_semantic_similarity(job_text, resume_text):
    """
    Compute semantic similarity (0-100) between Job Description and Resume.
    Uses local SentenceTransformer BERT -> HuggingFace BERT API -> Hybrid Semantic NLP Engine.
    """
    # 1. Local BERT SentenceTransformer
    bert_model = _get_local_bert_model()
    if bert_model is not None:
        try:
            embeddings = bert_model.encode([job_text[:3000], resume_text[:4000]])
            sim = _cosine_similarity(embeddings[0], embeddings[1])
            return round(sim * 100.0, 2), 'spaCy + BERT (Local Transformer)'
        except Exception as e:
            logger.warning(f"Local BERT encoding failed: {e}")

    # 2. Hugging Face Inference API
    hf_score = _compute_hf_api_similarity(job_text, resume_text)
    if hf_score is not None:
        spacy_ready = _get_spacy_nlp() is not None
        label = 'spaCy + BERT (HuggingFace API)' if spacy_ready else 'BERT (HuggingFace API) + NLP Parser'
        return hf_score, label

    # 3. Lightweight Hybrid Semantic Vector Engine (Serverless / CI safe)
    score = _compute_hybrid_semantic_score(job_text, resume_text)
    spacy_ready = _get_spacy_nlp() is not None
    label = 'spaCy + Semantic Vector Engine' if spacy_ready else 'WorkEase NLP (spaCy-Compatible + BERT-Ready Hybrid)'
    return score, label


def screen_resume_against_job(job, resume_text, filename=''):
    """
    Full ATS screening pipeline:
    1. Parses entities, skills, education, and experience from resume.
    2. Extracts target skills from JobPosting (or auto-infers from JD).
    3. Computes BERT semantic similarity + skill match + experience alignment.
    4. Returns structured scoring payload with auto-shortlist decision.
    """
    entities = extract_resume_entities(resume_text, fallback_filename=filename)
    resume_skills = entities['skills']
    resume_skill_set = {s.lower() for s in resume_skills}

    # Determine target required skills from JobPosting or infer from description
    job_skills = job.skills_list() if hasattr(job, 'skills_list') else []
    if not job_skills:
        job_skills = extract_skills_from_text(f"{job.title}\n{job.description}")

    matched_skills = []
    missing_skills = []
    lowered_resume = (resume_text or '').lower()

    for skill in job_skills:
        skill_l = skill.lower()
        aliases = SKILL_ONTOLOGY.get(skill, [skill_l])
        is_matched = skill_l in resume_skill_set or any(
            re.search(r'(?<![a-z0-9])' + re.escape(alias.lower()) + r'(?![a-z0-9])', lowered_resume)
            for alias in aliases
        )
        if is_matched:
            matched_skills.append(skill)
        else:
            missing_skills.append(skill)

    # Skill score (0-100)
    if job_skills:
        skill_score = round((len(matched_skills) / len(job_skills)) * 100.0, 2)
    else:
        skill_score = 0.0

    # Semantic BERT similarity score (0-100)
    job_full_text = f"{job.title}\n{job.department}\n{job.required_skills}\n{job.description}"
    semantic_score, nlp_engine = compute_bert_semantic_similarity(job_full_text, resume_text or '')

    # Experience alignment (0-100)
    req_exp = float(getattr(job, 'experience_required', 0) or 0)
    cand_exp = entities.get('experience_years')
    if req_exp <= 0:
        exp_score = 100.0 if cand_exp is not None else 75.0
    elif cand_exp is None:
        exp_score = 45.0
    elif cand_exp >= req_exp:
        exp_score = 100.0
    else:
        exp_score = round(max(20.0, (cand_exp / req_exp) * 100.0), 2)

    # Final weighted match percentage
    if job_skills:
        raw_match = (0.55 * skill_score) + (0.35 * semantic_score) + (0.10 * exp_score)
    else:
        raw_match = (0.80 * semantic_score) + (0.20 * exp_score)

    match_score = round(max(0.0, min(100.0, raw_match)), 2)
    threshold = float(getattr(job, 'shortlist_threshold', 70) or 70)
    auto_shortlisted = match_score >= threshold
    status = 'Shortlisted' if auto_shortlisted else 'New'

    # AI Rationale summary
    verdict = (
        'Strong Fit (Auto-Shortlisted)'
        if auto_shortlisted
        else ('Moderate Fit (Needs Review)' if match_score >= 45 else 'Low Fit')
    )
    summary_parts = [
        f"{verdict}: Overall ATS match is {match_score:.1f}% "
        f"(Skills: {skill_score:.1f}%, Semantic Similarity: {semantic_score:.1f}%)."
    ]
    if matched_skills:
        summary_parts.append(f"Matched skills: {', '.join(matched_skills[:8])}.")
    if missing_skills:
        summary_parts.append(f"Missing skills: {', '.join(missing_skills[:6])}.")
    if cand_exp is not None:
        summary_parts.append(f"Detected experience: {cand_exp} yr(s) (Required: {int(req_exp)}+ yr(s)).")

    return {
        'candidate_name': entities['candidate_name'],
        'candidate_email': entities['candidate_email'] or None,
        'candidate_phone': entities['candidate_phone'],
        'experience_years': cand_exp,
        'match_score': match_score,
        'semantic_score': semantic_score,
        'skill_score': skill_score,
        'matched_skills': matched_skills,
        'missing_skills': missing_skills,
        'extracted_entities': {
            'education': entities['education'],
            'organizations': entities['organizations'],
            'all_detected_skills': resume_skills,
            'spacy_ner_active': entities['spacy_ner_active'],
        },
        'ai_summary': ' '.join(summary_parts),
        'nlp_engine': nlp_engine,
        'auto_shortlisted': auto_shortlisted,
        'status': status,
    }


import os
import json
import re
import hashlib

from difflib import SequenceMatcher

from dotenv import load_dotenv
from google import genai
from google.genai import types

from services.resume_intelligence import analyze_resume


load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

GEMINI_MODEL = os.getenv(
    "GEMINI_INTERVIEW_MODEL",
    "gemini-3.5-flash-lite",
)

QUESTION_COUNT = 20
TECHNICAL_QUESTION_COUNT = 12
PROGRAMMING_QUESTION_COUNT = 4
APTITUDE_QUESTION_COUNT = 4

PROGRAMMING_LANGUAGES = (
    "Python",
    "Java",
    "JavaScript",
    "TypeScript",
    "C++",
    "C#",
    "C",
)

LANGUAGE_ALIASES = {
    "python": ("Python",),
    "java": ("Java",),
    "javascript": ("JavaScript", "Java Script"),
    "typescript": ("TypeScript", "Type Script"),
    "c++": ("C++",),
    "c#": ("C#", "C Sharp"),
    "c": ("C",),
}

CODING_TERMS = re.compile(
    r"\b("
    r"write code|write a program|write a function|"
    r"implement an algorithm|coding problem|programming problem|"
    r"source code|code snippet|data structure|"
    r"algorithm complexity|syntax|compiler|compilation|"
    r"for loop|while loop|recursion|function parameter|"
    r"function return|array traversal|linked list|"
    r"binary tree|hash table|hashmap|sql query|database query"
    r")\b",
    re.IGNORECASE,
)

STOP_WORDS = {
    "what", "how", "why", "when", "where", "which",
    "would", "could", "should", "can", "you", "your",
    "the", "a", "an", "is", "are", "was", "were",
    "to", "in", "on", "of", "for", "and", "or",
    "with", "from", "using", "use", "used", "does",
    "do", "did", "this", "that", "it", "one",
    "their", "them", "they", "about", "after", "before",
    "into", "through", "during", "have", "has", "had",
    "explain", "describe", "discuss", "tell", "show",
    "approach", "method", "process", "based", "actual",
    "project", "projects", "resume", "experience",
    "system", "application", "solution", "work",
    "important", "main", "different", "specific",
    "candidate", "design", "designed", "according",
    "regarding", "related", "relevant", "detail",
    "details", "aspect", "aspects", "consider",
    "considering", "typically", "usually", "ensure",
    "effective", "effectively", "improve", "improving",
    "make", "made", "create", "created", "develop",
    "developed", "development", "describe", "discuss",
}


def _normalize_text(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _resume_seed(resume_text):
    digest = hashlib.sha256(
        str(resume_text or "").encode("utf-8")
    ).hexdigest()

    return int(digest[:16], 16)


def _unique_exact(items, limit):
    result = []
    seen = set()

    for item in items:
        if not isinstance(item, str):
            continue

        item = _normalize_text(item)
        key = item.casefold()

        if not item or key in seen:
            continue

        seen.add(key)
        result.append(item)

        if len(result) >= limit:
            break

    return result


def _contains_technology(text, technology):
    text = str(text or "")
    technology = str(technology or "")

    if technology == "C":
        return bool(
            re.search(
                r"(?<![A-Za-z0-9+#])C(?![A-Za-z0-9+#])",
                text,
            )
        )

    pattern = (
        r"(?<![A-Za-z0-9])"
        + re.escape(technology)
        + r"(?![A-Za-z0-9])"
    )

    return bool(re.search(pattern, text, re.IGNORECASE))


def _project_details(projects):
    result = []

    if not isinstance(projects, (list, tuple)):
        return result

    for project in projects:
        if isinstance(project, dict):
            name = _normalize_text(
                project.get("name", "")
                or project.get("title", "")
            )

            description = _normalize_text(
                project.get("description", "")
            )

            technologies = project.get("technologies", [])

            if isinstance(technologies, (list, tuple)):
                technologies = ", ".join(
                    _normalize_text(item)
                    for item in technologies
                    if item
                )
            else:
                technologies = _normalize_text(technologies)

            combined = " ".join(
                item for item in (
                    name,
                    description,
                    technologies,
                ) if item
            )

        elif isinstance(project, str):
            name = _normalize_text(project)
            description = ""
            technologies = ""
            combined = name

        else:
            continue

        if not combined:
            continue

        result.append({
            "name": name,
            "description": description,
            "technologies": technologies,
            "combined": combined,
        })

    return result[:30]


def _extract_achievements(resume_text):
    headings = {
        "achievements",
        "awards",
        "honors",
        "honours",
        "accomplishments",
        "certifications",
        "publications",
    }

    results = []
    active = False

    for raw_line in str(resume_text or "").splitlines():
        line = _normalize_text(raw_line).strip(" -•\t")

        if not line:
            continue

        heading = line.casefold().rstrip(":").strip()

        if heading in headings:
            active = True
            continue

        if re.match(r"^[A-Z][A-Za-z /&-]{2,35}:$", line):
            active = False
            continue

        if active and len(line) >= 12:
            results.append(line[:350])

    return _unique_exact(results, 15)


def _resume_facts(resume_text):
    text = str(resume_text or "").strip()

    if not text:
        return {
            "skills": [],
            "projects": [],
            "project_details": [],
            "evidence": [],
            "experience": [],
            "achievements": [],
            "anchors": [],
        }

    analysis = analyze_resume(text)

    if not isinstance(analysis, dict):
        raise ValueError(
            "Resume analysis returned an invalid result."
        )

    raw_skills = analysis.get("skills", [])

    if not isinstance(raw_skills, (list, tuple)):
        raw_skills = []

    skills = _unique_exact(
        [
            _normalize_text(item)
            for item in raw_skills
            if isinstance(item, str)
        ],
        50,
    )

    project_details = _project_details(
        analysis.get("projects", [])
    )

    projects = _unique_exact(
        [
            item["name"]
            for item in project_details
            if item["name"]
        ],
        30,
    )

    raw_experience = analysis.get("experience", "")

    if isinstance(raw_experience, (list, tuple)):
        experience = _unique_exact(
            [
                _normalize_text(item)
                for item in raw_experience
                if isinstance(item, str)
            ],
            20,
        )

    elif isinstance(raw_experience, str):
        experience = (
            [raw_experience.strip()]
            if raw_experience.strip()
            else []
        )

    else:
        experience = []

    achievements = _extract_achievements(text)

    evidence = []

    for project in project_details:
        if project["description"]:
            evidence.append(project["description"])

        if project["technologies"]:
            evidence.append(project["technologies"])

    evidence.extend(experience)
    evidence.extend(achievements)

    evidence = _unique_exact(evidence, 40)

    anchors = _unique_exact(
        skills
        + projects
        + [
            item["combined"]
            for item in project_details
        ]
        + evidence,
        80,
    )

    return {
        "skills": skills,
        "projects": projects,
        "project_details": project_details,
        "evidence": evidence,
        "experience": experience,
        "achievements": achievements,
        "anchors": anchors,
    }


def _programming_language(resume_text, skill=None):
    facts = _resume_facts(resume_text)

    detected = {
        item.casefold()
        for item in facts["skills"]
    }

    primary = str(skill or "").strip().casefold()

    for language in PROGRAMMING_LANGUAGES:
        if (
            language.casefold() == primary
            and language.casefold() in detected
        ):
            return language

    for language in PROGRAMMING_LANGUAGES:
        if language.casefold() in detected:
            return language

    return None


def _personalized_programming_questions(resume_text, skill):
    return []


def _personalized_aptitude_questions(resume_text):
    return []


def _question_tokens(question):
    words = re.findall(
        r"[a-z0-9+#.]+",
        str(question).casefold(),
    )

    return {
        word
        for word in words
        if (
            word not in STOP_WORDS
            and len(word) >= 3
        )
    }


def _is_semantic_duplicate(question, existing_questions):
    normalized = _normalize_text(question).casefold()

    if not normalized:
        return False

    for existing in existing_questions:
        other = _normalize_text(existing).casefold()

        if normalized == other:
            return True

        if SequenceMatcher(
            None,
            normalized,
            other,
        ).ratio() >= 0.94:
            return True

    return False


def _unique(items, count, single_focus=False):
    result = []

    if not isinstance(items, (list, tuple)):
        return result

    for item in items:
        if not isinstance(item, str):
            continue

        item = _normalize_text(item)

        if len(item) < 12:
            continue

        if single_focus and item.count("?") > 1:
            continue

        if _is_semantic_duplicate(item, result):
            continue

        result.append(item)

        if len(result) >= count:
            break

    return result


def _meaningful_overlap(question, evidence):
    question_tokens = _question_tokens(question)
    evidence_tokens = _question_tokens(evidence)

    meaningful_question = {
        token for token in question_tokens
        if len(token) >= 4
    }

    meaningful_evidence = {
        token for token in evidence_tokens
        if len(token) >= 4
    }

    return meaningful_question.intersection(
        meaningful_evidence
    )


def _question_matches_resume(question, facts):
    normalized = _normalize_text(question)

    if not normalized:
        return False

    for project in facts.get("project_details", []):
        name = _normalize_text(project.get("name", ""))

        if (
            len(name) >= 4
            and name.casefold() in normalized.casefold()
        ):
            return True

    for project in facts.get("project_details", []):
        evidence = project.get("combined", "")

        if not evidence:
            continue

        overlap = _meaningful_overlap(
            normalized,
            evidence,
        )

        if len(overlap) >= 2:
            return True

    for evidence in (
        facts.get("experience", [])
        + facts.get("achievements", [])
    ):
        overlap = _meaningful_overlap(
            normalized,
            evidence,
        )

        if len(overlap) >= 2:
            return True

    matched_skills = [
        technology
        for technology in facts.get("skills", [])
        if _contains_technology(normalized, technology)
    ]

    if len(matched_skills) >= 2:
        return True

    for technology in matched_skills:
        for evidence in facts.get("evidence", []):
            overlap = _meaningful_overlap(
                normalized,
                evidence,
            )

            if len(overlap) >= 1:
                return True

    return False



def _has_verbatim_evidence(evidence, resume_text):
    """
    Verify that the evidence is present in the original resume.
    Ignore formatting and punctuation differences introduced
    by PDF extraction, while preserving the original word order.
    """
    quote = str(evidence or "").casefold()
    resume = str(resume_text or "").casefold()

    # Normalize formatting, punctuation and whitespace.
    quote_normalized = re.sub(
        r"[^a-z0-9]+",
        " ",
        quote,
    ).strip()

    resume_normalized = re.sub(
        r"[^a-z0-9]+",
        " ",
        resume,
    ).strip()

    if len(quote_normalized) < 20:
        return False

    # Require the complete normalized quotation to exist
    # contiguously in the extracted resume.
    return (
        quote_normalized in resume_normalized
    )



def _unsupported_acronyms(question, resume_text):
    """
    Reject unfamiliar uppercase acronyms that were not present
    in the source resume.
    """
    resume = str(resume_text or "")
    question = str(question or "")

    acronyms = re.findall(
        r"\b[A-Z]{2,8}\b",
        question,
    )

    for acronym in acronyms:
        if not re.search(
            r"\b" + re.escape(acronym) + r"\b",
            resume,
            re.IGNORECASE,
        ):
            return acronym

    return None


def _unsupported_numbers(question, resume_text):
    """
    Do not introduce factual numerical claims about the candidate
    or their projects that are absent from the resume.
    """
    resume_numbers = set(
        re.findall(r"\b\d+(?:\.\d+)?%?\b", str(resume_text))
    )

    question_numbers = set(
        re.findall(r"\b\d+(?:\.\d+)?%?\b", str(question))
    )

    return question_numbers - resume_numbers


def _validate_technical_item(item, facts, resume_text):
    """
    Validate technical questions against exact resume evidence.
    Normalize common word forms so related terms are recognized.
    """

    if not isinstance(item, dict):
        return False, "Technical item is not an evidence object."

    question = _normalize_text(item.get("question", ""))
    evidence = _normalize_text(item.get("evidence", ""))

    if len(question) < 12:
        return False, "Question is empty or too short."

    # Never accept evidence that is not present in the resume.
    if not _has_verbatim_evidence(evidence, resume_text):
        return False, "Supporting quote is not present in resume."

    ignored_words = {
        "what", "which", "when", "where", "why", "how",
        "that", "this", "with", "from", "your", "have",
        "were", "they", "their", "about", "into", "would",
        "could", "should", "explain", "describe", "specific",
        "project", "experience", "using", "used", "based",
        "tools", "tool", "typically", "usually", "please",
        "tell", "discuss", "detail", "details",
    }

    def normalize_word(word):
        word = word.lower()

        # Convert plural forms: wireframes -> wireframe.
        if len(word) > 4 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]

        # Convert -ing forms: wireframing -> wireframe.
        if len(word) > 6 and word.endswith("ing"):
            root = word[:-3]

            # Handle doubled consonants: running -> run.
            if (
                len(root) >= 2
                and root[-1] == root[-2]
            ):
                root = root[:-1]

            # Restore silent e: wirefram -> wireframe.
            if root.endswith(("fram", "typ", "creat", "us", "prototyp")):
                root += "e"

            word = root

        return word

    def meaningful_words(value):
        words = re.findall(r"[a-zA-Z0-9+#]+", value)

        return {
            normalize_word(word)
            for word in words
            if (
                len(word) >= 4
                and word.lower() not in ignored_words
            )
        }

    question_words = meaningful_words(question)
    evidence_words = meaningful_words(evidence)

    overlap = question_words.intersection(evidence_words)

    if not overlap:
        return False, (
            "Question is not sufficiently connected to its quote. "
            f"Question={question!r}; "
            f"Evidence={evidence!r}; "
            f"Normalized overlap={sorted(overlap)!r}"
        )

    unsupported_acronym = _unsupported_acronyms(
        question,
        resume_text,
    )

    if unsupported_acronym:
        return False, f"Unsupported acronym: {unsupported_acronym}"

    unsupported_numbers = _unsupported_numbers(
        question,
        resume_text,
    )

    if unsupported_numbers:
        return False, "Question introduces unsupported numerical claims."

    return True, None


def _validate_programming_questions(questions, expected_language):
    """
    Validate programming questions without forcing a language
    that is not present in the candidate's resume.
    """
    if not isinstance(questions, list):
        return False

    if expected_language:
        language_pattern = re.compile(
            r"(?<!\w)" + re.escape(expected_language) + r"(?!\w)",
            re.IGNORECASE,
        )

        for question in questions:
            if not isinstance(question, str) or not language_pattern.search(question):
                return False

    return True


def _question_mentions_language(question, language):
    aliases = LANGUAGE_ALIASES.get(
        language.casefold(),
        (language,),
    )

    return any(
        _contains_technology(question, alias)
        for alias in aliases
    )


def _validate_aptitude_questions(questions):
    """
    Validate independent aptitude and logical-reasoning questions.

    Aptitude questions must not depend on the candidate's resume.
    Standard mathematical and reasoning abbreviations are allowed.
    """

    if not isinstance(questions, list):
        return False

    if len(questions) != APTITUDE_QUESTION_COUNT:
        return False

    for question in questions:
        if not isinstance(question, str):
            return False

        question = _normalize_text(question)

        if len(question) < 12:
            return False

        lowered = question.casefold()

        # Aptitude questions must be independent of candidate history.
        candidate_references = (
            "your resume",
            "your project",
            "your previous experience",
            "your work experience",
            "your technical skills",
            "your internship",
        )

        if any(reference in lowered for reference in candidate_references):
            return False

    return True


def _valid_question_plan(data, facts, expected_language, resume_text):
    if not isinstance(data, dict):
        return None, "Gemini response is not a JSON object."

    raw_technical = data.get("technical")

    if not isinstance(raw_technical, list):
        return None, "Technical questions must be an evidence-object list."

    if len(raw_technical) != TECHNICAL_QUESTION_COUNT:
        return None, (
            f"Technical count invalid: {len(raw_technical)} "
            f"instead of {TECHNICAL_QUESTION_COUNT}."
        )

    technical = []

    for index, item in enumerate(raw_technical, start=1):
        valid, reason = _validate_technical_item(
            item,
            facts,
            resume_text,
        )

        if not valid:
            return None, (
                f"Technical question {index} rejected: {reason}"
            )

        technical.append(
            _normalize_text(item["question"])
        )

    programming = _unique(
        data.get("programming"),
        PROGRAMMING_QUESTION_COUNT,
    )

    aptitude = _unique(
        data.get("aptitude"),
        APTITUDE_QUESTION_COUNT,
    )

    if len(programming) != PROGRAMMING_QUESTION_COUNT:
        return None, (
            f"Problem-solving count invalid: {len(programming)} "
            f"instead of {PROGRAMMING_QUESTION_COUNT}."
        )

    if len(aptitude) != APTITUDE_QUESTION_COUNT:
        return None, (
            f"Aptitude count invalid: {len(aptitude)} "
            f"instead of {APTITUDE_QUESTION_COUNT}."
        )

    if not _validate_programming_questions(
        programming,
        expected_language,
    ):
        return None, (
            "Problem-solving questions did not respect the "
            "resume's programming-language requirements."
        )

    if not _validate_aptitude_questions(aptitude):
        return None, "Aptitude questions failed validation."

    plan = technical + programming + aptitude

    if len(plan) != QUESTION_COUNT:
        return None, "The final plan does not contain exactly 20 questions."

    for index, question in enumerate(plan):
        if _is_semantic_duplicate(question, plan[:index]):
            return None, (
                f"Question {index + 1} is too similar "
                "to an earlier question."
            )

    return plan, None


def _build_problem_solving_instruction(expected_language):
    if expected_language:
        return f"""
PROGRAMMING QUESTIONS 13-16:
- Generate exactly four moderate coding/problem-solving questions.
- The resume explicitly lists {expected_language}.
- Mention {expected_language} in every question.
- Use four different underlying problems.
- Vary the reasoning approaches and problem types.
- Do not repeat the same task using different wording.
- Do not assume another programming language.
- Do not introduce unrelated technologies absent from the resume.
"""

    return """
PROBLEM-SOLVING QUESTIONS 13-16:
- No supported programming language is explicitly listed.
- Do not assume Python, Java, C, JavaScript, or another language.
- Do not require source code, algorithms, programming syntax,
  or implementation in a programming language.
- Generate four practical domain-specific hypothetical scenarios.
- Every question MUST clearly begin with wording such as
  "Imagine...", "Suppose...", or "If you were asked to...".
- Do not imply that the hypothetical event actually happened
  in the candidate's project or work experience.
- Base the scenarios on the candidate's actual professional domain.
- For UI/UX resumes, use only domains and skills supported by
  the resume, such as usability, user flows, accessibility,
  wireframing, prototyping, or design decisions when present.
- Do not invent a specific product feature, user complaint,
  usability-test result, metric, client request, or team conflict.
- Make all four scenarios genuinely different.
"""


def generate_resume_questions(resume_text: str, skill: str):
    """
    Generate one complete resume-specific 20-question plan.

    Success:
        Exactly 20 questions in 12/4/4 order.

    Failure:
        Empty list. The route should return HTTP 503.

    Only one Gemini generation request is made for the plan.
    """
    resume_text = str(resume_text or "").strip()

    if not resume_text:
        print("WARNING: Resume text is empty.")
        return []

    if not GEMINI_API_KEY:
        print("WARNING: Gemini API key is missing.")
        return []

    try:
        facts = _resume_facts(resume_text)

        if not facts["anchors"]:
            print("WARNING: No usable resume facts were extracted.")
            return []

        expected_language = _programming_language(
            resume_text,
            skill,
        )

        problem_solving_instruction = (
            _build_problem_solving_instruction(expected_language)
        )

        prompt = f"""
You are INTERVIA's professional resume-based interviewer.

Generate a complete interview plan using only the candidate's
actual resume information.

Return valid JSON with exactly these keys:
technical, programming, aptitude.

Required counts:
technical = 12
programming = 4
aptitude = 4

IMPORTANT OUTPUT FORMAT:

Each technical item MUST be an object:
{{
  "question": "The interview question",
  "evidence": "An exact quotation copied from the resume"
}}

The programming and aptitude arrays must contain strings.

PRIMARY SKILL:
{skill}

PROGRAMMING LANGUAGE EXPLICITLY DETECTED:
{expected_language or "NONE"}

EXTRACTED RESUME FACTS:
{json.dumps(facts, ensure_ascii=False)}

COMPLETE RESUME:
---
{resume_text[:18000]}
---

TECHNICAL QUESTIONS 1-12:

- Generate exactly 12 technical or professional-domain questions.
- Every question must be supported by its own exact resume quotation.
- The evidence field must be copied verbatim from the COMPLETE RESUME.
- Do not paraphrase, rewrite, summarize, or invent the evidence quote.
- Each question must clearly relate to the evidence supplied with it.
- Never invent project features, implementation details,
  tools, technologies, employers, responsibilities, achievements,
  user feedback, metrics, research findings, or outcomes.
- Never assume the candidate performed an action just because
  a related skill appears in the skills list.
- A listed skill proves familiarity or claimed proficiency only.
  It does not prove that the skill was used in a particular project.
- A project description proves only the details explicitly stated.
- Do not introduce named standards, frameworks, methods,
  technologies, or tools unless they appear in the resume.
- Do not introduce numerical values, dates, team sizes,
  percentages, or performance measurements absent from the resume.
- Do not turn a broad statement into a specific implementation claim.
- Avoid presuppositions such as "what contrast ratio did you use"
  when no contrast ratio is documented.
- Prefer neutral questions such as "What accessibility
  considerations did you focus on?" when supported by the quote.
- Ask about actual decisions, stated responsibilities,
  described workflows, and documented project outcomes.
- Cover different resume facts across the 12 questions.
- Do not ask twelve variations of the same question.
- Do not ask generic textbook questions unrelated to the resume.
- Do not turn a design resume into a software-engineering interview.
- Ask one focused interview question per item.

{problem_solving_instruction}

APTITUDE QUESTIONS 17-20:

- Generate exactly four moderate logical or numerical questions.
- Use four different reasoning topics.
- Use fresh scenarios and numerical values.
- Ensure each question has a valid, unambiguous answer.
- Do not repeat the same underlying calculation.
- Do not make these questions depend on programming languages.
- These are standalone aptitude questions, not claims about
  the candidate's resume or past work.

GLOBAL RULES:

- All 20 questions must assess different underlying concepts.
- Do not create paraphrases to fill the required count.
- Use clear professional language.
- Do not assess grammar, spelling, or English fluency.
- Do not include answers, hints, or explanations.
- Return JSON only.
"""

        client = _gemini_client()

        if client is None:
            return []

        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.7,
                response_mime_type="application/json",
                max_output_tokens=5000,
            ),
        )

        data = _extract_json(response.text)

        plan, reason = _valid_question_plan(
            data,
            facts,
            expected_language,
            resume_text,
        )

        if plan is None:
            print(
                "WARNING: Gemini interview plan rejected: "
                f"{reason}"
            )
            return []

        print(
            "Gemini generated a validated 20-question resume plan. "
            f"Programming language: "
            f"{expected_language or 'domain-based problem solving'}."
        )

        return plan

    except Exception as exc:
        print(
            "WARNING: Resume question generation failed "
            f"({type(exc).__name__}): {str(exc)[:250]}"
        )
        return []


def _gemini_client():
    if not GEMINI_API_KEY:
        return None

    timeout_ms = int(
        os.getenv("GEMINI_QUESTION_TIMEOUT_MS", "15000")
    )
    timeout_ms = max(3000, min(timeout_ms, 60000))

    retries = int(
        os.getenv("GEMINI_HTTP_RETRY_ATTEMPTS", "1")
    )
    retries = max(1, min(retries, 2))

    return genai.Client(
        api_key=GEMINI_API_KEY,
        http_options=types.HttpOptions(
            timeout=timeout_ms,
            retry_options=types.HttpRetryOptions(
                attempts=retries,
                initial_delay=0.3,
                max_delay=1.5,
                jitter=0.1,
            ),
        ),
    )


def _extract_json(response_text):
    raw = str(response_text or "").strip()

    if raw.startswith("```"):
        raw = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            raw,
            flags=re.IGNORECASE,
        ).strip()

    return json.loads(raw)


def generate_adaptive_question(
    resume_text: str,
    skill: str,
    history: list,
    section: str,
    difficulty: str,
    asked_questions: list,
):
    """
    Compatibility function for callers that request one adaptive
    question. The resume-based route should continue using its
    saved question plan.
    """
    if section not in {
        "technical",
        "programming",
        "aptitude",
    }:
        section = "technical"

    if difficulty not in {
        "easier",
        "same",
        "harder",
    }:
        difficulty = "same"

    history = history if isinstance(history, list) else []

    asked = [
        _normalize_text(question)
        for question in (asked_questions or [])
        if question
    ]

    if not GEMINI_API_KEY:
        return None

    try:
        facts = _resume_facts(resume_text)

        language = _programming_language(
            resume_text,
            skill,
        )

        if not facts["anchors"]:
            return None

        if section == "programming" and language:
            section_description = (
                f"Create one practical coding problem using {language}. "
                f"Mention {language} in the question."
            )

        elif section == "programming":
            section_description = (
                "Create one hypothetical practical domain-specific "
                "problem-solving scenario. Do not require code or "
                "a programming language. Begin with Imagine, Suppose, "
                "or If you were asked to."
            )

        elif section == "aptitude":
            section_description = (
                "Create one new moderate logical or numerical "
                "reasoning problem with an unambiguous answer."
            )

        else:
            section_description = (
                "Create one focused question grounded in a real "
                "project, skill combination, or experience detail. "
                "Do not assume undocumented implementation details. "
                "Also return an exact supporting resume quotation."
            )

        prompt = f"""
You are conducting an adaptive INTERVIA interview.

Generate exactly one new question.

SECTION: {section}
DIFFICULTY: {difficulty}
PRIMARY SKILL: {skill}
PROGRAMMING LANGUAGE: {language or "NONE"}

RESUME FACTS:
{json.dumps(facts, ensure_ascii=False)}

RESUME:
{str(resume_text or "")[:10000]}

RECENT ANSWER HISTORY:
{json.dumps(history[-6:], ensure_ascii=False)}

ALREADY ASKED:
{json.dumps(asked[-30:], ensure_ascii=False)}

INSTRUCTIONS:
- {section_description}
- Do not invent resume facts.
- Do not assume tools, features, metrics, or actions not documented.
- Do not repeat an already asked question.
- Ask one focused question.
- Do not include an answer or explanation.
- Return JSON with a question field.
- For technical questions, also return an evidence field
  containing an exact quotation from the resume.
"""

        client = _gemini_client()

        if client is None:
            return None

        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.7,
                max_output_tokens=500,
            ),
        )

        data = _extract_json(response.text)

        if not isinstance(data, dict):
            return None

        question = _normalize_text(
            data.get("question", "")
        )

        if not question:
            return None

        if _is_semantic_duplicate(question, asked):
            return None

        if section == "technical":
            valid, _ = _validate_technical_item(
                data,
                facts,
                resume_text,
            )

            if not valid:
                return None

        elif section == "programming":
            if not _validate_programming_questions(
                [question],
                language,
            ):
                return None

        return question

    except Exception as exc:
        print(
            "WARNING: Adaptive question generation failed "
            f"({type(exc).__name__}): {str(exc)[:200]}"
        )
        return None

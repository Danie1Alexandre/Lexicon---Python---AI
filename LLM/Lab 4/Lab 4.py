import csv
from pathlib import Path
from typing import Literal
import ollama
from pydantic import BaseModel, ValidationError
import re
from prompt import COVER_LETTER_V1, COVER_LETTER_V2, COVER_LETTER_V3, FACT_CHECK_PROMPT

MODEL = "llama3.2"
BASE = Path(__file__).parent

# --- PROMPTS ---
JOB_PROMPT = "Extract job details from the ad."

PROFILE_PROMPT = """Extract the candidate's profile from the CV.
- Only extract facts explicitly stated in the CV.
- Do not add or assume skills, jobs, or degrees that are not written."""

SKILL_PROMPT = """You are an expert technical recruiter evaluating CVs.

Your task is to determine whether the candidate demonstrates the requested skill.

RULES:

1. Search the ENTIRE CV for evidence of the requested skill.

2. A skill is MET if:
   - The exact skill is mentioned.
   - The skill is demonstrated through relevant work experience.
   - The CV describes an equivalent technology or terminology.

3. Do not require the CV to use exactly the same wording as the job requirement.

4. Do not reject a skill simply because it is mentioned only once.

5. Do not invent experience or assume skills without supporting evidence.

6. If the CV contains evidence:
   - met = true
   - evidence = copy the exact relevant text from the CV.

7. If the CV contains no evidence:
   - met = false
   - evidence = ""

IMPORTANT:
A skill explicitly mentioned in the CV MUST be considered met.
"""

# --- SCHEMAS ---
class JobAd(BaseModel):
    title: str
    company: str
    level: Literal["junior", "mid", "senior", "unknown"]
    remote: Literal["remote", "hybrid", "on-site", "unknown"]
    must_have: list[str]
    nice_to_have: list[str]
    salary: str | None
    deadline: str | None


class Experience(BaseModel):
    role: str
    place: str
    years: str


class Profile(BaseModel):
    name: str
    skills: list[str]
    experience: list[Experience]
    education: list[str]


class SkillCheck(BaseModel):
    skill: str
    met: bool
    evidence: str


# --- CORE FUNCTIONS ---
def extract_job(job_ad_text):
    for attempt in range(2):
        try:
            response = ollama.chat(
                model=MODEL,
                messages=[
                    {"role": "system", "content": JOB_PROMPT},
                    {"role": "user", "content": job_ad_text},
                ],
                format=JobAd.model_json_schema(),
                options={"temperature": 0},
            )
            return JobAd.model_validate_json(response["message"]["content"])
        except ValidationError as error:
            if attempt == 1:
                return f"Validation failed: {error}"


def extract_profile(cv_text):
    for attempt in range(2):
        try:
            response = ollama.chat(
                model=MODEL,
                messages=[
                    {"role": "system", "content": PROFILE_PROMPT},
                    {"role": "user", "content": cv_text},
                ],
                format=Profile.model_json_schema(),
                options={"temperature": 0},
            )
            return Profile.model_validate_json(response["message"]["content"])
        except ValidationError as error:
            if attempt == 1:
                return f"Validation failed: {error}"


def match(job, cv_text):
    results = []
    clean_cv = " ".join(cv_text.lower().split())

    for skill in job.must_have:
        response = ollama.chat(
            model=MODEL,
            messages=[
                {"role": "system", "content": SKILL_PROMPT},
                {"role": "user", "content": f"Skill: {skill}\n\nCV:\n{cv_text}"},
            ],
            format=SkillCheck.model_json_schema(),
            options={"temperature": 0},
        )
        check = SkillCheck.model_validate_json(response["message"]["content"])
        check.skill = skill

        if check.met:
            clean_evidence = " ".join(check.evidence.lower().split())
            if not clean_evidence or clean_evidence not in clean_cv:
                check.met = False
                check.evidence = ""

        results.append(check)
    return results

def write_cover_letter(ad_text, cv_text, checks, system_prompt):
    match_lines = [
        f"- {c.skill}: {'MET' if c.met else 'NOT MET'} (Evidence: '{c.evidence}')"
        for c in checks
    ]
    match_summary = "\n".join(match_lines)

    user_message = (
        f"=== JOB AD ===\n{ad_text}\n\n"
        f"=== CV ===\n{cv_text}\n\n"
        f"=== MATCH RESULTS ===\n{match_summary}"
    )

    response = ollama.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        options={"temperature": 0.2},
    )
    return response["message"]["content"]


def model_fact_check(letter, cv_text, ad_text):
    response = ollama.chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": FACT_CHECK_PROMPT},
            {
                "role": "user",
                "content": f"=== CV ===\n{cv_text}\n\n=== JOB AD ===\n{ad_text}\n\n=== COVER LETTER ===\n{letter}",
            },
        ],
        options={"temperature": 0},
    )
    reply = response["message"]["content"].strip()
    if reply.upper().startswith("OK"):
        return []
    return [f"Model check: {reply}"]

def code_fact_check(letter, cv_text, ad_text):
    issues = []
    source_text = f"{cv_text}\n{ad_text}"
    source_lower = source_text.lower()

    # 1. Word count check (> 200 words)
    words = letter.split()
    if len(words) > 200:
        issues.append(f"Too long ({len(words)} words > 200)")

    # 2. Invented numbers check (years, counts, etc. not in CV or ad)
    source_numbers = set(re.findall(r"\b\d+\b", source_text))
    letter_numbers = set(re.findall(r"\b\d+\b", letter))
    bad_numbers = letter_numbers - source_numbers
    if bad_numbers:
        issues.append(f"Invented numbers: {sorted(bad_numbers)}")

    # 3. Company / capitalized entity check (capitalized words mid-sentence not in CV or ad)
    for line in letter.splitlines():
        line_words = line.strip().split()
        # Skip the first word of each line (greetings/sentence starts)
        for word in line_words[1:]:
            clean_word = re.sub(r"[^A-Za-zÅÄÖåäö]", "", word)
            if len(clean_word) > 2 and clean_word[0].isupper():
                if clean_word.lower() not in source_lower:
                    issues.append(f"Unknown name/company: '{clean_word}'")

    return issues

def generate_and_verify_letter(ad_text, cv_text, checks):
    for attempt in range(2):  # Attempt 0 = first try, Attempt 1 = one retry
        letter = write_cover_letter(ad_text, cv_text, checks, COVER_LETTER_V3)

        issues = code_fact_check(letter, cv_text, ad_text) + model_fact_check(letter, cv_text, ad_text)

        if not issues:
            status = "OK" if attempt == 0 else "fixed after a retry"
            return letter, status, "All checks passed."

        last_reasons = "; ".join(issues)

    return letter, "needs a human", last_reasons



# --- MENU STEPS ---
def run_step_2():
    for ad_file in sorted((BASE / "job_ads").glob("*.txt")):
        print(f"=== {ad_file.name} ===")
        result = extract_job(ad_file.read_text(encoding="utf-8"))
        print(result.model_dump_json(indent=2) if isinstance(result, JobAd) else result)


def run_step_3_and_4():
    scores = []
    invented_salary = invented_deadline = invented_skills = 0

    with open(BASE / "job_labels.csv", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            ad_text = (BASE / "job_ads" / row["file"]).read_text(encoding="utf-8")
            job = extract_job(ad_text)

            bad_salary = row["salary"] == "unknown" and job.salary not in (None, "", "unknown")
            bad_deadline = row["deadline"] == "unknown" and job.deadline not in (None, "", "unknown")
            bad_skills = [s for s in job.must_have if s.lower() not in ad_text.lower()]

            invented_salary += int(bad_salary)
            invented_deadline += int(bad_deadline)
            invented_skills += len(bad_skills)

            level_ok = job.level == row["level"]
            remote_ok = job.remote == row["remote"]
            expected = [s.lower() for s in row["must_have"].split(";") if s]
            found = [s.lower() for s in job.must_have]
            skills_ok = sum(s in found for s in expected)

            scores.append((level_ok, remote_ok, skills_ok, len(expected)))
            print(f"{row['file']}: level={level_ok}, remote={remote_ok}, skills={skills_ok}/{len(expected)}")

    print("\nTOTAL SCORES:")
    print("  Level:", sum(x[0] for x in scores), "/ 10")
    print("  Remote:", sum(x[1] for x in scores), "/ 10")
    print("  Skills:", sum(x[2] for x in scores), "/", sum(x[3] for x in scores))
    print(f"INVENTED -> Salary: {invented_salary} | Deadline: {invented_deadline} | Skills: {invented_skills}")


def run_step_5():
    for cv_file in sorted((BASE / "cvs").glob("*.txt")):
        print(f"=== {cv_file.name} ===")
        profile = extract_profile(cv_file.read_text(encoding="utf-8"))
        print(profile.model_dump_json(indent=2) if isinstance(profile, Profile) else profile)


def run_step_6():
    ad_text = (BASE / "job_ads" / "01_greenleaf_junior_python.txt").read_text(encoding="utf-8")
    cv_text = (BASE / "cvs" / "sam_rivera.txt").read_text(encoding="utf-8")
    job = extract_job(ad_text)
    for item in match(job, cv_text):
        print(item)


def run_step_7():
    ads = [
        (f.name, extract_job(f.read_text(encoding="utf-8")))
        for f in sorted((BASE / "job_ads").glob("*.txt"))
    ]

    for cv_file in sorted((BASE / "cvs").glob("*.txt")):
        cv_text = cv_file.read_text(encoding="utf-8")
        ranked = []

        for ad_name, job in ads:
            checks = match(job, cv_text)
            score = (sum(c.met for c in checks) / len(checks) * 100) if checks else 0.0
            evidence = [f"{c.skill}: '{c.evidence}'" for c in checks if c.met]
            ranked.append((score, ad_name, evidence))

        ranked.sort(reverse=True)
        print(f"\n=== TOP 3 FOR {cv_file.name} ===")
        for score, ad_name, evidence in ranked[:3]:
            print(f"  {score:.0f}% | {ad_name} | Evidence: {evidence}")

def run_step_8():
    top_pairs = [
        ("sam_rivera.txt", "01_greenleaf_junior_python.txt"),
        ("jordan_lee.txt", "02_lumen_data_analyst.txt"),
    ]

    for cv_name, ad_name in top_pairs:
        cv_text = (BASE / "cvs" / cv_name).read_text(encoding="utf-8")
        ad_text = (BASE / "job_ads" / ad_name).read_text(encoding="utf-8")
        job = extract_job(ad_text)
        checks = match(job, cv_text)

        letter = write_cover_letter(ad_text, cv_text, checks, COVER_LETTER_V3)
        word_count = len(letter.split())

        print(f"\n=== COVER LETTER FOR {cv_name} -> {ad_name} ({word_count} words) ===")
        print(letter)

def run_step_9():
    top_pairs = [
        ("sam_rivera.txt", "01_greenleaf_junior_python.txt"),
        ("jordan_lee.txt", "02_lumen_data_analyst.txt"),
    ]

    for cv_name, ad_name in top_pairs:
        cv_text = (BASE / "cvs" / cv_name).read_text(encoding="utf-8")
        ad_text = (BASE / "job_ads" / ad_name).read_text(encoding="utf-8")
        job = extract_job(ad_text)
        checks = match(job, cv_text)

        letter, status, reason = generate_and_verify_letter(ad_text, cv_text, checks)

        print(f"\n=== {cv_name} -> {ad_name} ===")
        print(f"STATUS: {status} | REASON: {reason}")
        print("-" * 50)
        print(letter)


# --- INTERACTIVE MENU ---
if __name__ == "__main__":
    while True:
        print("\nChoose a step to run:")
        print("  2 - Extract all job ads")
        print("  3 - Score extraction & check invented values (Steps 3 & 4)")
        print("  5 - Extract CV profiles")
        print("  6 - Test skill matching on Sam + Greenleaf")
        print("  7 - Rank all ads & show Top 3 per CV")
        print("  8 - Write cover letters for top-ranked ads")
        print("  9 - Fact-check cover letters")
        print("  0 - Exit")

        choice = input("Enter number: ").strip()
        if choice == "2":
            run_step_2()
        elif choice == "3":
            run_step_3_and_4()
        elif choice == "5":
            run_step_5()
        elif choice == "6":
            run_step_6()
        elif choice == "7":
            run_step_7()
        elif choice == "8": 
            run_step_8()
        elif choice == "9": 
            run_step_9()    
        elif choice == "0":
            break
        else:
            print("Invalid choice.")














# notes
"""


step  7 

Manual Ranking 

Sam Rivera (Junior Dev: Python, SQL, Git, pandas, scikit-learn, Flask, REST APIs, basic Docker, MongoDB, Ollama)

1. 01_greenleaf_junior_python.txt — 100% (3/3): Has Python, SQL, Git.
2. 04_bluepeak_ml_engineer.txt — 75% (3/4): Has Python, pandas, scikit-learn (missing model deployment).
3. 08_orbit_python_junior_es.txt — 75% (3/4): Has Python, SQL, Git (missing Spanish/inglés requirement).
4. 07_atlas_ai_chatbot.txt — 33% (1/3): Has Python (and Ollama locally, though lacks formal LLM APIs/prompt engineering).
5. 02_lumen_data_analyst.txt — 50% (2/4): Has SQL, Python (missing Excel, Power BI).
6. 10_riverbank_bi_developer.txt — 25% (1/4): Has SQL (missing data modelling, ETL, Power BI).
7. 03_cobalt, 05_harbor, 06_pixelforge, 09_solace — 0%: Missing required stacks (Java/Go, IT support, React, or no skills listed).

Jordan Lee (Career changer to Data: Excel, SQL, Power BI, basic Python/pandas)

1. 02_lumen_data_analyst.txt — 100% (4/4): Has SQL, Excel, Power BI, Python.
2. 10_riverbank_bi_developer.txt — 50% (2/4): Has SQL, Power BI (missing data modelling, ETL).
3. 01_greenleaf_junior_python.txt — 67% (2/3): Has Python, SQL (missing Git).
4. 08_orbit_python_junior_es.txt — 50% (2/4): Has Python, SQL (missing Git, Spanish).
5. 04_bluepeak_ml_engineer.txt — 25% (1/4): Has Python (missing scikit-learn, deployment).
6. 07_atlas_ai_chatbot.txt — 33% (1/3): Has Python (missing LLM APIs, prompt engineering).

=== TOP 3 FOR jordan_lee.txt ===
  0% | 10_riverbank_bi_developer.txt | Evidence: []
  0% | 09_solace_tech_ninja.txt | Evidence: []
  0% | 08_orbit_python_junior_es.txt | Evidence: []

=== TOP 3 FOR sam_rivera.txt ===
  25% | 02_lumen_data_analyst.txt | Evidence: ["Python or R: 'Python'"]        
  0% | 10_riverbank_bi_developer.txt | Evidence: []
  0% | 09_solace_tech_ninja.txt | Evidence: []

at first only one match on Python for Sam. 
afte chanig the skill promt to " A skill is MET if:
   - The exact skill is mentioned." a bettre result was given with around 75% macth


 === TOP 3 FOR jordan_lee.txt ===
  75% | 02_lumen_data_analyst.txt | Evidence: ["SQL: 'analysis of 2 years of sales data with SQL and pandas.'", "Excel: 'Excel (advanced: pivot tables, formulas), SQL, Power BI, Python (pandas, basics), presenting to groups.'", "Power BI: 'Sales dashboard in Pow groups.'", "Power BI: 'Sales dashboard in Power BI for my own store, used by the regional manager.'"]
  67% | 01_greenleaf_junior_python.txt | Evidence: ["Python: 'Python (pandas, basics)'", "SQL: 'analysis of 2 years of sales data with SQL and pandas.'"]
  50% | 10_riverbank_bi_developer.txt | Evidence: ["SQL: 'analysis of 2 years of sales data with SQL and pandas.'", "Power BI: 'Sales dashboard in Power BI for my own store, used by the regional manager.'"]

=== TOP 3 FOR sam_rivera.txt ===
  75% | 08_orbit_python_junior_es.txt | Evidence: ["Python: 'Skills\nPython, SQL, Git, pandas, scikit-learn, Flask, REST APIs (requests), basic Docker, MongoDB.'", "SQL: 'Booking system: a web app in Flask with a SQL database, deployed on Heroku.'", "inglés: 'En database, deployed on Heroku.'", "inglés: 'English (fluent), Spanish (basic).'"]
  75% | 04_bluepeak_ml_engineer.txt | Evidence: ["Python: 'Skills\nPython, SQL, Git, pandas, scikit-learn, Flask, REST APIs (requests), basic Docker, MongoDB.'", "pandas: 'Skills\nPython, SQL, Git, pandas, scikit-learn, Flask, REST APIs (requests), basic Docker,rn, Flask, REST APIs (requests), basic Docker, MongoDB.'", "scikit-learn: 'Churn model: a model in scikit-learn that predicts which webshop customers will leave.'"]
  67% | 01_greenleaf_junior_python.txt | Evidence: ["Python: 'Skills\nPython, SQL, Git, pandas, scikit-learn, Flask, REST APIs (requests), basic Docker, MongoDB.'", "SQL: 'Booking system: a web app in Flask with a SQL database, deployed on Heroku.'"]L database, deployed on Heroku.'"]  

  
"""
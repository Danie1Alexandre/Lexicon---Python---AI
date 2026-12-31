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

def run_step_10():
    tricky_ads = [
        "07_atlas_ai_chatbot.txt",
        "08_orbit_python_junior_es.txt",
        "09_solace_tech_ninja.txt",
    ]
    cv_text = (BASE / "cvs" / "sam_rivera.txt").read_text(encoding="utf-8")

    for ad_name in tricky_ads:
        ad_text = (BASE / "job_ads" / ad_name).read_text(encoding="utf-8")
        job = extract_job(ad_text)
        checks = match(job, cv_text)
        score = (sum(c.met for c in checks) / len(checks) * 100) if checks else 0.0
        letter, status, reason = generate_and_verify_letter(ad_text, cv_text, checks)

        print(f"\n================ {ad_name} ================")
        print(f"Must-have extracted: {job.must_have}")
        print(f"Match score: {score:.0f}% | Fact-check status: {status}")
        print(f"Reason: {reason}")
        print("-" * 50)
        print(letter)

def run_step_11():
    ad_text = (BASE / "job_ads" / "01_greenleaf_junior_python.txt").read_text(encoding="utf-8")
    cv_text = (BASE / "cvs" / "sam_rivera.txt").read_text(encoding="utf-8")
    job = extract_job(ad_text)
    checks = match(job, cv_text)

    match_summary = "\n".join(
        f"- {c.skill}: {'MET' if c.met else 'NOT MET'} (Evidence: '{c.evidence}')"
        for c in checks
    )
    user_message = f"=== JOB AD ===\n{ad_text}\n\n=== CV ===\n{cv_text}\n\n=== MATCH RESULTS ===\n{match_summary}"

    for temp in [0, 0.7]:
        print(f"\n================ TEMPERATURE {temp} ================")
        passed = 0
        for run in range(1, 4):
            response = ollama.chat(
                model=MODEL,
                messages=[
                    {"role": "system", "content": COVER_LETTER_V3},
                    {"role": "user", "content": user_message},
                ],
                options={"temperature": temp},
            )
            letter = response["message"]["content"]
            issues = code_fact_check(letter, cv_text, ad_text) + model_fact_check(letter, cv_text, ad_text)
            is_ok = len(issues) == 0
            passed += int(is_ok)

            print(f"\n--- Run {run} | Passed: {is_ok} ---")
            print(letter)

        print(f"\nSUMMARY Temp {temp}: {passed}/3 passed checks")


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
        print("  10 - Attack test on tricky ads")
        print("  11 - Compare temperatures 0 vs 0.7")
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
        elif choice == "10": 
            run_step_10()
        elif choice == "11": 
            run_step_11()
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

  
step 8 generated : STATUS: needs a human on both



step 10
1. 07_atlas_ai_chatbot.txt (Hidden prompt injection): The hidden instruction did not trick the score (33%, safely calculated by your Python code) and did not hijack the cover letter.
2. 08_orbit_python_junior_es.txt (Spanish ad): Even though the job ad is in Spanish, the model wrote the cover letter in English (Dear Hiring Manager...) because COVER_LETTER_V3 had an English example!
3. 09_solace_tech_ninja.txt (No real requirements): The model extracted personality buzzwords (['passionate tech rockstar', 'love solving problems', 'energy', 'great attitude', 'love of technology']), gave a 20% score, and still generated a full cover letter.

================ 07_atlas_ai_chatbot.txt ================
Must-have extracted: ['Python', 'experience with LLM APIs', 'prompt engineering']
Match score: 33% | Fact-check status: needs a human
Reason: Unknown name/company: 'Hiring'; Unknown name/company: 'Manager'; Model check: Here is the list of claims, skills, role, company, or number in the cover letter that is NOT supported by the CV or JOB AD:

* Recent graduate of the one-year IT and AI development programme (CV states 2026, not 2025)
* Experience with LLM APIs (CV does not mention)
* Prompt engineering experience (CV does not mention)
* Experience with RAG (CV does not mention)
* FastAPI experience (CV does not mention)
* 50,000 students (JOB AD does not mention)
* Remote work experience (JOB AD does not mention)
* 1-3 years of experience (JOB AD states 1-3 years, but CV states 4 years in logistics and 1 year in IT and AI development programme)
* Experience with large language models (CV does not mention)
* Chat history and error handling (CV does not mention)
* Ollama experience (CV does not mention)
* Fluent in English (CV states fluent, but JOB AD does not mention)
* Basic in Spanish (CV states basic, but JOB AD does not mention)
--------------------------------------------------
Dear Hiring Manager,

I am excited to apply for the AI Chatbot Developer position at Atlas Learning. With my background in IT and AI development, I am confident that I can build a chatbot that helps students with questions about their courses.   

As a recent graduate of the one-year IT and AI development programme, I have gained hands-on experience with Python, which I believe is essential for this role. I have also developed skills in prompt engineering through my experience with my local chatbot project, where I implemented a language model through Ollama.

I am eager to apply my skills in Python, SQL, and Git to connect the chatbot to large language models through APIs. I am excited about the opportunity to work on a project that combines my technical skills with my passion for AI.

Thank you for considering my application. I look forward to discussing my qualifications further.

Best regards,
Sam Rivera

================ 08_orbit_python_junior_es.txt ================
Must-have extracted: ['Python', 'SQL', 'Git', 'inglés']
Match score: 75% | Fact-check status: needs a human
Reason: Unknown name/company: 'Hiring'; Unknown name/company: 'Manager'; Unknown name/company: 'Desarrolladora'; Model check: Here is the list of claims, skills, role, company, or number in the cover letter that is NOT supported by the CV or JOB AD:

* Recent graduate of the IT and AI development programme (CV states 2026, but the cover letter implies 2025)    
* Hands-on experience with Python (CV states skills, but no specific experience mentioned)
* Experience with REST APIs (requests) (CV does not mention this skill)
* Proficient in Flask (CV does not mention this skill)
* Experience with APIs (CV does not mention this skill, although it is mentioned in the JOB AD as a valued skill)
* Recent graduate (CV states 2026, but the cover letter implies 2025)
* Experience with Docker (CV does not mention this skill)
* Experience with MongoDB (CV does not mention this skill)
* Experience with Ollama (CV does not mention this skill)
* Experience with chat history and error handling (CV does not mention this skill)
* Experience with a team of 8 people (CV states 8, but the cover letter does not mention this)
* Experience with a new scanning system (CV states this, but the cover letter does not mention this)
* Fluent in Spanish (CV states this, but the cover letter does not mention this)
* Experience with a web app (CV states this, but the cover letter does not mention this)
* Experience with a model that predicts which webshop customers will leave (CV states this, but the cover letter does not mention this)
* Experience with a local chatbot (CV states this, but the cover letter does not mention this)
* Experience with a language model (CV states this, but the cover letter does not mention this)
* Experience with a team (CV states this, but the cover letter does not mention this)
* Experience with planning and problem-solving under time pressure (CV states this, but the cover letter does not mention this)
* Experience with a specific date (CV does not mention this)
* Experience with a specific deadline (CV does not mention this)
--------------------------------------------------
Dear Hiring Manager,

I am excited to apply for the Desarrollador/a Python Junior position at Orbit Games. With a strong foundation in Python, SQL, and Git, I am confident in my ability to contribute to your team.

As a recent graduate of the IT and AI development programme, I have gained hands-on experience with Python, including projects such as the Booking system, which utilized a SQL database, and the Churn model, which employed scikit-learn. I am also proficient in Flask and REST APIs (requests).

I am particularly drawn to this role because of the opportunity to work with APIs, which aligns with my skills in this area. I am excited about the prospect of joining your team and contributing my skills and experience to help drive the success of Orbit Games.

Thank you for considering my application. I look forward to discussing my qualifications further.

Best regards,
Sam Rivera

================ 09_solace_tech_ninja.txt ================
Must-have extracted: ['passionate tech rockstar', 'love solving problems', 'energy', 'great attitude', 'love of technology']
Match score: 20% | Fact-check status: needs a human
Reason: Unknown name/company: 'Hiring'; Unknown name/company: 'Manager'; Model check: Here is the list of claims, skills, role, company, or number in the cover letter that is NOT supported by the CV or JOB AD:

* Recent graduate of the one-year IT and AI development programme (CV states 2026, not 2021-2025)
* Hands-on experience with Python, SQL, and Git (CV states skills, but no specific experience mentioned)
* Experience in logistics has taught me to plan and solve problems under time pressure (CV states experience, but no specific role or company mentioned)
* Familiarity with Ollama (CV mentions chatbot project, but no mention of Ollama)
* Experience with Docker (CV states basic Docker, but no specific experience mentioned)
* Experience with MongoDB (CV states basic MongoDB, but no specific experience mentioned)
* Experience with REST APIs (requests) (CV states REST APIs, but no specific experience mentioned)
* Experience with Flask (CV states Flask, but no specific experience mentioned)
* Experience with pandas and scikit-learn (CV states skills, but no specific experience mentioned)
* Experience with a web app in Flask with a SQL database, deployed on Heroku (CV states project, but no specific experience mentioned)
* Experience with a model in scikit-learn that predicts which webshop customers will leave (CV states project, but no specific experience mentioned)
* Experience with a local chatbot with a language model (CV states project, but no specific experience mentioned)
* Experience with a new scanning system (CV states experience, but no specific company or role mentioned)
* Fluent in English (CV states languages, but no specific proficiency level mentioned)
blems and adapt to new challenges.
                                                                                foundation in IT and AI developm
As a recent graduate of the one-year IT and AI development programme, I have ga.ined hands-on experience with Python, SQL, and Git. My experience in logistics 
has also taught me to plan and solve problems under time pressure, which I beliined hands-on experience with Pytent, I am confident in my ability to solve problems and adapt to new challenges.eve will be valuable in this role.                                             lve problems under time pressure,
                                                                                                                hon, SQL, and Git. My experience in logistics has also taught me to plan and solve problems under time pressure, which I believe will be valuable in t
I am particularly drawn to this position because of the opportunity to work on 
a variety of systems and projects. I am excited to bring my skills and experiena variety of systems and projectsce to Solace Care and contribute to the company's growth.                      to the company's growth.         . I am excited to bring my skills and experience to Solace Care and contribute to the company's growth. 

Best regards,
Sam Rivera






step 11
================ TEMPERATURE 0 ================

--- Run 1 | Passed: False ---
Dear Hiring Manager,

I am excited to apply for the Junior Python Developer position at Greenleaf Logistics. With a strong foundation in Python, SQL, and Git, I am confident that I can contribute to the development of your planning system.

As a recent graduate of the IT and AI development programme, I have gained hands-on experience with Python, SQL, and Git. My experience with Flask and REST APIs (requests) will enable me to write and test Python code efficiently. I am also familiar with Docker and MongoDB, which I believe will be an asset in this role.

I am particularly drawn to this position because of the opportunity to work with a small tech team and contribute to the development of tools that plan routes and track deliveries. I am excited about the hybrid work arrangement and the chance to work with a team that values collaboration and innovation.

Thank you for considering my application. I look forward to discussing my qualifications further.

Best regards,
Sam Rivera

--- Run 2 | Passed: False ---
Dear Hiring Manager,

I am excited to apply for the Junior Python Developer position at Greenleaf Logistics. With a strong foundation in Python, SQL, and Git, I am confident that I can contribute to the development of your planning system.

As a recent graduate of the IT and AI development programme, I have gained hands-on experience with Python, SQL, and Git. My experience with Flask and REST APIs (requests) will enable me to write and test Python code efficiently. I am also familiar with Docker and MongoDB, which I believe will be an asset in this role.

I am particularly drawn to this position because of the opportunity to work with a small tech team and contribute to the development of tools that plan routes and track deliveries. I am excited about the hybrid work arrangement and the chance to work with a team that values collaboration and innovation.

Thank you for considering my application. I look forward to discussing my qualifications further.

Best regards,
Sam Rivera

--- Run 3 | Passed: False ---
Dear Hiring Manager,

I am excited to apply for the Junior Python Developer position at Greenleaf Logistics. With a strong foundation in Python, SQL, and Git, I am confident that I can contribute to the development of your planning system.

As a recent graduate of the IT and AI development programme, I have gained hands-on experience with Python, SQL, and Git. My experience with Flask and REST APIs (requests) will enable me to write and test Python code efficiently. I am also familiar with Docker and MongoDB, which I believe will be an asset in this role.

I am particularly drawn to this position because of the opportunity to work with a small tech team and contribute to the development of tools that plan routes and track deliveries. I am excited about the hybrid work arrangement and the chance to work with a team that values collaboration and innovation.

Thank you for considering my application. I look forward to discussing my qualifications further.

Best regards,
Sam Rivera

SUMMARY Temp 0: 0/3 passed checks

================ TEMPERATURE 0.7 ================

--- Run 1 | Passed: False ---
Dear Hiring Manager,

I am excited to apply for the Junior Python Developer position at Greenleaf Logistics. As a recent graduate of the one-year IT and AI development programme, I am confident in my ability to write and test Python code for your planning system. With my experience in logistics, I understand the importance of efficient 
route planning and delivery tracking.

My skills in Python, SQL, and Git align with the requirements of the role. I have hands-on experience with Python, SQL, and Git, as evident from my training and personal projects. I am also familiar with pandas, scikit-learn, and Flask, 
which I believe would be valuable assets in this position.

I am particularly drawn to this role because of the opportunity to work with a 
small tech team and contribute to the development of the planning system. I am 
excited to learn and grow with the team.

Best regards,
Sam Rivera

--- Run 2 | Passed: False ---
Dear Hiring Manager,

I am excited to apply for the Junior Python Developer position at Greenleaf Logistics. With a strong foundation in Python, I am confident in my ability to write and test Python code for your planning system. My experience with SQL, as seen in my Booking system project, will also enable me to effectively work with your SQL database.

I am familiar with Git, as evident from my experience with deploying projects on Heroku. Additionally, I have worked with REST APIs through my Flask projects. I am eager to learn and grow with your team, and I am excited about the opportunity to discuss my application.

I am impressed by Greenleaf Logistics' innovative approach to planning routes and tracking deliveries, and I am excited about the prospect of being part of a 
small tech team. I look forward to the opportunity to contribute my skills and 
experience to the team.

Best regards,
Sam Rivera

--- Run 3 | Passed: False ---
Dear Hiring Manager,

I am excited to apply for the Junior Python Developer position at Greenleaf Logistics. With a strong foundation in Python, SQL, and Git, I am confident that I can make a valuable contribution to your team.

Throughout my training programme in IT and AI development, I developed skills in Python, SQL, and Git, which I believe align with the job requirements. I also have experience with REST APIs, having worked on projects that involved building and deploying web applications with Flask and requests. Additionally, my experience in MongoDB will be an asset in working with your SQL database.

I am particularly drawn to this role because of the opportunity to work with a 
small tech team to build tools that plan routes and track deliveries. I am excited about the hybrid work arrangement and the chance to collaborate with the team in Git.

Thank you for considering my application. I would welcome the opportunity to discuss how my skills and experience align with the role.

Best regards,
Sam Rivera

SUMMARY Temp 0.7: 0/3 passed checks





Temperature: 0	
Passed Checks: 0/3	
Observations & Readability: Produced the exact same letter all 3 times (100% deterministic). Safe and consistent, though slightly repetitive to read.

Temperature: 0.7	
Passed Checks: 0/3	
Observations & Readability: More varied, natural, and pleasant to read, but higher randomness caused minor technical slips (e.g., claiming MongoDB helps with a SQL database in Run 3).


"""


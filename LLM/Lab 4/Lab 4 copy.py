import csv
from pathlib import Path
from typing import Literal
import ollama
from pydantic import BaseModel, ValidationError

MODEL = "llama3.2"
BASE = Path(__file__).parent

# --- PROMPTS ---
JOB_PROMPT = "Extract job details from the ad."

PROFILE_PROMPT = """Extract the candidate's profile from the CV.
- Only extract facts explicitly stated in the CV.
- Do not add or assume skills, jobs, or degrees that are not written."""

SKILL_PROMPT = """Does the CV show the candidate has the requested skill?
- Look through the CV text provided.
- If yes: set met to true, and copy the exact matching text snippet from the CV into evidence (copy it character-for-character, do not reword or add words).
- If no: set met to false, and set evidence to ""."""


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


# --- INTERACTIVE MENU ---
if __name__ == "__main__":
    while True:
        print("\nChoose a step to run:")
        print("  2 - Extract all job ads")
        print("  3 - Score extraction & check invented values (Steps 3 & 4)")
        print("  5 - Extract CV profiles")
        print("  6 - Test skill matching on Sam + Greenleaf")
        print("  7 - Rank all ads & show Top 3 per CV")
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
        elif choice == "0":
            break
        else:
            print("Invalid choice.")

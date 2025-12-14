import requests
from flask import Flask, render_template, request
import re

app = Flask(__name__)

# =========================
# HOME PAGE (INPUT UI)
# =========================
@app.route("/")
def home():
    return render_template("index.html")


# =========================
# ANALYZE REPOSITORY
# STEP 1 → STEP 5
# =========================
@app.route("/analyze", methods=["POST"])
def analyze():

    # ---------- STEP 1: ACCEPT & VALIDATE GITHUB URL ----------
    repo_url = request.form.get("repo_url").rstrip("/")

    pattern = r"https://github.com/([^/]+)/([^/]+)"
    match = re.match(pattern, repo_url)

    if not match:
        return "❌ Invalid GitHub Repository URL"

    username = match.group(1)
    repository = match.group(2).replace(".git", "")

    # ---------- STEP 2: BASIC REPOSITORY DATA ----------
    repo_api = f"https://api.github.com/repos/{username}/{repository}"
    repo_response = requests.get(repo_api)

    if repo_response.status_code != 200:
        return "❌ Repository not found or GitHub API error"

    repo_data = repo_response.json()

    description = repo_data.get("description", "No description available")
    stars = repo_data.get("stargazers_count", 0)
    forks = repo_data.get("forks_count", 0)

    # ---------- STEP 3.1: FILE & FOLDER STRUCTURE ----------
    contents_api = f"https://api.github.com/repos/{username}/{repository}/contents"
    contents_response = requests.get(contents_api)

    files, folders = [], []
    if contents_response.status_code == 200:
        for item in contents_response.json():
            if item["type"] == "file":
                files.append(item["name"])
            elif item["type"] == "dir":
                folders.append(item["name"])

    # ---------- STEP 3.2: README CHECK ----------
    readme_api = f"https://api.github.com/repos/{username}/{repository}/readme"
    readme_exists = requests.get(readme_api).status_code == 200

    # ---------- STEP 3.3: LANGUAGE BREAKDOWN ----------
    languages_api = f"https://api.github.com/repos/{username}/{repository}/languages"
    languages_response = requests.get(languages_api)

    languages = []
    if languages_response.status_code == 200:
        languages = list(languages_response.json().keys())

    # ---------- STEP 3.4: COMMIT COUNT ----------
    commits_api = f"https://api.github.com/repos/{username}/{repository}/commits"
    commits_response = requests.get(commits_api)

    commit_count = 0
    if commits_response.status_code == 200:
        commit_count = len(commits_response.json())

    # =========================
    # STEP 4: SCORING SYSTEM
    # =========================

    structure_score = 20 if len(folders) >= 3 else 15 if len(folders) == 2 else 8 if len(folders) == 1 else 0
    documentation_score = 15 if readme_exists else 0
    tech_score = 15 if len(languages) >= 3 else 10 if len(languages) == 2 else 6 if len(languages) == 1 else 0
    commit_score = 20 if commit_count >= 30 else 15 if commit_count >= 15 else 8 if commit_count >= 5 else 0
    popularity_score = 10 if stars >= 50 else 6 if stars >= 10 else 3 if stars >= 1 else 0
    real_world_score = 20 if (readme_exists and commit_count >= 10 and len(folders) >= 2) else 10 if readme_exists else 0

    final_score = (
        structure_score +
        documentation_score +
        tech_score +
        commit_score +
        popularity_score +
        real_world_score
    )

    level = "Advanced" if final_score >= 75 else "Intermediate" if final_score >= 40 else "Beginner"

    # =========================
    # STEP 5.1: AI SUMMARY
    # =========================

    summary_parts = []

    if structure_score >= 15:
        summary_parts.append("Project structure is well organized.")
    else:
        summary_parts.append("Project structure needs improvement.")

    if documentation_score > 0:
        summary_parts.append("Documentation is present and helpful.")
    else:
        summary_parts.append("Documentation is missing or insufficient.")

    if commit_score >= 15:
        summary_parts.append("Commit history shows consistent development.")
    else:
        summary_parts.append("Commit history is irregular.")

    if tech_score >= 10:
        summary_parts.append("The technology stack is appropriate for the project.")
    else:
        summary_parts.append("The technology stack can be enhanced.")

    summary = " ".join(summary_parts)

    # =========================
    # STEP 5.2: PERSONALIZED ROADMAP
    # =========================

    roadmap = []

    if structure_score < 15:
        roadmap.append("Improve folder structure and separate project modules clearly.")

    if not readme_exists:
        roadmap.append("Add a detailed README with installation, usage, and project overview.")

    if commit_score < 15:
        roadmap.append("Commit more frequently with clear and meaningful commit messages.")

    if tech_score < 10:
        roadmap.append("Enhance the project by integrating additional relevant technologies.")

    if real_world_score < 20:
        roadmap.append("Improve real-world usability and handle edge cases.")

    if not roadmap:
        roadmap.append("Project is strong overall. Consider adding tests and CI/CD pipelines.")

    # =========================
    # RENDER RESULT UI
    # =========================
    return render_template(
        "result.html",
        score=final_score,
        level=level,
        summary=summary,
        roadmap=roadmap,
        description=description,
        folders=folders,
        files=files,
        languages=languages,
        commits=commit_count
    )


# =========================
# RUN APPLICATION
# =========================
if __name__ == "__main__":
    app.run(debug=True)

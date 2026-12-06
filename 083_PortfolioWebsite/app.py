from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

PORTFOLIO_DATA = {
    "name": "Rishit Bisoyi",
    "role": "Full-Stack Developer & Python Enthusiast",
    "tagline": "Building clean, fast, and user-friendly web applications.",
    "about": (
        "I am a software developer passionate about Python, web technologies, "
        "and solving real-world problems with simple, maintainable code."
    ),
    "email": "rishit.bisoyi@example.com",
    "github": "https://github.com/rishitbisoyi",
    "linkedin": "https://www.linkedin.com/in/rishit-bisoyi-b02519370/",
    "skills": [
        "Python",
        "Flask",
        "FastAPI",
        "HTML & CSS",
        "JavaScript",
        "SQL / PostgreSQL",
        "Git & Docker",
        "REST APIs",
    ],
    "projects": [
        {
            "title": "TaskFlow CLI",
            "description": "A lightweight command-line task manager with SQLite persistence and tag filtering.",
            "tags": ["Python", "SQLite", "CLI"],
            "link": "#",
        },
        {
            "title": "WeatherPulse",
            "description": "Real-time weather dashboard built with Flask and OpenWeatherMap API.",
            "tags": ["Flask", "REST API", "CSS"],
            "link": "#",
        },
        {
            "title": "NoteVault",
            "description": "Minimalist markdown note-taking web app with instant search and dark mode.",
            "tags": ["Python", "JavaScript", "Markdown"],
            "link": "#",
        },
    ],
}


@app.route("/")
def index():
    return render_template("index.html", data=PORTFOLIO_DATA)


@app.route("/contact", methods=["POST"])
def contact():
    payload = request.get_json(silent=True) or request.form
    name = (payload.get("name") or "").strip()
    email = (payload.get("email") or "").strip()
    message = (payload.get("message") or "").strip()

    if not name or not email or not message:
        return jsonify({"ok": False, "error": "All fields are required."}), 400

    # In production, send an email or persist the message to a database.
    return jsonify({"ok": True, "message": f"Thanks {name}, your message has been received!"})


if __name__ == "__main__":
    app.run(debug=True, port=5000)

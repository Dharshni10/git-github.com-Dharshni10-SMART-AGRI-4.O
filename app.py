from flask import Flask, render_template, request, redirect, session, url_for
import os
import random
import requests
from dotenv import load_dotenv
from werkzeug.utils import secure_filename
import json

app = Flask(__name__)
app.secret_key = "plant_secret_2025"

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
ALLOWED_EXT = {"png", "jpg", "jpeg", "webp"}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXT

# Simple stub for prediction - replace with your ML model inference
def fake_predict(filepath):
    labels = [
        "Healthy",
        "Early Blight",
        "Late Blight",
        "Leaf Spot",
        "Powdery Mildew",
        "Rust"
    ]
    label = random.choice(labels)
    confidence = round(random.uniform(75, 99.9), 1)
    return label, confidence

# Try to import notebook runner (optional). If unavailable, we fall back to fake_predict.
try:
    from notebook_runner import run_notebook
    NB_RUNNER_AVAILABLE = True
except Exception:
    NB_RUNNER_AVAILABLE = False

# Load environment variables (expects .env at project root)
load_dotenv()
GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY')


def generate_suggestions(label, confidence, image_path):
    """Generate professional suggested actions using Gemini (if key present).

    Returns a list of suggestion strings. If the LLM call fails or no key,
    returns sensible default suggestions.
    """
    defaults = [
        "Isolate affected plants: remove nearby healthy plants from contact with the infected one.",
        "Prune damaged leaves carefully and dispose of them away from the crop area.",
        "Use an appropriate organic fungicide or approved treatment following label instructions.",
    ]

    if not GOOGLE_API_KEY:
        return defaults

    # Build a clear prompt asking for JSON output
    prompt = (
        "You are an experienced plant pathologist and agronomist working on the SmartAgri project. "
        "Given a model prediction and confidence for a leaf image, produce 3 concise, professional, actionable recommendations tailored for farmers and greenhouse managers. "
        "For each recommendation include a short explanation and any immediate safety precautions. "
        f"Respond ONLY with a JSON object with key \"suggestions\" whose value is an array of objects with keys 'title' and 'details'.\n\n"
        f"Prediction: {label}\nConfidence: {confidence}%\nImage path: {image_path}\n"
    )

    # Try using REST call to Generative Language API v1beta2
    url = "https://generativelanguage.googleapis.com/v1beta2/models/gemini-2.5-flash-lite:generateText"
    params = {"key": GOOGLE_API_KEY}
    body = {
        "prompt": {"text": prompt},
        "temperature": 0.2,
        "candidate_count": 1,
        "max_output_tokens": 512
    }

    try:
        resp = requests.post(url, params=params, json=body, timeout=20)
        resp.raise_for_status()
        j = resp.json()

        # Try common response formats
        # Format A: { 'candidates': [{'content': '...'}] }
        if 'candidates' in j and isinstance(j['candidates'], list) and len(j['candidates']) > 0:
            text = j['candidates'][0].get('content') or j['candidates'][0].get('output')
        # Format B: { 'output': '...'}
        else:
            text = j.get('output') or j.get('result') or ''

        if not text:
            return defaults

        # Find JSON substring in text
        import re, json as _json
        m = re.search(r"\{\s*\"suggestions\"[\s\S]*\}", text)
        if m:
            try:
                parsed = _json.loads(m.group(0))
                suggestions = parsed.get('suggestions')
                if isinstance(suggestions, list) and len(suggestions) > 0:
                    return [f"{s.get('title', '')}: {s.get('details','')}" for s in suggestions]
            except Exception:
                pass

        # Fallback: split lines and return first 3 non-empty lines
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if len(lines) >= 3:
            return lines[:5]
        return defaults
    except Exception:
        return defaults

@app.route("/", methods=["GET", "POST"])
def login():
    # Accept any username/password (for demo); you can add proper auth later
    if request.method == "POST":
        user = request.form.get("username", "").strip()
        if not user:
            return render_template("login.html", error="Please enter username")
        session["user"] = user
        return redirect(url_for("dashboard"))
    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect(url_for("login"))
    # sample stats (could be dynamic)
    stats = {
        "models": 1,
        "accuracy": "95.2%",
        "uploads_today": 14,
        "last_prediction": "Tomato - Early Blight"
    }
    return render_template("dashboard.html", user=session["user"], stats=stats)

@app.route("/detect", methods=["GET", "POST"])
def detect():
    if "user" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        if "image" not in request.files:
            return render_template("detect.html", error="No file part")
        file = request.files["image"]
        if file.filename == "":
            return render_template("detect.html", error="No selected file")
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            # Try running the provided notebook (if available). The notebook runner
            # should return a dict with 'label' and 'confidence'. If it fails,
            # fall back to the simple fake_predict.
            label = None
            confidence = None
            if NB_RUNNER_AVAILABLE:
                try:
                    res = run_notebook('notebooks/predict.ipynb', filepath)
                    if isinstance(res, dict):
                        label = res.get('label')
                        confidence = res.get('confidence')
                except Exception:
                    label, confidence = fake_predict(filepath)
            else:
                label, confidence = fake_predict(filepath)

            # Pass the saved image path relative to static for preview
            rel_path = f"/static/uploads/{filename}"

            # Generate suggestions via LLM (or fallback defaults)
            suggestions = generate_suggestions(label, confidence, rel_path)

            # If this is an AJAX request (frontend expects JSON), return JSON
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.accept_mimetypes.accept_json and not request.accept_mimetypes.accept_html:
                return json.dumps({
                    'result': label,
                    'confidence': confidence,
                    'img_path': rel_path,
                    'suggestions': suggestions
                }), 200, {'Content-Type': 'application/json'}

            return render_template("detect.html", result=label, confidence=confidence, img_path=rel_path)
        else:
            return render_template("detect.html", error="File type not allowed. Use png/jpg/jpeg/webp.")
    return render_template("detect.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True)

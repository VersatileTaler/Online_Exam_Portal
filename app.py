from flask import Flask, render_template, request, redirect, url_for, session
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
import time
import os

app = Flask(__name__)
# Add enumerate filter for Jinja2
app.jinja_env.filters['enumerate'] = enumerate
app.secret_key = os.environ.get('SECRET_KEY', 'examsecret123')

# ─────────────────────────────
# Exam Questions Bank
# ─────────────────────────────
QUESTIONS = [
    {
        "id": 1,
        "question": "What does CI/CD stand for?",
        "options": [
            "Continuous Integration / Continuous Deployment",
            "Code Integration / Code Deployment",
            "Continuous Inspection / Continuous Delivery",
            "Code Inspection / Code Delivery"
        ],
        "answer": 0
    },
    {
        "id": 2,
        "question": "Which command builds a Docker image?",
        "options": [
            "docker run",
            "docker pull",
            "docker build",
            "docker start"
        ],
        "answer": 2
    },
    {
        "id": 3,
        "question": "What is Kubernetes used for?",
        "options": [
            "Building Docker images",
            "Container orchestration",
            "Version control",
            "Monitoring applications"
        ],
        "answer": 1
    },
    {
        "id": 4,
        "question": "Which tool is used for Infrastructure as Code?",
        "options": [
            "Docker",
            "Jenkins",
            "Terraform",
            "Ansible"
        ],
        "answer": 2
    },
    {
        "id": 5,
        "question": "What does Prometheus collect?",
        "options": [
            "Log files",
            "Source code",
            "Metrics data",
            "Docker images"
        ],
        "answer": 2
    },
    {
        "id": 6,
        "question": "What is a Jenkinsfile?",
        "options": [
            "A Docker configuration file",
            "A Jenkins pipeline definition file",
            "A Kubernetes manifest",
            "An Ansible playbook"
        ],
        "answer": 1
    },
    {
        "id": 7,
        "question": "Which Nginx directive enables WebSocket proxying?",
        "options": [
            "proxy_pass",
            "proxy_set_header Upgrade",
            "proxy_read_timeout",
            "upstream"
        ],
        "answer": 1
    },
    {
        "id": 8,
        "question": "What does git push do?",
        "options": [
            "Downloads code from remote",
            "Creates a new branch",
            "Uploads local commits to remote",
            "Merges branches"
        ],
        "answer": 2
    },
    {
        "id": 9,
        "question": "What is the purpose of a Dockerfile?",
        "options": [
            "Define Kubernetes resources",
            "Configure Nginx",
            "Define how to build a Docker image",
            "Write CI/CD pipeline"
        ],
        "answer": 2
    },
    {
        "id": 10,
        "question": "Which Grafana feature displays metric visualizations?",
        "options": [
            "Playbook",
            "Dashboard",
            "Inventory",
            "Pipeline"
        ],
        "answer": 1
    }
]

# ─────────────────────────────
# In-memory storage
# ─────────────────────────────
submissions = []

# ─────────────────────────────
# Prometheus Metrics
# ─────────────────────────────
EXAM_ATTEMPTS = Counter(
    'exam_attempts_total',
    'Total number of exam attempts'
)

EXAM_COMPLETIONS = Counter(
    'exam_completions_total',
    'Total number of completed exams'
)

EXAM_SCORES = Histogram(
    'exam_score_percentage',
    'Distribution of exam scores',
    buckets=[0, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
)

ACTIVE_EXAMS = Gauge(
    'active_exams_current',
    'Number of currently active exams'
)

TOTAL_SUBMISSIONS = Gauge(
    'exam_total_submissions',
    'Total number of exam submissions'
)

REQUEST_COUNT = Counter(
    'exam_request_count_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

REQUEST_DURATION = Histogram(
    'exam_request_duration_seconds',
    'HTTP request duration',
    ['endpoint']
)

# ─────────────────────────────
# Middleware
# ─────────────────────────────
@app.before_request
def start_timer():
    request._start_time = time.time()

@app.after_request
def track_metrics(response):
    duration = time.time() - request._start_time
    REQUEST_COUNT.labels(
        method=request.method,
        endpoint=request.path,
        status=response.status_code
    ).inc()
    REQUEST_DURATION.labels(
        endpoint=request.path
    ).observe(duration)
    return response

# ─────────────────────────────
# Routes
# ─────────────────────────────
@app.route('/')
def index():
    top_scores = sorted(
        submissions,
        key=lambda x: x['score'],
        reverse=True
    )[:10]
    return render_template(
        'index.html',
        submissions=submissions,
        top_scores=top_scores,
        total_questions=len(QUESTIONS)
    )

@app.route('/start', methods=['POST'])
def start_exam():
    student_name = request.form.get('name', '').strip()
    if not student_name:
        return redirect('/')
    session['student_name'] = student_name
    session['start_time']    = time.time()
    session['answers']       = {}
    EXAM_ATTEMPTS.inc()
    ACTIVE_EXAMS.inc()
    return redirect(url_for('exam'))

@app.route('/exam')
def exam():
    if 'student_name' not in session:
        return redirect('/')
    return render_template(
        'exam.html',
        questions=QUESTIONS,
        student_name=session['student_name']
    )

@app.route('/submit', methods=['POST'])
def submit_exam():
    if 'student_name' not in session:
        return redirect('/')

    student_name = session['student_name']
    start_time   = session.get('start_time', time.time())
    duration     = round(time.time() - start_time, 1)

    # Calculate score
    correct = 0
    answers = {}
    for q in QUESTIONS:
        key      = f"q{q['id']}"
        selected = request.form.get(key)
        if selected is not None:
            selected_int = int(selected)
            answers[q['id']] = selected_int
            if selected_int == q['answer']:
                correct += 1

    score_pct = round((correct / len(QUESTIONS)) * 100, 1)

    # Grade
    if score_pct >= 90:   grade = "A+"
    elif score_pct >= 80: grade = "A"
    elif score_pct >= 70: grade = "B"
    elif score_pct >= 60: grade = "C"
    elif score_pct >= 50: grade = "D"
    else:                 grade = "F"

    submission = {
        'name':      student_name,
        'score':     correct,
        'total':     len(QUESTIONS),
        'score_pct': score_pct,
        'grade':     grade,
        'duration':  duration,
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
        'answers':   answers
    }
    submissions.append(submission)

    # Update metrics
    EXAM_COMPLETIONS.inc()
    EXAM_SCORES.observe(score_pct)
    ACTIVE_EXAMS.dec()
    TOTAL_SUBMISSIONS.set(len(submissions))

    session.pop('student_name', None)
    session.pop('start_time',   None)
    session.pop('answers',      None)

    return render_template(
        'result.html',
        submission=submission,
        questions=QUESTIONS,
        total=len(QUESTIONS)
    )

@app.route('/leaderboard')
def leaderboard():
    top = sorted(
        submissions,
        key=lambda x: x['score'],
        reverse=True
    )[:10]
    return {"leaderboard": top}, 200

@app.route('/metrics')
def metrics():
    return generate_latest(), 200, {
        'Content-Type': CONTENT_TYPE_LATEST
    }

@app.route('/health')
def health():
    return {
        "status":      "healthy",
        "version":     "1.0",
        "app":         "exam-portal",
        "submissions": len(submissions),
        "questions":   len(QUESTIONS)
    }, 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)

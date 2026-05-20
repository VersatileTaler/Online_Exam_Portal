from app import app

def test_home():
    client = app.test_client()
    response = client.get('/')
    assert response.status_code == 200

def test_health():
    client = app.test_client()
    response = client.get('/health')
    assert response.status_code == 200

def test_health_json():
    client = app.test_client()
    data = client.get('/health').get_json()
    assert data['status'] == 'healthy'
    assert data['app'] == 'exam-portal'
    assert data['questions'] == 10

def test_metrics():
    client = app.test_client()
    response = client.get('/metrics')
    assert response.status_code == 200

def test_leaderboard():
    client = app.test_client()
    response = client.get('/leaderboard')
    assert response.status_code == 200

def test_start_exam_redirect():
    client = app.test_client()
    response = client.post('/start', data={'name': 'TestStudent'})
    assert response.status_code == 302

def test_start_exam_no_name():
    client = app.test_client()
    response = client.post('/start', data={'name': ''})
    assert response.status_code == 302

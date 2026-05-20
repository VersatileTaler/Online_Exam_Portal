pipeline {
    agent any

    // ─────────────────────────────
    // Environment Variables
    // ─────────────────────────────
    environment {
        APP_NAME        = 'flask-exam-portal'
        DOCKER_IMAGE    = "vasanth45/${APP_NAME}"
        DOCKER_TAG      = "${BUILD_NUMBER}"
        CONTAINER_PORT  = '5000'
        HOST_PORT       = '80'
        COMPOSE_FILE    = 'docker-compose.yml'
        DOCKER_CREDS    = credentials('dockerhub-credentials')
    }

    // ─────────────────────────────
    // Pipeline Options
    // ─────────────────────────────
    options {
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '10'))
        ansiColor('xterm')
    }

    // ─────────────────────────────
    // Pipeline Stages
    // ─────────────────────────────
    stages {

        // Stage 1: Checkout
        stage('Checkout') {
            steps {
                echo '========== Stage 1: Checkout Code =========='
                checkout scm
                sh 'ls -la'
                sh 'git log --oneline -5'
            }
        }

        // Stage 2: Install Dependencies
        stage('Install Dependencies') {
            steps {
                echo '========== Stage 2: Install Dependencies =========='
                sh '''
                    pip3 install --quiet -r requirements.txt
                    echo "Dependencies installed successfully!"
                '''
            }
        }

        // Stage 3: Run Tests
        stage('Run Tests') {
            steps {
                echo '========== Stage 3: Run Tests =========='
                sh '''
                    pip3 install --quiet pytest pytest-flask
                    pytest test_app.py -v --tb=short
                '''
            }
            post {
                success {
                    echo 'All tests passed!'
                }
                failure {
                    echo 'Tests failed! Stopping pipeline.'
                }
            }
        }

        // Stage 4: Build Docker Image
        stage('Build Docker Image') {
            steps {
                echo '========== Stage 4: Build Docker Image =========='
                sh '''
                    docker build \
                        -t ${DOCKER_IMAGE}:${DOCKER_TAG} \
                        -t ${DOCKER_IMAGE}:latest \
                        .
                    echo "Docker image built successfully!"
                    docker images | grep ${APP_NAME}
                '''
            }
        }

        // Stage 5: Push to Docker Hub
        stage('Push to Docker Hub') {
            steps {
                echo '========== Stage 5: Push to Docker Hub =========='
                sh '''
                    echo ${DOCKER_CREDS_PSW} | \
                    docker login -u ${DOCKER_CREDS_USR} --password-stdin
                    docker push ${DOCKER_IMAGE}:${DOCKER_TAG}
                    docker push ${DOCKER_IMAGE}:latest
                    echo "Image pushed to Docker Hub!"
                '''
            }
        }

        // Stage 6: Deploy with Docker Compose
        stage('Deploy') {
            steps {
                echo '========== Stage 6: Deploy Application =========='
                sh '''
                    cd ${WORKSPACE}
                    docker compose down || true
                    docker compose build
                    docker compose up -d
                    echo "Waiting for services to start..."
                    sleep 20
                    docker compose ps
                '''
            }
        }

        // Stage 7: Health Check
        stage('Health Check') {
            steps {
                echo '========== Stage 7: Health Check =========='
                sh '''
                    echo "Checking Flask app health..."
                    curl -f http://localhost/health
                    echo ""
                    echo "Checking metrics endpoint..."
                    curl -f http://localhost/metrics | head -5
                    echo ""
                    echo "Checking Prometheus..."
                    curl -f http://localhost:9090/-/healthy
                    echo ""
                    echo "All services healthy!"
                '''
            }
        }

        // Stage 8: Verify Prometheus Scraping
        stage('Verify Monitoring') {
            steps {
                echo '========== Stage 8: Verify Monitoring =========='
                sh '''
                    sleep 15
                    curl -s "http://localhost:9090/api/v1/targets" | \
                    python3 -c "
import sys, json
data = json.load(sys.stdin)
targets = data['data']['activeTargets']
exam_target = [t for t in targets if 'flask' in t['labels'].get('job','')]
if exam_target:
    print('Prometheus scraping Flask exam portal!')
    print('Target health:', exam_target[0]['health'])
else:
    print('Warning: Flask target not found in Prometheus')
                    "
                '''
            }
        }
    }

    // ─────────────────────────────
    // Post Pipeline Actions
    // ─────────────────────────────
    post {
        success {
            echo '''
            ========================================
            DEPLOYMENT SUCCESSFUL!
            ========================================
            App URL:        http://localhost
            Prometheus:     http://localhost:9090
            Grafana:        http://localhost:3000
            Jenkins:        http://localhost:8080
            ========================================
            '''
        }
        failure {
            echo '''
            ========================================
            DEPLOYMENT FAILED!
            Check the logs above for errors.
            ========================================
            '''
            sh 'docker compose logs || true'
        }
        always {
            echo 'Pipeline finished!'
            sh 'docker logout || true'
        }
    }
}

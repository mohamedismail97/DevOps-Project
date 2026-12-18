pipeline {
    agent any

    options {
        timestamps()
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Validate Compose & App Syntax') {
            steps {
                sh '''
                    python3 -m py_compile app/main.py
                    docker compose config -q
                '''
            }
        }

        stage('Build & Deploy') {
            steps {
                sh '''
                    cd /app/taskflow-devops
                    if [ ! -f .env ]; then cp .env.example .env; fi
                    docker compose up -d --build
                '''
            }
        }

        stage('Health Check') {
            steps {
                sh '''
                    for i in $(seq 1 15); do
                        if curl -fsS http://localhost/health > /dev/null; then
                            echo "Service is healthy!"
                            exit 0
                        fi
                        sleep 2
                    done
                    echo "Health check failed"
                    exit 1
                '''
            }
        }
    }
}

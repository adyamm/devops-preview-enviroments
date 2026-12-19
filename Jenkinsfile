pipeline {
    agent any
    options {
        disableConcurrentBuilds()
        skipDefaultCheckout()
    }
    parameters {
        choice(name: 'ACTION', choices: ['deploy', 'remove'], description: 'Открыть или закрыть окружение')
        string(name: 'GIT_BRANCH', defaultValue: 'main', description: 'Ветка приложения')
    }
    stages {
        stage('Load automation') {
            steps {
                deleteDir()
                checkout scm
                sh '''
                    git check-ref-format --branch "$GIT_BRANCH" >/dev/null
                    case "$GIT_BRANCH" in @*|-*) exit 1 ;; esac
                '''
            }
        }
        stage('Checkout branch') {
            when { expression { params.ACTION == 'deploy' } }
            steps {
                script {
                    def origin = sh(script: 'git remote get-url origin', returnStdout: true).trim()
                    dir('source') {
                        git url: origin, branch: params.GIT_BRANCH
                        sh 'git log -1 --oneline'
                    }
                }
            }
        }
        stage('Unit tests') {
            when { expression { params.ACTION == 'deploy' } }
            steps {
                dir('source') {
                    sh 'python3 -m unittest -v'
                }
            }
        }
        stage('Build and verify preview') {
            when { expression { params.ACTION == 'deploy' } }
            steps {
                sh 'python3 preview.py deploy "$GIT_BRANCH" --scope "$JOB_NAME"'
            }
        }
        stage('Remove preview') {
            when { expression { params.ACTION == 'remove' } }
            steps {
                sh 'python3 preview.py remove "$GIT_BRANCH" --scope "$JOB_NAME"'
            }
        }
    }
    post {
        always {
            archiveArtifacts artifacts: 'preview-result.json', allowEmptyArchive: true
        }
    }
}

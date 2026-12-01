
pipeline {

    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        skipDefaultCheckout()
        skipStagesAfterUnstable()
        disableRestartFromStage()
    }

    environment {
        DEPLOY_DIR = 'F:\\DevOps\\deployment'
    }

    stages {

        stage('Checkout') {

            steps {
                echo '========================================'
                echo 'CHECKOUT: Getting source code'
                echo '========================================'

                checkout scm

                bat 'echo Branch: %BRANCH_NAME%'
                bat 'echo Build number: %BUILD_NUMBER%'

                echo 'CHECKOUT COMPLETED SUCCESSFULLY'
            }
        }

        stage('Setup') {

            steps {
                echo '========================================'
                echo 'SETUP: Preparing Python environment'
                echo '========================================'

                bat 'call scripts\\setup.bat'
            }
        }

        stage('Test') {

            steps {
                echo '========================================'
                echo 'TEST: Running automated API tests'
                echo '========================================'

                bat 'call scripts\\test.bat'
            }

            post {
                always {
                    junit testResults: 'reports/results.xml',
                          allowEmptyResults: false
                }
            }
        }

        stage('Deploy') {

            when {
                branch 'main'
            }

            steps {
                echo '========================================'
                echo 'DEPLOY: Preparing application release'
                echo '========================================'

                archiveArtifacts(
                    artifacts: 'app.py,database.py,requirements.txt',
                    fingerprint: true
                )

                bat 'call scripts\\deploy.bat'
            }
        }
    }

    post {

        success {
            echo '========================================'
            echo 'PIPELINE COMPLETED SUCCESSFULLY'
            echo "Branch: ${env.BRANCH_NAME}"
            echo "Build number: ${env.BUILD_NUMBER}"
            echo '========================================'
        }

        failure {
            echo '========================================'
            echo 'ERROR: PIPELINE FAILED'
            echo "Branch: ${env.BRANCH_NAME}"
            echo "Build number: ${env.BUILD_NUMBER}"
            echo 'Check console output and test results.'
            echo '========================================'
        }

        unstable {
            echo '========================================'
            echo 'WARNING: PIPELINE IS UNSTABLE'
            echo 'Check test results.'
            echo '========================================'
        }

        aborted {
            echo '========================================'
            echo 'PIPELINE WAS ABORTED'
            echo '========================================'
        }

        always {
            echo 'Pipeline execution finished.'
            echo "Final result: ${currentBuild.currentResult}"
        }
    }
}

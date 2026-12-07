pipeline {

    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        timeout(time: 90, unit: 'MINUTES')
    }

    environment {
        DOCKER_USER        = 'simbudevops'
        IMAGE_NAME         = 'raegan'
        GIT_BRANCH         = 'master'
        CLUSTER_NAME       = 'simbu-cluster'
        AWS_REGION         = 'ap-south-1'
        AWS_DEFAULT_REGION = 'ap-south-1'
    }

    stages {

        stage('Check tools') {
            steps {
                sh 'docker --version && python3 --version && git --version'
            }
        }

        stage('Set image tag') {
            steps {
                script {
                    env.IMAGE_TAG = sh(
                        script: 'git rev-parse --short=12 HEAD',
                        returnStdout: true
                    ).trim()
                }
            }
        }

        stage('Build image') {
            steps {
                sh '''
                    docker build \
                      -f Dockerfile \
                      -t ${DOCKER_USER}/${IMAGE_NAME}:${IMAGE_TAG} \
                      -t ${DOCKER_USER}/${IMAGE_NAME}:latest .
                '''
            }
        }

        stage('Push image') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'dockerhub-creds',
                    usernameVariable: 'DOCKER_USER',
                    passwordVariable: 'DOCKER_PASS'
                )]) {
                    sh '''
                        echo "$DOCKER_PASS" | docker login -u "$DOCKER_USER" --password-stdin
                        docker push ${DOCKER_USER}/${IMAGE_NAME}:${IMAGE_TAG}
                        docker push ${DOCKER_USER}/${IMAGE_NAME}:latest
                        docker logout
                    '''
                }
            }
        }

        stage('Install eksctl, awscli, kubectl, helm') {
            steps {
                sh 'bash eksctl-awscli-kubectl.sh'
            }
        }

        stage('Create EKS cluster') {
            steps {
                withCredentials([[
                    $class: 'AmazonWebServicesCredentialsBinding',
                    credentialsId: 'aws-creds',
                    accessKeyVariable: 'AWS_ACCESS_KEY_ID',
                    secretKeyVariable: 'AWS_SECRET_ACCESS_KEY'
                ]]) {
                    sh '''
                        if eksctl get cluster --name ${CLUSTER_NAME} --region ${AWS_REGION} >/dev/null 2>&1; then
                            echo "Cluster ${CLUSTER_NAME} already exists, skipping creation"
                        else
                            eksctl create cluster \
                              --name=${CLUSTER_NAME} \
                              --region=${AWS_REGION} \
                              --zones=ap-south-1a,ap-south-1b \
                              --version=1.35 \
                              --node-type=c7i-flex.large \
                              --nodes=2
                        fi
                    '''
                }
            }
        }

        stage('Configure kubectl') {
            steps {
                withCredentials([[
                    $class: 'AmazonWebServicesCredentialsBinding',
                    credentialsId: 'aws-creds',
                    accessKeyVariable: 'AWS_ACCESS_KEY_ID',
                    secretKeyVariable: 'AWS_SECRET_ACCESS_KEY'
                ]]) {
                    sh '''
                        aws eks update-kubeconfig --region ${AWS_REGION} --name ${CLUSTER_NAME}
                        kubectl get nodes
                    '''
                }
            }
        }

        stage('Validate Helm chart') {
            steps {
                sh '''
                    helm lint helm/raegan
                    helm template raegan helm/raegan > /dev/null
                '''
            }
        }

        stage('Update GitOps') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'github-creds',
                    usernameVariable: 'GH_USER',
                    passwordVariable: 'GH_TOKEN'
                )]) {
                    sh '''
                        python3 - <<'PY'
import os

path = "helm/raegan/values.yaml"
tag  = os.environ["IMAGE_TAG"]

out = []
for line in open(path).read().splitlines():
    if line.strip().startswith("tag:"):
        indent = line[:len(line) - len(line.lstrip())]
        line = indent + 'tag: "' + tag + '"'
    out.append(line)

open(path, "w").write("\\n".join(out) + "\\n")
PY

                        git config user.name "Jenkins"
                        git config user.email "jenkins@example.com"
                        git add helm/raegan/values.yaml
                        git commit -m "chore(gitops): deploy ${IMAGE_TAG} [skip ci]" || true
                        git push https://${GH_USER}:${GH_TOKEN}@github.com/simbudevops/realtime_project1.git HEAD:${GIT_BRANCH}
                    '''
                }
            }
        }

        stage('Install Argo CD') {
            steps {
                withCredentials([[
                    $class: 'AmazonWebServicesCredentialsBinding',
                    credentialsId: 'aws-creds',
                    accessKeyVariable: 'AWS_ACCESS_KEY_ID',
                    secretKeyVariable: 'AWS_SECRET_ACCESS_KEY'
                ]]) {
                    sh '''
                        if kubectl get crd applications.argoproj.io >/dev/null 2>&1; then
                            echo "Argo CD already installed, skipping install"
                        else
                            kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
                            kubectl apply -n argocd --server-side --force-conflicts \
                              -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
                        fi
                        kubectl -n argocd rollout status deployment/argocd-repo-server --timeout=300s
                        kubectl -n argocd rollout status deployment/argocd-server --timeout=300s
                    '''
                }
            }
        }

        stage('Deploy with Argo CD') {
            steps {
                withCredentials([[
                    $class: 'AmazonWebServicesCredentialsBinding',
                    credentialsId: 'aws-creds',
                    accessKeyVariable: 'AWS_ACCESS_KEY_ID',
                    secretKeyVariable: 'AWS_SECRET_ACCESS_KEY'
                ]]) {
                    sh '''
                        kubectl apply -f gitops/raegan-application.yaml
                        kubectl -n argocd wait --for=jsonpath='{.status.sync.status}'=Synced \
                          application/raegan --timeout=300s || true
                        kubectl -n argocd wait --for=jsonpath='{.status.health.status}'=Healthy \
                          application/raegan --timeout=600s || true
                        kubectl -n argocd get applications
                        kubectl -n raegan get pods,svc
                    '''
                }
            }
        }
    }

    post {
        success {
            echo "Pushed ${DOCKER_USER}/${IMAGE_NAME}:${IMAGE_TAG}. Argo CD deployed it to ${CLUSTER_NAME}."
        }
        failure {
            echo 'Pipeline failed. Review stage logs.'
        }
        always {
            sh 'docker image prune -f || true'
        }
    }
}

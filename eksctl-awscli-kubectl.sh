#!/bin/bash
# Installs eksctl, AWS CLI v2, kubectl and helm. Each tool is skipped if already installed.
set -e

missing=0
for t in eksctl aws kubectl helm; do
  command -v "$t" >/dev/null 2>&1 || missing=1
done

if [ "$missing" = "1" ] && ! sudo -n true 2>/dev/null; then
  echo "ERROR: a tool is missing and the user running this needs passwordless sudo."
  echo "Add this line with 'sudo visudo':  jenkins ALL=(ALL) NOPASSWD:ALL"
  exit 1
fi

mkdir -p /tmp/cli-install
cd /tmp/cli-install

# eksctl
if ! command -v eksctl >/dev/null 2>&1; then
  curl -sL "https://github.com/eksctl-io/eksctl/releases/latest/download/eksctl_Linux_amd64.tar.gz" | tar xz -C /tmp
  sudo mv /tmp/eksctl /usr/local/bin
fi
eksctl version

# AWS CLI v2
# 1. Download the installation file (x86_64)
# 2. Unzip the package
# 3. Run the installer
if ! command -v aws >/dev/null 2>&1; then
  curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
  unzip -q -o awscliv2.zip
  sudo ./aws/install
fi
aws --version

# kubectl
if ! command -v kubectl >/dev/null 2>&1; then
  curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
  sudo install -m 0755 kubectl /usr/local/bin/kubectl
fi
kubectl version --client

# helm
if ! command -v helm >/dev/null 2>&1; then
  curl -fsSL https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash
fi
helm version

# AI-Assisted Order Processing

Starter implementation for an academic AIOps demonstration. The planned system uses SQS, EC2, CloudFormation, CloudWatch, GitHub Actions and human-approved AI recommendations. Local Ollama is the proposed substitute for Bedrock while inference is unavailable.

## Status

This starter contains the order producer, worker and local AI client. AWS infrastructure, monitoring, review agents, approval workflows and demonstration scripts are not yet implemented. No AWS resources are deployed by installing these files.

## Setup

Install Python and run `python -m pip install -r requirements.txt`. Configure AWS credentials outside the repository. Do not commit credentials. The producer and worker require a deployed SQS queue URL. The AI client requires Ollama running locally with the `qwen2.5:3b` model installed.

# AI-Assisted Order Processing — AIDev-AIOps

**Author:** Denny Hoang  
**University:** University of St. Thomas  
**Course:** SEIS 616 — AI-Driven Cloud Infrastructure

## Project Overview

This project demonstrates how AI can assist with infrastructure development, operational monitoring, anomaly investigation, and infrastructure improvement.

The system simulates customer orders using Amazon SQS and EC2 workers. An AI coding agent reviews infrastructure configurations before deployment. During operation, an AIOps agent investigates system overload and explains a recommended infrastructure change. Human approval is required before remediation is deployed.

## System Architecture

```mermaid
flowchart TD
    A[GitHub Commit] --> B[AI Coding Agent Review]
    B --> C[Manual Approval]
    C --> D[Build and Validation]
    D --> E[CloudFormation Deployment]
    E --> F[EC2 Workers]
    G[Order Generator] --> H[Amazon SQS]
    H --> F
    H --> I[CloudWatch Monitoring]
    I --> J[Backlog Alarm]
    J --> K[Manually Invoked AIOps Agent]
    K --> L[AI Recommendation]
    L --> M[Human Approval]
    M --> N[CloudFormation Update]
    N --> F
    H --> O[Dead-Letter Queue]
```

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Order generation, processing, and AI agents |
| Amazon EC2 | Order processing workers |
| Amazon SQS | Customer order queue |
| Amazon CloudWatch | Monitoring and anomaly detection |
| AWS CloudFormation | Infrastructure deployment and updates |
| AWS Auto Scaling | Worker capacity management |
| AWS IAM | Access permissions |
| GitHub Actions | Automated infrastructure review and approved deployment |
| Ollama | Local AI inference |
| Qwen2.5:3b | Language model for AI explanations |
| PowerShell | Interactive demonstration |

## AI Coding Agent

The coding agent reviews the CloudFormation template using deterministic Python checks and AI-generated explanations.

The agent checks:

- Dead-letter queue configuration.
- SQS encryption.
- Worker capacity limits.
- Security group configuration.
- CloudWatch backlog monitoring.

The demonstration temporarily removes the dead-letter queue configuration in memory to simulate an infrastructure design problem. The agent identifies the issue and explains the recommended correction.

The original infrastructure template remains unchanged.

## AIOps Agent

The AIOps agent investigates operational problems using actual AWS data.

It retrieves:

- Waiting orders.
- Orders currently being processed.
- CloudWatch alarm status.
- Alarm threshold.
- Desired worker capacity.
- Maximum worker capacity.

When the system becomes overloaded, deterministic rules identify an eligible scaling action. The AI model explains the cause of the overload and the recommended remediation.

The operator must approve the recommendation before CloudFormation increases the worker capacity from one to two.

## CI/CD Pipeline

The project includes two GitHub Actions workflows.

### AI Infrastructure Review

- Runs infrastructure checks.
- Generates AI explanations.
- Validates the CloudFormation template.
- Reports review success or failure.

### Approved AWS Deployment

- Requires manual workflow initiation and approval.
- Verifies a successful infrastructure review.
- Validates the configuration.
- Deploys updates to the existing CloudFormation stack.

The workflows use a Windows self-hosted GitHub Actions runner with access to the local Ollama model.

## Project Structure

```text
aiops-order-processing/
├── .github/
│   └── workflows/
│       ├── ai-review.yml
│       └── deploy.yml
├── infrastructure/
│   └── template.yaml
├── ai_provider.py
├── aiops_agent.py
├── coding_agent.py
├── generate_orders.py
├── worker.py
├── demo.ps1
├── requirements.txt
├── .gitignore
└── README.md
```

## Environment Setup

The implementation uses:

- Windows PowerShell 5.1
- Python 3.13
- AWS CLI
- AWS Region: us-east-1
- AWS CLI profile: aiops
- Ollama with Qwen2.5:3b
- GitHub Actions self-hosted runner

Install Python dependencies:

```powershell
py -m pip install -r requirements.txt
```

Install the AI model:

```powershell
ollama pull qwen2.5:3b
```

Verify AWS credentials:

```powershell
aws sts get-caller-identity --profile aiops
```

AWS credentials must be configured outside the repository and must not be committed to GitHub.

The deployment also requires an existing VPC, subnets, compatible AMI, and EC2 worker IAM instance profile. Update the deployment parameters in the demonstration script when using a different AWS environment.

## Running the Demonstration

Open PowerShell in the project directory and run:

```powershell
.\demo.ps1
```

The interactive menu provides the following options:

```text
[1] Start AWS Infrastructure
[2] Demonstrate Coding Agent Failure
[3] Demonstrate Coding Agent Success
[4] Check System Health
[5] Simulate Customer Demand
[6] Run AI Investigation and Approval
[7] Monitor System Recovery
[8] Verify Workers and Failed Orders
[9] Shut Down AWS Infrastructure
[0] Exit
```

Start Ollama before running the AI agents.

## Demonstration Scenario

1. Deploy the infrastructure with one EC2 worker.
2. Demonstrate a missing dead-letter queue configuration.
3. Review the correct infrastructure configuration.
4. Verify normal system operation.
5. Generate customer orders to overload the system.
6. Detect the backlog through CloudWatch.
7. Run the AIOps agent to investigate the overload.
8. Manually approve the recommended scaling action.
9. Increase the worker capacity to two.
10. Monitor the backlog until the system recovers.
11. Verify worker health and the dead-letter queue.
12. Delete the AWS infrastructure.

## Testing Results

The system was successfully tested on December 12, 2026.

| Metric | Result |
|---|---|
| Orders generated | 583 |
| Order generation duration | 120 seconds |
| Initial worker capacity | 1 |
| Backlog detected by AIOps agent | 515 |
| CloudWatch alarm threshold | 20 |
| Recommended worker capacity | 2 |
| Manual approval | Approved |
| Final healthy workers | 2 |
| Final waiting orders | 0 |
| Final orders in progress | 0 |
| Final dead-letter queue count | 0 |
| Final CloudWatch status | OK |

### System Recovery

| Time | Waiting Orders | Orders in Progress | CloudWatch |
|---|---:|---:|---|
| 2:49:02 PM | 469 | 1 | ALARM |
| 2:49:33 PM | 446 | 2 | ALARM |
| 2:50:04 PM | 415 | 2 | ALARM |
| 2:56:43 PM | 19 | 2 | ALARM |
| 2:57:15 PM | 20 | 2 | ALARM |
| 2:57:46 PM | 0 | 0 | ALARM |
| 3:00:13 PM | 0 | 0 | ALARM |
| 3:00:44 PM | 0 | 0 | OK |
| 3:01:16 PM | 0 | 0 | OK |

The approximate SQS backlog decreased after the approved scaling action. CloudWatch returned to its normal state after the queue cleared.

Both EC2 workers were verified as healthy, and the dead-letter queue was empty.

## Infrastructure Design Practices

The project demonstrates the following design practices:

- Infrastructure as Code.
- Asynchronous order processing.
- Dead-letter queues for failed messages.
- Infrastructure monitoring.
- Horizontal scaling.
- Human-approved infrastructure changes.
- AI-assisted infrastructure review.
- Controlled remediation.

## Limitations

- The AIOps agent is manually invoked after CloudWatch detects an anomaly.
- Worker capacity is limited to two instances.
- AI explanations are advisory and require human verification.
- Scaling decisions are constrained by deterministic rules.
- SQS message counts are approximate.
- An empty queue does not independently verify the processing history of every individual order.
- The GitHub deployment workflow requires an existing stack.
- The implementation is an academic demonstration rather than a production-ready order processing system.

## Infrastructure Cleanup

Select option 9 in the demonstration menu and type `DELETE` when prompted.

Alternatively, run:

```powershell
aws cloudformation delete-stack --stack-name aiops-order-processing --profile aiops --region us-east-1
```

Wait for deletion to complete:

```powershell
aws cloudformation wait stack-delete-complete --stack-name aiops-order-processing --profile aiops --region us-east-1
```

Following testing, the project stack was successfully deleted. EC2 instances, EBS volumes, Elastic IP addresses, and SQS queues were checked in us-east-1, with no remaining resources found in those checks.

## Technical Documentation

- AWS CloudFormation: https://docs.aws.amazon.com/cloudformation/
- Amazon SQS: https://docs.aws.amazon.com/sqs/
- Amazon EC2: https://docs.aws.amazon.com/ec2/
- Amazon CloudWatch: https://docs.aws.amazon.com/cloudwatch/
- Amazon EC2 Auto Scaling: https://docs.aws.amazon.com/autoscaling/
- AWS Well-Architected Framework: https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html
- GitHub Actions: https://docs.github.com/en/actions
- Ollama: https://ollama.com/
- Qwen2.5: https://ollama.com/library/qwen2.5

## Conclusion

This project demonstrates how AI-assisted infrastructure review, operational monitoring, controlled remediation, and human approval can work together in a cloud infrastructure lifecycle.

The system successfully detected an infrastructure configuration issue, investigated an operational overload, deployed an approved infrastructure change, and recovered to normal operation.
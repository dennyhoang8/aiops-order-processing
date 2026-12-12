
Set-Location $PSScriptRoot

$env:AWS_PROFILE = "aiops"
$env:AWS_DEFAULT_REGION = "us-east-1"

$stackName = "aiops-order-processing"

function Get-Stack {
    $result = aws cloudformation describe-stacks `
        --stack-name $stackName --no-cli-pager

    if ($LASTEXITCODE -ne 0) {
        throw "AWS stack is unavailable."
    }

    return ($result | ConvertFrom-Json).Stacks[0]
}

function Get-StackOutput($key) {
    $stack = Get-Stack
    return ($stack.Outputs | Where-Object {
        $_.OutputKey -eq $key
    }).OutputValue
}

function Show-Menu {

    Write-Host "==========================================" -ForegroundColor Cyan
    Write-Host "     AIOPS ORDER PROCESSING SYSTEM" -ForegroundColor Cyan
    Write-Host "           Denny Hoang"
    Write-Host "==========================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "[1] Start AWS Infrastructure"
    Write-Host "[2] Demonstrate Coding Agent Failure"
    Write-Host "[3] Demonstrate Coding Agent Success"
    Write-Host "[4] Check System Health"
    Write-Host "[5] Simulate Customer Demand"
    Write-Host "[6] Run AI Investigation and Approval"
    Write-Host "[7] Monitor System Recovery"
    Write-Host "[8] Verify Workers and Failed Orders"
    Write-Host "[9] Shut Down AWS Infrastructure"
    Write-Host "[0] Exit"
    Write-Host ""
}

do {
    Show-Menu
    $choice = Read-Host "Select an option"

    try {
        switch ($choice) {
            "1" {
                Write-Host "Deploying AWS infrastructure..." -ForegroundColor Yellow

                aws cloudformation deploy `
                    --template-file infrastructure/template.yaml `
                    --stack-name $stackName `
                    --parameter-overrides `
                    VpcId=vpc-0ba72e9b156b5b0f8 `
                    SubnetIds=subnet-0f64e39d7e6c90968,subnet-0e3c420a634d4bd4e `
                    AmiId=ami-0f293769d5acd59b0 `
                    WorkerCount=1 `
                    WorkerProfile=aiops-ec2-worker-role `
                    --no-fail-on-empty-changeset `
                    --no-cli-pager

                if ($LASTEXITCODE -ne 0) {
                    throw "Deployment failed."
                }

                Write-Host "Infrastructure deployment completed." -ForegroundColor Green
            }

            "2" {
                Write-Host "Simulating missing DLQ configuration..." -ForegroundColor Yellow
                py coding_agent.py --demo-missing-dlq
            }

            "3" {
                Write-Host "Reviewing correct infrastructure..." -ForegroundColor Cyan
                py coding_agent.py
            }

            "4" {
                py aiops_agent.py
            }

            "5" {
                $queueUrl = Get-StackOutput "QueueUrl"

                Write-Host "Generating orders for 120 seconds..." -ForegroundColor Yellow

                py generate_orders.py `
                    --queue-url $queueUrl `
                    --rate 5 `
                    --duration 120
            }

            "6" {
                Write-Host "Running AI investigation..." -ForegroundColor Cyan
                py aiops_agent.py
            }

            "7" {
                Write-Host "Monitoring recovery for 60 seconds." -ForegroundColor Cyan

                $queueUrl = Get-StackOutput "QueueUrl"
                $alarmName = Get-StackOutput "AlarmName"

                for ($i = 0; $i -lt 3; $i++) {
                    Get-Date

                    aws sqs get-queue-attributes `
                        --queue-url $queueUrl `
                        --attribute-names ApproximateNumberOfMessages ApproximateNumberOfMessagesNotVisible `
                        --no-cli-pager

                    aws cloudwatch describe-alarms `
                        --alarm-names $alarmName `
                        --query "MetricAlarms[0].StateValue" `
                        --output text `
                        --no-cli-pager

                    if ($i -lt 2) {
                        Start-Sleep -Seconds 30
                    }
                }
            }

            "8" {
                $workerGroup = Get-StackOutput "WorkerGroupName"
                $dlqUrl = Get-StackOutput "DeadLetterQueueUrl"

                Write-Host "WORKER HEALTH" -ForegroundColor Cyan

                aws autoscaling describe-auto-scaling-groups `
                    --auto-scaling-group-names $workerGroup `
                    --query "AutoScalingGroups[0].Instances[*].[InstanceId,LifecycleState,HealthStatus]" `
                    --output table `
                    --no-cli-pager

                Write-Host "DEAD-LETTER QUEUE" -ForegroundColor Cyan

                aws sqs get-queue-attributes `
                    --queue-url $dlqUrl `
                    --attribute-names ApproximateNumberOfMessages ApproximateNumberOfMessagesNotVisible `
                    --no-cli-pager
            }

            "9" {
                $confirm = Read-Host "Delete AWS infrastructure? Type DELETE"

                if ($confirm -ceq "DELETE") {
                    aws cloudformation delete-stack `
                        --stack-name $stackName

                    if ($LASTEXITCODE -ne 0) {
                        throw "Deletion request failed."
                    }

                    Write-Host "Waiting for AWS resources to be deleted..." -ForegroundColor Yellow

                    aws cloudformation wait stack-delete-complete `
                        --stack-name $stackName

                    if ($LASTEXITCODE -ne 0) {
                        throw "Could not verify stack deletion."
                    }

                    Write-Host "AWS stack deleted successfully." -ForegroundColor Green
                }
                else {
                    Write-Host "Shutdown cancelled."
                }
            }

            "0" {
                Write-Host "Exiting demonstration."
            }

            default {
                Write-Host "Invalid option." -ForegroundColor Red
            }
        }
    }
    catch {
        Write-Host $_.Exception.Message -ForegroundColor Red
    }

    if ($choice -ne "0") {
        Write-Host ""
        Read-Host "Press Enter to return to the menu"
    }

} while ($choice -ne "0")


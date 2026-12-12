import argparse
import json
import urllib.request
from pathlib import Path
import subprocess
import boto3


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--profile', default='aiops')
    parser.add_argument('--region', default='us-east-1')
    parser.add_argument('--stack', default='aiops-order-processing')
    args = parser.parse_args()
    session = boto3.Session(profile_name=args.profile, region_name=args.region)
    cf = session.client('cloudformation')
    stack = cf.describe_stacks(StackName=args.stack)['Stacks'][0]
    outputs = {x['OutputKey']: x['OutputValue'] for x in stack['Outputs']}
    sqs = session.client('sqs').get_queue_attributes(QueueUrl=outputs['QueueUrl'], AttributeNames=['ApproximateNumberOfMessages', 'ApproximateNumberOfMessagesNotVisible'])['Attributes']
    alarm = session.client('cloudwatch').describe_alarms(AlarmNames=[outputs['AlarmName']])['MetricAlarms'][0]
    group = session.client('autoscaling').describe_auto_scaling_groups(AutoScalingGroupNames=[outputs['WorkerGroupName']])['AutoScalingGroups'][0]
    data = {'waiting': int(sqs['ApproximateNumberOfMessages']), 'in_progress': int(sqs['ApproximateNumberOfMessagesNotVisible']), 'alarm': alarm['StateValue'], 'threshold': alarm['Threshold'], 'desired_workers': group['DesiredCapacity'], 'max_workers': group['MaxSize']}
    print('LIVE AWS DATA\n' + json.dumps(data, indent=2))
    if not (
        data['alarm'] == 'ALARM'
        and data['waiting'] > data['threshold']
        and data['desired_workers'] == 1
        and data['max_workers'] >= 2
    ):
        print('No infrastructure change needed.')
        return

    allowed = min(2, data['max_workers'])
    prompt = (
        'An AWS order processing system is overloaded. '
        'Verified metrics: ' + json.dumps(data) + '. '
        'One worker is running and two workers are permitted. '
        'Increasing to two workers is the permitted remediation. '
        'Explain why this would help. '
        'Return JSON with root_cause, desired_workers, and explanation. '
        'Set desired_workers to 2. Human approval is required.'
    )
    request = urllib.request.Request('http://localhost:11434/api/generate', data=json.dumps({'model':'qwen2.5:3b','prompt':prompt,'stream':False,'format':'json','options':{'temperature':0}}).encode(), headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(request, timeout=180) as response:
        result = json.loads(json.load(response)['response'])
    print('\nAI RECOMMENDATION\n' + json.dumps(result, indent=2))
    target = result.get('desired_workers')
    if type(target) is not int or not 1 <= target <= allowed:
        print('Rejected: invalid worker count.'); return
    if target == data['desired_workers']:
        print('No infrastructure change needed.'); return
    if not (target == 2 and data['desired_workers'] == 1 and data['alarm'] == 'ALARM' and data['waiting'] > data['threshold']):
        print('Rejected: scaling conditions not met.'); return
    if input('Approve scaling from 1 to 2 workers? Type yes: ').strip().lower() != 'yes':
        print('Rejected by operator.'); return
    # Recheck live state after approval; never deploy a stale recommendation.
    fresh = session.client('autoscaling').describe_auto_scaling_groups(AutoScalingGroupNames=[outputs['WorkerGroupName']])['AutoScalingGroups'][0]
    fresh_alarm = session.client('cloudwatch').describe_alarms(AlarmNames=[outputs['AlarmName']])['MetricAlarms'][0]
    fresh_queue = session.client('sqs').get_queue_attributes(QueueUrl=outputs['QueueUrl'], AttributeNames=['ApproximateNumberOfMessages'])['Attributes']
    if fresh['DesiredCapacity'] != 1 or fresh['MaxSize'] < 2 or fresh_alarm['StateValue'] != 'ALARM' or int(fresh_queue['ApproximateNumberOfMessages']) <= fresh_alarm['Threshold']:
        print('Conditions changed. No deployment.'); return
    template = Path(__file__).resolve().parent / 'infrastructure' / 'template.yaml'
    params = [f"{p['ParameterKey']}={2 if p['ParameterKey']=='WorkerCount' else p['ParameterValue']}" for p in stack['Parameters']]
    subprocess.run(['aws','cloudformation','deploy','--template-file',str(template),'--stack-name',args.stack,'--parameter-overrides',*params,'--profile',args.profile,'--region',args.region,'--no-cli-pager'], check=True)
    print('Approved deployment completed. Verify worker health and queue recovery.')

if __name__ == '__main__':
    main()



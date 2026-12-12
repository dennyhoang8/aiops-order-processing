import argparse
import json
import urllib.request
from pathlib import Path
import yaml


class CfnLoader(yaml.SafeLoader):
    pass


def intrinsic(loader, tag, node):
    if isinstance(node, yaml.ScalarNode):
        value = loader.construct_scalar(node)
    elif isinstance(node, yaml.SequenceNode):
        value = loader.construct_sequence(node)
    else:
        value = loader.construct_mapping(node)
    return {tag: value}


CfnLoader.add_multi_constructor('!', intrinsic)


def checks(template):
    resources = template.get('Resources', {})
    def props(name):
        return resources.get(name, {}).get('Properties', {})
    queue = props('OrderQueue')
    dlq = props('DeadLetterQueue')
    redrive = queue.get('RedrivePolicy', {})
    group = props('WorkerGroup')
    security = props('WorkerSecurityGroup')
    launch = props('WorkerLaunchTemplate').get('LaunchTemplateData', {})
    alarm = props('BacklogAlarm')
    params = template.get('Parameters', {}).get('WorkerCount', {})
    def is_type(name, kind):
        return resources.get(name, {}).get('Type') == kind
    def target_ok():
        return redrive.get('deadLetterTargetArn') in ({'GetAtt': 'DeadLetterQueue.Arn'}, {'GetAtt': ['DeadLetterQueue', 'Arn']}, {'Fn::GetAtt': ['DeadLetterQueue', 'Arn']})
    tests = [
        ('DLQ', is_type('DeadLetterQueue', 'AWS::SQS::Queue') and target_ok() and redrive.get('maxReceiveCount') == 3, 'OrderQueue must link to DeadLetterQueue with maxReceiveCount 3.'),
        ('ENCRYPTION', queue.get('SqsManagedSseEnabled') is True and dlq.get('SqsManagedSseEnabled') is True, 'Enable SQS-managed encryption on both queues.'),
        ('CAPACITY', str(group.get('MinSize')) == '1' and str(group.get('MaxSize')) == '2' and group.get('DesiredCapacity') in ({'Ref':'WorkerCount'},) and params.get('AllowedValues') == [1,2], 'Set worker bounds to 1 and 2 and constrain WorkerCount.'),
        ('SECURITY', is_type('WorkerSecurityGroup','AWS::EC2::SecurityGroup') and not security.get('SecurityGroupIngress') and not any(r.get('Type') == 'AWS::EC2::SecurityGroupIngress' for r in resources.values()) and any({'Ref':'WorkerSecurityGroup'} in n.get('Groups', []) for n in launch.get('NetworkInterfaces', [])), 'Verify the worker security group is attached and has no template-defined inbound rules.'),
        ('MONITORING', is_type('BacklogAlarm','AWS::CloudWatch::Alarm') and alarm.get('Namespace') == 'AWS/SQS' and alarm.get('MetricName') == 'ApproximateNumberOfMessagesVisible' and alarm.get('Threshold') == 20 and alarm.get('ComparisonOperator') == 'GreaterThanThreshold' and {'Name':'QueueName','Value':{'GetAtt':'OrderQueue.QueueName'}} in alarm.get('Dimensions', []), 'Configure a queue backlog alarm above 20 waiting orders.'),
    ]
    return [{'id': name, 'status': 'PASS' if ok else 'FAIL', 'rule': rule} for name, ok, rule in tests]


def main():
    parser = argparse.ArgumentParser(description='Read-only verified AI code review')
    parser.add_argument('--template', type=Path, default=Path(__file__).resolve().parent/'infrastructure'/'template.yaml')
    parser.add_argument('--demo-missing-dlq', action='store_true')
    parser.add_argument('--checks-only', action='store_true')
    args = parser.parse_args()
    template = yaml.load(args.template.read_text(encoding='utf-8-sig'), Loader=CfnLoader)
    if args.demo_missing_dlq:
        template['Resources']['OrderQueue']['Properties'].pop('RedrivePolicy', None)
        print('DEMO ONLY: removed RedrivePolicy in memory; original unchanged.')
    results = checks(template)
    print('VERIFIED PYTHON CHECKS', flush=True)
    for result in results:
        print(result['status'], result['id'], '-', result['rule'], flush=True)
    failed = [r for r in results if r['status'] == 'FAIL']
    if not args.checks_only:
        prompt = ('You are an infrastructure coding agent. Python has already verified these project-specific checks. '
                  'Explain only failed checks and their fixes. Do not invent additional findings. '
                  'Return JSON with findings, an array of objects with id and explanation. '
                  'If no failed checks, return {"findings": []}. Verified checks: '+json.dumps(results))
        req = urllib.request.Request('http://localhost:11434/api/generate', data=json.dumps({'model':'qwen2.5:3b','prompt':prompt,'stream':False,'format':'json','options':{'temperature':0}}).encode(), headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(req, timeout=180) as response:
            answer = json.loads(json.load(response)['response'])
        allowed = {r['id'] for r in failed}
        print('\nAI EXPLANATIONS (advisory; human verification required)')
        for item in answer.get('findings', []):
            if isinstance(item, dict) and item.get('id') in allowed and isinstance(item.get('explanation'), str):
                print(item['id'], '-', item['explanation'])
            else:
                print('Rejected unsupported AI finding.')
    print('\nREVIEW RESULT:', 'FAIL - human review required' if failed else 'PASS - selected checks only')
    print('No files modified and no AWS changes made.')
    return 1 if failed else 0


if __name__ == '__main__':
    raise SystemExit(main())

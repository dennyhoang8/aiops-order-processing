import argparse, json, time, uuid
import boto3

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--queue-url', required=True)
    p.add_argument('--rate', type=float, default=0.2)
    p.add_argument('--duration', type=int, default=30)
    a = p.parse_args()
    if a.rate <= 0 or a.duration <= 0:
        p.error('rate and duration must be positive')
    sqs = boto3.client('sqs')
    end = time.monotonic() + a.duration
    count = 0
    while time.monotonic() < end:
        start = time.monotonic()
        sqs.send_message(QueueUrl=a.queue_url, MessageBody=json.dumps({'order_id': str(uuid.uuid4())}))
        count += 1
        time.sleep(max(0, 1/a.rate - (time.monotonic()-start)))
    print(f'Sent {count} orders')

if __name__ == '__main__':
    main()

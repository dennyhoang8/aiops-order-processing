import argparse, json, time
import boto3

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--queue-url', required=True)
    p.add_argument('--delay', type=float, default=2)
    a = p.parse_args()
    if not 0 <= a.delay < 30:
        p.error('delay must be between 0 and 30 seconds')
    sqs = boto3.client('sqs')
    while True:
        result = sqs.receive_message(QueueUrl=a.queue_url, WaitTimeSeconds=20, MaxNumberOfMessages=1, VisibilityTimeout=60)
        for msg in result.get('Messages', []):
            try:
                order = json.loads(msg['Body'])
                order_id = order['order_id']
                time.sleep(a.delay)
                print(f'Processed {order_id}', flush=True)
                sqs.delete_message(QueueUrl=a.queue_url, ReceiptHandle=msg['ReceiptHandle'])
            except (ValueError, KeyError, TypeError) as exc:
                print(f'Invalid order: {exc}', flush=True)

if __name__ == '__main__':
    main()

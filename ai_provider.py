import json, os, urllib.request

def ask(prompt):
    payload = json.dumps({'model': os.getenv('OLLAMA_MODEL', 'qwen2.5:3b'), 'prompt': prompt, 'stream': False}).encode()
    req = urllib.request.Request('http://127.0.0.1:11434/api/generate', data=payload, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=180) as response:
        return json.load(response)['response']

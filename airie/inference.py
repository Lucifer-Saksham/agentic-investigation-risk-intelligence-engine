"""Managed loopback-only GGUF process, offline mode and constrained JSON."""
import secrets
import json,os,socket,subprocess,time
from pathlib import Path
from urllib.request import Request,build_opener,ProxyHandler

class Runtime:
    def __init__(self,index=1):
        if index not in (1,2):
            raise ValueError("Unknown model")
        self.asset=json.loads(Path('configs/assets.json').read_text())['assets'][index]
        self.model=Path('models')/self.asset['revision']/self.asset['files'][0]['path']
        self.client=build_opener(ProxyHandler({}))
        self.log=Path(f'artifacts/llama-{index}-{time.time_ns()}.log')

    def __enter__(self):
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            port=sock.getsockname()[1]
        self.key=secrets.token_hex(32)
        self.url=f'http://127.0.0.1:{port}'
        start=time.monotonic()
        with self.log.open('w') as out:
            self.proc=subprocess.Popen(['artifacts/runtime/bin/llama-server','-m',str(self.model),
                '--host','127.0.0.1','--port',str(port),'--offline','-lv','4','--no-webui','-ngl','99',
                '-c','4096','-np','1','--jinja','--no-context-shift'],stdout=out,stderr=out,
                env={"LLAMA_API_KEY":self.key,'HOME':str(Path('artifacts').resolve()),'PATH':'/usr/bin:/bin','HF_HUB_OFFLINE':'1'})
        try:
            while time.monotonic()-start<120 and self.proc.poll() is None:
                try:
                    with self.client.open(self.url+'/health',timeout=1) as r:
                        if json.load(r)['status']=='ok':
                            self.load_seconds=time.monotonic()-start
                            return self
                except OSError:
                    time.sleep(.2)
            raise RuntimeError(f'Server unavailable, inspect {self.log}')
        except BaseException:
            self.__exit__()
            raise

    def __exit__(self,*args):
        self.proc.terminate()
        try:
            self.proc.wait(8)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()

    def generate(self,messages,schema,limit=256,timeout=120):
        if not 1<=limit<=1024 or not 0<timeout<=120:
            raise ValueError("Invalid generation limits")
        payload=dict(messages=messages,temperature=0,seed=17,max_tokens=limit,
            response_format=dict(type='json_schema',json_schema=dict(name='result',strict=True,schema=schema)))
        req=Request(self.url+'/v1/chat/completions',json.dumps(payload).encode(),{'Authorization':'Bearer '+self.key,'Content-Type':'application/json'})
        with self.client.open(req,timeout=timeout) as r:
            response=json.load(r)
        choice=response['choices'][0]
        if choice['finish_reason']!='stop':
            raise ValueError("Incomplete generation")
        return json.loads(choice['message']['content']),response['usage'],response.get('timings',{})

if __name__=='__main__':
    import sys
    with Runtime(int(sys.argv[1])) as rt:
        print(rt.log,rt.load_seconds,flush=True)
        print(rt.generate([dict(role='user',content='What is 17 plus 25? Give the numeric answer.')],
            dict(type='object',properties=dict(answer=dict(type='integer')),required=['answer'],additionalProperties=False)))

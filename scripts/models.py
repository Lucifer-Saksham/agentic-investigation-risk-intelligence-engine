"""Download pinned public publisher weights, preserving partial transfers."""
import hashlib,json,subprocess,sys
from pathlib import Path

def acquire(index):
    asset=json.loads(Path('configs/assets.json').read_text())['assets'][index]
    if asset['source'] not in {'https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF',
        'https://huggingface.co/Qwen/Qwen2.5-7B-Instruct-GGUF','https://huggingface.co/BAAI/bge-small-en-v1.5'}:
        raise ValueError("Unexpected publisher")
    for item in asset['files']:
        dest=Path('models')/asset['revision']/item['path']
        if not dest.resolve().is_relative_to(Path('models').resolve()):
            raise ValueError("Unsafe asset path")
        dest.parent.mkdir(parents=True,exist_ok=True)
        path=dest if dest.exists() else dest.with_suffix('.partial')
        if not path.exists() or path.stat().st_size<item['bytes']:
            if dest.exists():
                raise ValueError("Invalid local asset")
            url=asset['source']+'/resolve/'+asset['revision']+'/'+item['path']
            subprocess.run(['curl','--proto','=https','-fsSL','--retry','3','--connect-timeout','20',
                '--speed-time','60','--speed-limit','1000','-C','-','-o',str(path),url],check=True)
        if path.stat().st_size!=item['bytes']:
            raise ValueError("Invalid length")
        with path.open('rb') as f:
            sha=hashlib.file_digest(f,'sha256').hexdigest()
        if item['sha256']:
            if sha!=item['sha256']:
                raise ValueError("Incorrect model digest")
        elif hashlib.sha1(f"blob {item['bytes']}\0".encode()+path.read_bytes()).hexdigest()!=item['git_blob']:
            raise ValueError("Incorrect tokenizer Git object ID")
        if path!=dest:
            path.rename(dest)
        print(dest,sha,flush=True)
if __name__=='__main__':
    for index in sys.argv[1:]:
        acquire(int(index))

from pathlib import Path
from airie.retrieval import Index,chunks

def policies(encoder):
    text=Path('corpus/review-v1.txt').read_text()
    return Index(encoder,list(chunks('review',1,text)))

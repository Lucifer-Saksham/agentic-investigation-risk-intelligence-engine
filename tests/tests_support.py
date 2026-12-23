import numpy as np
class FakeModel:
    def __init__(self,items):
        self.items=iter(items)
        self.prompts=[]
    def generate(self,messages,schema,limit,timeout):
        self.prompts.append(str(messages))
        field=next(iter(schema['properties']))
        return {field:next(self.items)},dict(completion_tokens=8),{}

class FakeEncoder:
    def encode(self,texts):
        return np.ones((len(texts),2))

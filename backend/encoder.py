from functools import lru_cache
from pathlib import Path
import numpy as np
import onnxruntime as ort
from sentencepiece import SentencePieceProcessor
from threading import Lock

_inference=Lock()

ROOT=Path(__file__).resolve().parents[1]/'data/e5'

@lru_cache(1)
def encoder():
    options=ort.SessionOptions()
    options.intra_op_num_threads=1
    options.enable_cpu_mem_arena=False
    options.enable_mem_pattern=False
    options.graph_optimization_level=ort.GraphOptimizationLevel.ORT_DISABLE_ALL
    session=ort.InferenceSession(str(ROOT/'model.onnx'),options,providers=['CPUExecutionProvider'])
    tokenizer=SentencePieceProcessor(model_file=str(ROOT/'e5.model'))
    return tokenizer,session

def embed(texts, passage=False):
    with _inference:
        return _embed(texts,passage)

def _embed(texts,passage):
    tokenizer,session=encoder()
    prefix='passage: ' if passage else 'query: '
    batch=[[0]+tokenizer.encode(prefix+t)[:510]+[2] for t in texts]
    width=max(map(len,batch))
    ids=np.asarray([row+[1]*(width-len(row)) for row in batch],dtype=np.int64)
    mask=(ids!=1).astype(np.int64)
    inputs={'input_ids':ids,'attention_mask':mask,'token_type_ids':np.zeros_like(ids)}
    hidden=session.run(None,{item.name:inputs[item.name] for item in session.get_inputs()})[0]
    pooled=(hidden*mask[:,:,None]).sum(axis=1)
    vectors=pooled/np.maximum(np.linalg.norm(pooled,axis=1,keepdims=True),1e-12)
    return [row.astype('float32').tobytes() for row in vectors]

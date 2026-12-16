from functools import lru_cache
from pathlib import Path
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

ROOT=Path(__file__).resolve().parents[1]/'data/e5'

@lru_cache(1)
def encoder():
    tokenizer=Tokenizer.from_file(str(ROOT/'tokenizer.json'))
    tokenizer.enable_padding(pad_id=1,pad_token='<pad>')
    tokenizer.enable_truncation(max_length=512)
    options=ort.SessionOptions()
    options.intra_op_num_threads=3
    session=ort.InferenceSession(str(ROOT/'model.onnx'),options,providers=['CPUExecutionProvider'])
    return tokenizer,session

def embed(texts, passage=False):
    tokenizer,session=encoder()
    prefix='passage: ' if passage else 'query: '
    batch=tokenizer.encode_batch([prefix+t for t in texts])
    ids=np.asarray([item.ids for item in batch],dtype=np.int64)
    mask=np.asarray([item.attention_mask for item in batch],dtype=np.int64)
    inputs={'input_ids':ids,'attention_mask':mask,'token_type_ids':np.zeros_like(ids)}
    hidden=session.run(None,{item.name:inputs[item.name] for item in session.get_inputs()})[0]
    pooled=(hidden*mask[:,:,None]).sum(axis=1)
    vectors=pooled/np.maximum(np.linalg.norm(pooled,axis=1,keepdims=True),1e-12)
    return [row.astype('float32').tobytes() for row in vectors]

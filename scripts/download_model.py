"""Fetch and verify the exact multilingual E5 CPU assets."""
import hashlib
from pathlib import Path
from urllib.request import urlopen
from shutil import copyfileobj

root=Path(__file__).resolve().parents[1]/'data/e5'
root.mkdir(exist_ok=True,parents=True)
for remote,name,digest in [
    ('onnx/model_quantized.onnx','model.onnx','f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193'),
    ('tokenizer.json','tokenizer.json','0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39')]:
    path=root/name
    def verified(file):
        with file.open('rb') as f:
            return hashlib.file_digest(f,'sha256').hexdigest()==digest
    if path.exists() and verified(path):continue
    tmp=path.with_suffix('.part')
    with urlopen('https://huggingface.co/Xenova/multilingual-e5-small/resolve/main/'+remote,timeout=180) as response,tmp.open('wb') as out:
        copyfileobj(response,out)
    if not verified(tmp):raise SystemExit('Unexpected checksum for '+name)
    tmp.replace(path)

# Preserve the E5 unigram vocabulary, IDs and normalization in a compact
# SentencePiece file. Avoid deserializing tokenizer.json on the free instance.
import base64
import json
from sentencepiece import sentencepiece_model_pb2 as sp
config=json.loads((root/'tokenizer.json').read_text())
model=sp.ModelProto()
model.normalizer_spec.precompiled_charsmap=base64.b64decode(
    config['normalizer']['normalizers'][0]['precompiled_charsmap'])
vocab=config['model']['vocab']
model.trainer_spec.CopyFrom(sp.TrainerSpec(
    vocab_size=len(vocab),bos_id=0,pad_id=1,eos_id=2,unk_id=3))
for i,(piece,score) in enumerate(vocab):
    model.pieces.add(piece=piece,score=score,type=2 if i==3 else 3 if i<3 or piece=='<mask>' else 1)
(root/'e5.model').write_bytes(model.SerializeToString())

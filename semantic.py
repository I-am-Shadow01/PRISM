"""Local, pinned multilingual E5 quantized embeddings. No remote inference."""
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
from huggingface_hub import hf_hub_download

REPO = "Xenova/multilingual-e5-small"
REV = "3acb1fa45c83e69002b1641b37f3cccc132cdd63"

class Encoder:
    def __init__(self, download=False):
        args = dict(repo_id=REPO, revision=REV, token=False, local_files_only=not download)
        self.tokenizer = Tokenizer.from_file(hf_hub_download(filename="tokenizer.json", **args))
        self.tokenizer.enable_truncation(max_length=256)
        self.tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
        opts=ort.SessionOptions()
        opts.intra_op_num_threads=4
        opts.inter_op_num_threads=1
        self.session=ort.InferenceSession(hf_hub_download(filename="onnx/model_quantized.onnx", **args), sess_options=opts, providers=["CPUExecutionProvider"])
        self.inputs={x.name for x in self.session.get_inputs()}

    def encode(self, texts, prefix="query: "):
        result=[]
        for i in range(0,len(texts),32):
            batch=self.tokenizer.encode_batch([prefix+x for x in texts[i:i+32]])
            mask=np.array([x.attention_mask for x in batch], dtype=np.int64)
            feed={"input_ids":np.array([x.ids for x in batch],dtype=np.int64),"attention_mask":mask,"token_type_ids":np.array([x.type_ids for x in batch],dtype=np.int64)}
            output=self.session.run(None,{k:v for k,v in feed.items() if k in self.inputs})[0]
            vectors=(output*mask[:,:,None]).sum(axis=1)/np.maximum(mask.sum(axis=1,keepdims=True),1)
            vectors/=np.maximum(np.linalg.norm(vectors,axis=1,keepdims=True),1e-12)
            result.append(vectors.astype(np.float32))
        return np.concatenate(result) if result else np.empty((0,384),dtype=np.float32)

if __name__=="__main__":
    import sys
    model=Encoder(download="--download" in sys.argv)
    print(model.encode(["ข่าวน้ำท่วม","ฝนตกหนัก"]).shape)

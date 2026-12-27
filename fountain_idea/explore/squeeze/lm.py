# /// script
# requires-python = ">=3.11"
# dependencies = ["torch", "transformers"]
# ///
"""Small AI language models on the same text: ideal code length, no coder built. Several minutes."""
import torch,json,sys,math,time
from transformers import AutoTokenizer,AutoModelForCausalLM
D=json.load(open('test.json')); Q=D['qso']; big='\n\n'.join(D['pages'][1:11]); out={}
for name in ("HuggingFaceTB/SmolLM2-135M","HuggingFaceTB/SmolLM2-360M","Qwen/Qwen3-0.6B"):
    k=AutoTokenizer.from_pretrained(name); m=AutoModelForCausalLM.from_pretrained(name,dtype=torch.float32).to('mps').eval(); eos=k.convert_tokens_to_ids('<|endoftext|>'); t0=time.time()
    @torch.no_grad()
    def bits(pre,text):
        """bits for text (and a newline after it) given pre, 2048-token window"""
        a=[eos]+(k(pre).input_ids if pre else []); b=k(text+'\n').input_ids; x=a+b; s=0.
        W=2048; i=len(a)
        while i<len(x):
            lo=max(0,min(i-1024,len(x)-W)) if len(x)>W else 0; hi=min(len(x),lo+W); g=torch.log_softmax(m(torch.tensor([x[lo:hi]],device='mps')).logits[0].float(),-1).cpu(); s-=sum(g[j-1-lo,x[j]].item() for j in range(i,hi)); i=hi
        return s/math.log(2)
    B=lambda pre,t:math.ceil((bits(pre,t)+1)/8); r={}
    oth={s:'\n'.join(q for o in Q if o!=s for q in Q[o])[-4200:]+'\n\n' for s in Q}
    r['qso cold, never saw contacts']=[(len(q),B('',q)) for s in Q for q in Q[s]]; r['qso single']=[(len(q),B(oth[s],q)) for s in Q for q in Q[s]]
    r['qso with memory']=[(len(q),B(oth[s]+''.join(v+'\n' for v in Q[s][:i]),q)) for s in Q for i,q in enumerate(Q[s])]
    r['chat']=[(len(q),B('',q)) for q in D['chat']]; r['page']=[(len(q),B('',q)) for q in D['pages']]; r['ten pages']=[(len(big),B('',big))]; out[name]=r
    print(name,{a:round(8*sum(y for _,y in v)/sum(x for x,_ in v),2) for a,v in r.items()},round(time.time()-t0),'s',flush=True); del m
json.dump(out,open('lm.json','w'))

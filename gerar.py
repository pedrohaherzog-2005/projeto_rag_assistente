from functools import lru_cache
import os,torch
from transformers import AutoTokenizer,AutoModelForCausalLM
from coleta import ler,salvar

@lru_cache
def carregar():
    nome=os.getenv('QWEN','Qwen/Qwen3-0.6B')
    return AutoTokenizer.from_pretrained(nome),AutoModelForCausalLM.from_pretrained(nome,dtype=torch.float32).eval()

@torch.inference_mode()
def responder(msg):
    tok,llm=carregar()
    entrada=tok.apply_chat_template([{'role':'user','content':msg}],tokenize=True,add_generation_prompt=True,
        enable_thinking=False,return_tensors='pt',return_dict=True)
    out=llm.generate(**entrada,max_new_tokens=135,do_sample=False,pad_token_id=tok.eos_token_id)
    return tok.decode(out[0,entrada.input_ids.shape[1]:],skip_special_tokens=True).strip()

if __name__=='__main__':
    prompts=ler('resultados/prompts.json')
    respostas={}
    for n in ('2','3','4','11','12'):
        respostas[n]=responder(prompts[n])
        print(n,respostas[n],flush=True)
        salvar('resultados/respostas.json',respostas)

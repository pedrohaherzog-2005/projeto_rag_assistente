from gerar import carregar,ler,salvar
import torch
@torch.inference_mode()
def revisar(p):
    tok,m=carregar()
    instr,dados=p.split('Evidências em JSON\n',1)
    msgs=[dict(role='system',content=instr+' Use o formato "Resposta [ID]". Leia o primeiro trecho com atenção.'),
          dict(role='user',content='Evidências em JSON\n'+dados)]
    a=tok.apply_chat_template(msgs,tokenize=True,add_generation_prompt=True,enable_thinking=False,return_tensors='pt',return_dict=True)
    y=m.generate(**a,max_new_tokens=110,do_sample=False,pad_token_id=tok.eos_token_id)
    return tok.decode(y[0,a.input_ids.shape[1]:],skip_special_tokens=True).strip()
if __name__=='__main__':
    prompts=ler('resultados/prompts.json')
    saida={}
    for i in ['2','3','4','11','12']:
        saida[i]=revisar(prompts[i])
        salvar('resultados/reteste.json',saida)

from busca import buscar,checar,prompt
from base import conectar,codificar
from coleta import ler,salvar
from statistics import mean,median
from time import perf_counter_ns
from pathlib import Path
import csv

def tabela(nome,linhas):
    with open('resultados/'+nome+'.csv','w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=linhas[0],delimiter=';')
        w.writeheader()
        w.writerows(linhas)

def medir(fn):
    fn()
    tempos=[]
    for _ in range(10):
        ini=perf_counter_ns()
        r=fn()
        tempos.append((perf_counter_ns()-ini)/1e6)
    return r,tempos

def ids(r):
    return [x['id'] for x in r]

def executar(db):
    Path('resultados').mkdir(exist_ok=True)
    checar(db)
    qs=ler('perguntas.json')
    assert len(qs)==12 and sum(bool(q['esperados']) for q in qs)==10
    vet=codificar([q['pergunta'] for q in qs],'query')
    db.execute('DROP INDEX IF EXISTS tutorial_cos_hnsw')
    db.execute('ANALYZE tutorial_e5')
    linhas=[]; pares=[]; prompts={}; planos={}; brutos={}
    for q,v in zip(qs,vet):
        p=q['pergunta']; n=q['q']; alvo=q['esperados']
        planos[n]={'antes':buscar(db,p,5,v,plano=True)}
        for metodo,vec in [('lexical',None),('vetorial',v)]:
            for k in [3,5]:
                r,ts=medir(lambda:buscar(db,p,k,vec))
                brutos[f'{n}-{metodo}-{k}']=ts
                hit=[int(i in alvo) for i in ids(r)]
                pos=hit.index(1)+1 if any(hit) else None
                linhas.append(dict(**q,metodo=metodo,k=k,retorno=ids(r),relevancia=hit if alvo else None,
                    distancias=[round(x['distancia'],6) for x in r] if vec is not None else None,
                    recall=sum(hit)/len(alvo) if alvo else None,posicao=pos,
                    rr=(1/pos if pos else 0) if alvo else None,ms=median(ts)))
                if vec is not None and k==3:prompts[n]=prompt(p,r)
    db.execute('CREATE INDEX tutorial_cos_hnsw ON tutorial_e5 USING hnsw(embedding vector_cosine_ops)')
    for q,v in zip(qs,vet):
        n=q['q']; p=q['pergunta']
        plano=buscar(db,p,5,v,plano=True)
        planos[n]['depois']=plano
        r,ts=medir(lambda:buscar(db,p,5,v))
        brutos[f'{n}-depois']=ts
        antes=linhas[n*4-1]
        pares.append(dict(q=n,exato=antes['retorno'],depois=ids(r),sobreposicao=len(set(ids(r))&set(antes['retorno']))/5,
                          antes_ms=antes['ms'],depois_ms=median(ts),indice='tutorial_cos_hnsw' in plano))
    medias=[]
    for m in ('lexical','vetorial'):
        for k in (3,5):
            g=[l for l in linhas if l['esperados'] and l['metodo']==m and l['k']==k]
            medias.append(dict(metodo=m,k=k,recall=mean(x['recall'] for x in g),MRR=mean(x['rr'] for x in g),ms=median(x['ms'] for x in g)))
    for nome,d in [('perguntas',linhas),('hnsw',pares),('medias',medias)]:
        tabela(nome,d)
    for nome,d in [('planos',planos),('prompts',prompts),('tempos',brutos),('ranking',linhas)]:
        salvar('resultados/'+nome+'.json',d)
    print(medias)
if __name__=='__main__':
    with conectar() as db:executar(db)

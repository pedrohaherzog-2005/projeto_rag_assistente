"""Medição suplementar, com preferência explícita por índice nesta sessão."""
from experimento import medir,ids,tabela,ler,salvar,codificar,conectar,buscar,checar
qs=ler('perguntas.json')
vet=codificar([q['pergunta'] for q in qs],'query')
linhas=[]; planos={}
with conectar() as db:
    checar(db)
    assert db.execute("SELECT to_regclass('tutorial_cos_hnsw')").fetchone()[0]
    for vec in (None,vet[2]):
        r=buscar(db,qs[2]['pergunta'],3,vec,9,'Geradores')
        assert ids(r)==['9.17.1']
    db.execute('SET enable_seqscan=off')
    for q,v in zip(qs,vet):
        n=q['q']; p=q['pergunta']
        db.execute('SET enable_indexscan=off')
        exato=buscar(db,p,5,v)
        db.execute('SET enable_indexscan=on')
        plano=buscar(db,p,5,v,plano=True)
        r,ts=medir(lambda:buscar(db,p,5,v))
        planos[n]=dict(plano=plano,tempos=ts)
        from statistics import median
        linhas.append(dict(q=n,exato=ids(exato),aproximado=ids(r),indice='tutorial_cos_hnsw' in plano,
                           fracao=len(set(ids(exato))&set(ids(r)))/5,ms=median(ts)))
    tabela('diagnostico',linhas)
    salvar('resultados/forcado.json',planos)

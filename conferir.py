from coleta import ler,hashtexto
from validacao import verificar
from statistics import mean
from pathlib import Path
from busca import termos
docs=ler('chunks.json')
assert len(docs)==len({d['sha256'] for d in docs})==len({d['id'] for d in docs})>=100
assert all(0<d['tokens']<=320 and hashtexto(d['conteudo'])==d['sha256'] for d in docs)
assert termos('Função, função!')=={'funcao'}
assert 'não validada' in verificar('texto [99.9.1]',docs)
assert 'presentes' in verificar('texto ['+docs[0]['id']+']',docs)
assert Path('resultados/antes.txt').read_bytes()==Path('resultados/depois.txt').read_bytes()
dados=ler('resultados/ranking.json')
assert len(dados)==48
for d in dados:
    assert len(d['retorno'])==d['k']
    if d['distancias']:assert d['distancias']==sorted(d['distancias'])
    if not d['esperados']:
        assert d['rr']==d['recall']==None
        continue
    hits=[i+1 for i,x in enumerate(d['retorno']) if x in d['esperados']]
    assert d['rr']==(1/min(hits) if hits else 0)
    assert d['recall']==len(hits)/len(d['esperados'])
for m in ('lexical','vetorial'):
    for k in (3,5):
        g=[d for d in dados if d['metodo']==m and d['k']==k and d['esperados']]
        assert len(g)==10
        print(m,k,mean(x['recall'] for x in g),mean(x['rr'] for x in g))
print('Verificações concluídas.')

"""Revisão dos rótulos sem consultar os rankings."""
from coleta import ler,salvar
dados={d['id']:d for d in ler('chunks.json')}
perguntas=ler('perguntas.json')
for d in dados.values():
    print(d['id'],d['secao'])
for q in perguntas:
    print(q['pergunta'],q['justificativa'])
    for i in q['esperados']:
        print(i,dados[i]['conteudo'])
    while True:
        s=input('Enter confirma. Digite ?ID para ler outro trecho ou IDs separados por espaço para corrigir. ').strip()
        if s.startswith('?'):
            print(dados.get(s[1:],{}).get('conteudo','ID inexistente'))
            continue
        if not s:break
        if q['categoria']!='fora' and set(s.split())<=dados.keys():
            q['esperados']=list(dict.fromkeys(s.split()))
            q['justificativa']=input('Justifique a alteração. ')
            break
salvar('perguntas_revisadas.json',perguntas)

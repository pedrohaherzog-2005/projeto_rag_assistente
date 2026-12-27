import os, json, hashlib, sys, re
from datetime import date
from pathlib import Path
import requests
from bs4 import BeautifulSoup
from transformers import AutoTokenizer

MODELO='intfloat/multilingual-e5-small'
REV='614241f622f53c4eeff9890bdc4f31cfecc418b3'
BASE='https://docs.python.org/pt-br/3.12/'
DOCS='introduction controlflow datastructures modules inputoutput errors classes'.split()

def salvar(nome,dados):
    Path(nome).write_text(json.dumps(dados,ensure_ascii=False,indent=2),encoding='utf8')

def ler(nome):
    return json.loads(Path(nome).read_text(encoding='utf8'))

def hashtexto(t):
    return hashlib.sha256(t.encode()).hexdigest()

def janelas(t,tok):
    # Fatiar o original pelos offsets preserva quebras e espaços de código.
    off=tok(t,add_special_tokens=False,return_offsets_mapping=True,verbose=False)['offset_mapping']
    a=0
    while a<len(off):
        b=min(a+320,len(off))
        while True:
            trecho=t[off[a][0] if a else 0:off[b-1][1]]
            n=len(tok.encode(trecho,add_special_tokens=False))
            if n<=320: break
            b-=1
        yield trecho,n
        if b==len(off):break
        a=b-40

def obter(nome,url):
    arq=Path('raw',nome+'.html')
    if '--cache' not in sys.argv:
        r=requests.get(url,timeout=60)
        r.raise_for_status()
        arq.write_bytes(r.content)
    return BeautifulSoup(arq.read_text(encoding='utf8'),'html.parser')

def coletar():
    Path('raw').mkdir(exist_ok=True)
    tok=AutoTokenizer.from_pretrained(os.getenv('E5',MODELO),revision=REV)
    data=str(date.today()) if '--cache' not in sys.argv else ler('manifesto.json')['data']
    lic=obter('license',BASE+'license.html')
    Path('LICENCA-PYTHON.txt').write_text(lic.select_one('[role=main]').get_text(),encoding='utf8')
    textos=[]; chunks=[]; fontes=[]; vistos=set()
    for cap,doc in enumerate(DOCS,3):
        url=BASE+'tutorial/'+doc+'.html'
        html=obter(doc,url)
        versao=html.title.text.split()[-1]
        assert versao.startswith('3.12.')
        main=html.select_one('[role=main]')
        for tag in main.select('.headerlink,script,style,nav,.toctree-wrapper,.copybtn'):tag.decompose()
        meta=dict(cap=cap,documento=doc,titulo=main.h1.get_text().strip(),url=url,versao=versao,data=data)
        inicio=len(chunks)
        for i,s in enumerate(main.select('section'),1):
            h=s.find(re.compile('^h[1-6]$'),recursive=False)
            if not h:continue
            sec=h.get_text().strip()
            corpo='\n\n'.join(e.get_text().strip('\n') for e in s.find_all(recursive=False)
                                if e.name not in ('section','span') and e!=h and e.get_text().strip())
            if not corpo.strip():continue
            item={**meta,'secao':sec,'url':url+'#'+s['id']}
            textos.append(dict(**item,texto=corpo))
            for parte,(t,n) in enumerate(janelas(sec+'\n'+corpo,tok),1):
                digest=hashtexto(t)
                if digest in vistos:continue
                vistos.add(digest)
                chunks.append(dict(**item,id=f'{cap}.{i:02}.{parte}',parte=parte,conteudo=t,sha256=digest,tokens=n))
        fontes.append(dict(**meta,chunks=len(chunks)-inicio))
    assert len(chunks)>=100
    salvar('secoes.json',textos)
    salvar('chunks.json',chunks)
    salvar('manifesto.json',dict(data=data,modelo=MODELO,revisao=REV,dimensoes=384,
        limite=320,sobreposicao=40,licenca=BASE+'license.html',termos='PSF License Version 2. Exemplos e receitas também sob 0BSD. Textos segmentados para recuperação.',fontes=fontes))
    print(len(chunks))
if __name__=='__main__':coletar()

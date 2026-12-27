r"""Execute na pasta do projeto: .\.venv\Scripts\python.exe .\demo\demo_8min.py
Use --ensaio para apresentar evidências salvas sem banco, ou --llm para gerar
também a resposta externa em CPU com Qwen previamente baixado. Ctrl+C encerra.
"""
import argparse, csv, getpass, json, os, secrets, sys, webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from statistics import median

# Localiza os módulos e dados independentemente da pasta aberta no terminal.
PASTA = Path(__file__).resolve().parent
RAIZ = next((p for p in (PASTA, PASTA.parent)
             if all((p / f).is_file() for f in ("base.py","busca.py","chunks.json"))), None)
if RAIZ is None:
    sys.exit("Extraia a pasta demo na raiz do projeto, ao lado de base.py e busca.py.")
sys.path.insert(0, str(RAIZ))
os.chdir(RAIZ)

def ler(f):
    return json.loads(Path(f).read_text(encoding='utf-8-sig'))

def planilha(f):
    with open('resultados/'+f+'.csv',encoding='utf-8-sig',newline='') as arq:
        return list(csv.DictReader(arq,delimiter=';'))

def preparar():
    global docs, questoes, ranking, dados
    docs={x['id']:x for x in ler('chunks.json')}
    questoes={x['q']:x for x in ler('perguntas.json')}
    ranking=ler('resultados/ranking.json')
    h=planilha('hnsw')
    d=planilha('diagnostico')
    a,b=[Path('resultados/'+f+'.txt').read_bytes() for f in ('antes','depois')]
    m=ler('manifesto.json')
    dados=dict(ensaio=args.ensaio,llm=args.llm,total=len(docs),doc=docs['5.11.1'],
        capitulos=m['fontes'],modelo=m['modelo'],limite=m['limite'],sobre=m['sobreposicao'],
        iguais=bool(a.strip() and a==b),medias=planilha('medias'),
        uso=sum(x['indice']=='True' for x in h),n=len(h),
        antes=median(float(x['antes_ms']) for x in h),depois=median(float(x['depois_ms']) for x in h),
        forcado=sum(x['indice']=='True' for x in d),nd=len(d),
        externo=questoes[11]['pergunta'],salvas=ler('resultados/respostas.json'),
        sugestao=questoes[8]['pergunta'] if args.ensaio else 'Como obter a posição e o valor de cada elemento com enumerate em uma sequência?')
    if args.ensaio:return
    for k,v in dict(PGHOST='127.0.0.1',PGPORT='55432',PGUSER='aluno',PGDATABASE='tutorial',PGCONNECT_TIMEOUT='5',
                    OMP_NUM_THREADS='4',HF_HUB_OFFLINE='1').items():
        os.environ.setdefault(k,v)
    if not os.getenv('PGPASSWORD'):
        os.environ['PGPASSWORD']=getpass.getpass('Senha do banco local do projeto: ')
    global db,busca,base
    import busca,base
    db=base.psycopg.connect(autocommit=True,prepare_threshold=None)
    base.register_vector(db)
    busca.checar(db)
    if dict(db.execute('SELECT id,sha256 FROM tutorial_e5').fetchall())!={i:x['sha256'] for i,x in docs.items()}:
        raise ValueError('O banco e chunks.json diferem. Confira a ingestão do README.')
    print('Preparando o E5 antes de iniciar o relógio...',flush=True)
    base.codificar(['Python'],'query')
    if args.llm:
        from gerar import carregar
        carregar()

def linha(i,**extra):
    x=docs[i]
    return dict(id=i,texto=x['conteudo'],sec=x['secao'],url=x['url'],**extra)

def arquivo(n,m):
    r=next(x for x in ranking if x['q']==n and x['metodo']==m and x['k']==3)
    return [linha(i,distancia=r['distancias'][j] if r['distancias'] else None) for j,i in enumerate(r['retorno'])]

def operacao(op,q):
    if op=='ingestao':
        x=dados['doc']
        if args.ensaio:return dict(dim=ler('manifesto.json')['dimensoes'],id=x['id'])
        if base.hashtexto(x['conteudo'])!=x['sha256']:raise ValueError('Hash divergente')
        v=base.codificar([x['conteudo']],'passage')[0]
        with db.transaction():
            db.execute('CREATE TEMP TABLE amostra_rag (LIKE tutorial_e5) ON COMMIT DROP')
            db.execute('INSERT INTO amostra_rag (id,cap,secao,meta,conteudo,sha256,embedding) VALUES (%s,%s,%s,%s,%s,%s,%s)',
              (x['id'],x['cap'],x['secao'],base.Jsonb({k:v for k,v in x.items() if k!='conteudo'}),x['conteudo'],x['sha256'],v))
            i,n=db.execute('SELECT id,vector_dims(embedding) FROM pg_temp.amostra_rag').fetchone()
            return dict(id=i,dim=n)
    if op=='busca':
        if args.ensaio:return dict(lex=arquivo(8,'lexical'),vet=arquivo(8,'vetorial'))
        if not q or len(q)>300:raise ValueError('Digite uma pergunta com até 300 caracteres.')
        if q.casefold() in [x['pergunta'].casefold() for x in questoes.values()]:
            raise ValueError('Essa pergunta está no teste. Escolha outra para a demonstração.')
        v=base.codificar([q],'query')[0]
        return dict(lex=busca.buscar(db,q,3),vet=busca.buscar(db,q,3,v))
    if op=='filtro':
        p='Como criar um gerador com yield?'
        if args.ensaio:return dict(itens=[linha(i) for i,x in docs.items() if x['cap']==9 and 'geradores' in x['secao'].lower()][:5])
        return dict(itens=busca.buscar(db,p,5,base.codificar([p],'query')[0],9,'Geradores'))
    if op=='fora':
        p=dados['externo']
        if args.ensaio:
            itens=arquivo(11,'vetorial')
            msg=ler('resultados/prompts.json')['11']
        else:
            itens=busca.buscar(db,p,3,base.codificar([p],'query')[0])
            msg=busca.prompt(p,itens)
        if args.llm:
            from gerar import responder
            resposta=responder(msg)
        else:resposta=dados['salvas']['11']
        return dict(ids=[x['id'] for x in itens],msg=msg,resposta=resposta)
    raise ValueError('Etapa desconhecida')

class Servidor(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def enviar(self,s,t):
        b=s.encode('utf8')
        self.send_response(200)
        self.send_header('Content-Type',t+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Length',str(len(b)))
        self.end_headers()
        self.wfile.write(b)
    def do_GET(self):
        if self.path!=rota:return self.send_error(404)
        self.enviar(PAGINA.replace('__DADOS__',json.dumps(dados,ensure_ascii=False).replace('<',r'\u003c')),'text/html')
    def do_POST(self):
        if self.path!=rota or self.headers.get('Origin')!=origem:return self.send_error(403)
        n=int(self.headers.get('Content-Length','0'))
        if not 0<n<=4096:return self.send_error(400)
        try:
            obj=json.loads(self.rfile.read(n))
            saida=operacao(obj['op'],obj.get('q','').strip())
        except Exception as e:
            print(type(e).__name__,str(e)[:350])
            saida={'erro':str(e) if isinstance(e,ValueError) else 'Falha na execução. Consulte o PowerShell e tente novamente.'}
        self.enviar(json.dumps(saida),'application/json')

PAGINA=r"""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>RAG • Python 3.12</title><style>
*{box-sizing:border-box}body{margin:0;background:#f5f5ee;color:#142f33;font:clamp(16px,1.37vw,22px)/1.45 system-ui,sans-serif}
main{width:min(1150px,92vw);margin:auto;padding:3vh 0 2vh}header,footer,.row{display:flex;align-items:center;gap:12px;flex-wrap:wrap;justify-content:space-between}
small,label,code,.tag{font:600 .78em/1.5 Consolas,monospace;color:#136d62;letter-spacing:.045em}
header b{font-size:.95em}.clock{font:600 1.15em monospace}#track{display:flex;gap:5px;margin:2.5vh 0 4vh}#track div{height:6px;flex:1;border-radius:5px;background:#d6dfd9;overflow:hidden}#track i{display:block;height:100%;background:#00816c}
h1{font-size:clamp(31px,3.6vw,58px);letter-spacing:-.048em;line-height:1.07;margin:12px 0 22px}h2{font-size:1.14em;margin:0 0 9px}
p{margin:12px 0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(290px,100%),1fr));gap:16px;margin:18px 0}
article,.note,pre{border:1px solid #d4dfd7;border-radius:16px;padding:1.05em;background:white;overflow-wrap:anywhere}
.dark,pre{background:#123b40;color:white}.dark small{color:#a2e9cd}strong{display:block;font-size:2.3em;letter-spacing:-.04em;line-height:1.25}
button,input{font:inherit;border:1px solid #bfcfca;border-radius:9px;padding:.5em .85em;color:inherit;background:#fff}button{cursor:pointer;font-size:.87em;font-weight:600}button:hover{outline:2px solid #73c5ad}button:disabled{opacity:.45;cursor:default}.primary{background:#08695d;color:white;border-color:#08695d}
input{flex:1;min-width:0;font-size:.92em}.note{background:#e0efe7;border:0;margin:20px 0;font-size:.93em}
footer{border-top:1px solid #c6d4cf;padding-top:15px;margin-top:22px;font-size:.94em}
#body{min-height:46vh}a{color:#066a62;font-weight:600}details{margin:8px 0;font-size:.88em}summary{cursor:pointer}pre{white-space:pre-wrap;max-height:30vh;overflow:auto;font-size:.9em}
table{width:100%;border-collapse:collapse;font-size:.94em}td,th{text-align:left;border-bottom:1px solid #d9e4dd;padding:.47em}th{color:#12685b}#mode{background:#d9ece2;border-radius:20px;padding:5px 12px}
#stage{color:#a54c1e}.warn{color:#a13421}#talk{max-width:95ch}#slide{scroll-margin-top:1em}
@media(max-width:760px){#body{min-height:0}.row input{flex-basis:100%}main{padding:12px 0}#track{margin:12px 0}}
@media(min-width:761px){body{font-size:clamp(15px,min(1.36vw,2.18vh),22px)}#body{min-height:40vh}#track{margin:2vh 0}h1{font-size:clamp(30px,min(3.55vw,5.5vh),56px);margin:8px 0 14px}footer{margin-top:10px;padding:10px 0;position:sticky;bottom:0;background:#f5f5ee}.note{margin:12px 0}pre,article,.note{padding:.85em}main{padding:2vh 0}.grid{margin:12px 0}#talk{max-width:none}}
</style><main>
<header><b>PYTHON 3.12　/　ASSISTENTE RAG</b><small id="mode"></small><span class="clock" id="clock">00:00 / 07:45</span></header>
<div id="track"></div><div id="slide"><small id="stage"></small><h1 id="title"></h1><div id="body"></div></div>
<div id="talk" class="note"></div>
<footer><div class="row"><button id="prev">← Voltar</button><button id="next">Avançar →</button></div>
<button id="hint">Ocultar fala</button><button id="full">Tela cheia</button><button class="primary" id="play">Iniciar</button></footer>
</main><script>
const D=__DADOS__, $=id=>document.getElementById(id), esc=x=>String(x).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const time=t=>[Math.floor(t/60),Math.floor(t%60)].map(x=>String(x).padStart(2,'0')).join(':')
const starts=[0,40,100,160,225,285,350,415,465]
const titles=['Como encontrar uma resposta no tutorial?','Do texto ao vetor','Uma pergunta fora do teste','Qual trecho responde melhor?','Restringir a busca por seção','Quando falta evidência','O que os testes mostraram?','Como decidir se a resposta é confiável?']
const fala=[
'Eu sou Pedro Henrique Alvarenga Herzog. Imagine alguém que sabe o que quer programar, mas desconhece o nome da função. Meu assistente procura trechos do tutorial em português e mostra a origem da informação. Vou demonstrar como a pergunta chega até a evidência e como conferir a resposta.',
'Na coleta, removi menus e preservei seções, exemplos e URLs. O tokenizer do E5 delimita os trechos. Nos textos maiores, a janela seguinte repete 40 tokens para preservar contexto. Cada trecho possui um ID e um hash. A amostra ilustra a ingestão. A base principal já estava carregada antes da apresentação.',
'Escolhi uma pergunta que não faz parte das doze usadas na avaliação. A busca lexical normaliza o texto e conta termos distintos em comum. A vetorial usa o mesmo modelo dos documentos, com o prefixo query. Posso abrir cada resultado para comparar os trechos. Se eu editar a pergunta, o relógio pausa até eu clicar em Retomar.',
'Observe a primeira posição de cada lista e o conteúdo do trecho. A distância de cosseno menor indica maior proximidade. A similaridade é um menos a distância. Não é uma probabilidade de acerto. Antes de aceitar uma resposta, preciso conferir se o texto realmente explica a operação solicitada.',
'Agora restrinjo a consulta ao capítulo 9, na seção Geradores, e aumento o limite para cinco. O limite é um máximo. A seção pode ter menos resultados. Aqui, yield entrega um valor e a próxima chamada de next retoma a execução do ponto em que o gerador parou.',
'Kubernetes está fora do tutorial. A busca por proximidade ainda devolve trechos, mesmo quando nenhum explica a configuração pedida. O prompt trata esses textos como dados e pede uma citação por afirmação ou uma recusa. Vou conferir se a saída respeitou essa regra.',
'Preparei quatro perguntas diretas, quatro paráfrases, duas de contexto e duas externas. Só as dez cobertas entram nas médias. Recall mede a fração das evidências encontradas e MRR valoriza a primeira posição relevante. Com cinco resultados, a vetorial recuperou mais evidências, mas a lexical teve MRR maior. Os tempos excluem a codificação da pergunta.',
'O exemplo do laço mostra por que eu confiro as fontes. Mesmo quando o texto explica a regra, o modelo pode omitir a referência. O sistema também pode recusar uma pergunta válida. Minha próxima avaliação compararia modelos com os mesmos trechos e mediria quantas afirmações recebem citações corretas. Obrigado.'
]
const card=(a,b,c='',dark=false)=>'<article class="'+(dark?'dark':'')+'"><small>'+a+'</small><strong>'+b+'</strong>'+c+'</article>'
const fmt=(v,n=3)=>Number(v).toFixed(n).replace('.',',')
let pos=0,t=0,base=0,run=false,epoch=0,q=D.sugestao,last='',res=null,serial=0
$('mode').textContent=D.ensaio?'ENSAIO • ARQUIVOS LOCAIS':'CONSULTAS AO VIVO • PGVECTOR'
$('track').innerHTML=titles.map(()=>'<div><i></i></div>').join('')
function tick(){
 if(run)t=Math.min(465,base+(performance.now()-epoch)/1000)
 if(t>=465){run=false;$('play').textContent='Reiniciar';$('stage').textContent='Demonstração encerrada • 15 s de margem'}
 else if(t>=starts[pos+1]){while(pos<7&&t>=starts[pos+1])pos++;render()}
 $('clock').textContent=time(t)+' / 07:45'
 document.querySelectorAll('#track i').forEach((a,i)=>a.style.width=Math.max(0,Math.min(100,100*(t-starts[i])/(starts[i+1]-starts[i])))+'%')
}
function jump(i){
 if(i<0||i>7)return
 pos=i;t=base=starts[i];epoch=performance.now();render();tick();$('play').textContent=run?'Pausar':'Continuar'
}
$('play').onclick=()=>{if(t>=465)jump(0);base=t;epoch=performance.now();run=!run;$('play').textContent=run?'Pausar':'Continuar'}
$('prev').onclick=()=>jump(pos-1);$('next').onclick=()=>jump(pos+1)
$('hint').onclick=()=>{$('talk').hidden=!$('talk').hidden;$('hint').textContent=$('talk').hidden?'Mostrar fala':'Ocultar fala'}
$('full').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen()
document.onkeydown=e=>{if(['INPUT','BUTTON','SUMMARY'].includes(e.target.tagName))return;if(e.key=='ArrowRight')jump(pos+1);if(e.key=='ArrowLeft')jump(pos-1);if(e.key==' '){e.preventDefault();$('play').click()}}
async function api(op,query=''){
 let r=await fetch(location.pathname,{method:'POST',body:JSON.stringify({op,q:query})})
 if(!r.ok)throw Error('Servidor local indisponível')
 let o=await r.json();if(o.erro)throw Error(o.erro);return o
}
function trecho(x){
 const text=x.texto.replace(/\s+/g,' ')
 const achar=text.indexOf('Ao iterar sobre sequências')
 if(achar>=0 && /enumerate|posição/i.test(q))return text.slice(achar,achar+195)
 return text.slice(0,270)
}
function fonte(x){return '<a target="_blank" rel="noreferrer" href="'+esc(x.url)+'">['+esc(x.id)+'] Abrir fonte ↗</a>'}
function lista(a,titulo){
 return '<article><h2>'+titulo+'</h2>'+a.map((x,i)=>'<details><summary>'+ (i+1)+'. <b>'+esc(x.id)+'</b>　'+(x.distancia!=null?'d = '+fmt(x.distancia)+' · sim = '+fmt(1-x.distancia):x.comuns!=null?x.comuns+' termos':'ver trecho')+'</summary><pre>'+esc(x.texto)+'</pre>'+fonte(x)+'</details>').join('')+'</article>'
}
function falha(e){return '<p class="warn">'+esc(e.message)+'</p><button onclick="render()">Tentar novamente</button>'}
async function consultar(){
 let campo=$('q'), alvo=$('lista'), id=++serial
 const nova=campo.value.trim()
 alvo.textContent='Comparando os dois métodos…'
 try{const x=await api('busca',nova);if(serial!=id)return
 res=x;last=q=nova;alvo.innerHTML='<div class="grid">'+lista(x.lex,'Lexical · top 3')+lista(x.vet,'Vetorial · top 3')+'</div><small>Clique em um ID para ler seu conteúdo.</small>'
 }catch(e){if(id==serial)alvo.innerHTML=falha(e)}
}
async function render(){
 let id=++serial,i=pos,el=$('body');window.scrollTo(0,0)
 $('title').textContent=D.ensaio&&i===2?'Reprodução da pergunta 8':titles[i]
 $('talk').textContent=(D.ensaio&&i===2?'Este ensaio reproduz a pergunta 8 dos testes. Na apresentação ao vivo, posso digitar uma pergunta inédita. ': '')+(D.ensaio&&i===2?fala[i].slice(fala[i].indexOf('A busca lexical')):fala[i])
 $('stage').textContent='0'+(i+1)+' / 08　　'+time(starts[i])+' – '+time(starts[i+1])
 $('prev').disabled=!i;$('next').disabled=i===7
 el.textContent='Preparando a etapa…'
 try{
 if(i===0)el.innerHTML='<p>Pedro Henrique Alvarenga Herzog　·　Inteligência Artificial Aplicada</p><div class="grid">'+card('BASE OFICIAL',D.capitulos.length+' capítulos','Tutorial em português')+card('RECUPERAÇÃO',D.total+' trechos','Com ID, seção e URL',true)+card('AVALIAÇÃO','12 perguntas','10 cobertas e 2 externas')+'</div><p>Documentos → vetores → busca → evidências → resposta com fontes</p><small>Pressione Iniciar para avançar automaticamente. As setas mudam a etapa e reposicionam o relógio.</small>'
 if(i===1){
 let x=await api('ingestao');if(id!=serial)return
 el.innerHTML='<p>'+esc(D.modelo)+'　·　até '+D.limite+' tokens　·　sobreposição de '+D.sobre+'</p><div class="grid">'+card('AMOSTRA · '+esc(x.id),D.doc.tokens+' tokens',fonte(D.doc))+card('PASSAGE → VETOR',x.dim+' dimensões',D.ensaio?'Configuração do manifesto':'Inserção temporária confirmada',true)+'</div><article>'+D.capitulos.map(c=>'Cap. '+c.cap+' <b>'+c.chunks+'</b>').join('　')+'<p>Registros salvos antes e depois do reinício <b>'+(D.iguais?'· idênticos':'· verificar arquivos')+'</b></p><small>SHA-256　'+esc(D.doc.sha256.slice(0,32))+'…</small></article>'
 }
 if(i===2){
 el.innerHTML='<form id="form" class="row"><input aria-label="Pergunta" maxlength="300" id="q" value="'+esc(q)+'" '+(D.ensaio?'readonly':'')+'><button class="primary">Consultar</button></form><div id="lista"></div>'
 $('form').onsubmit=e=>{e.preventDefault();consultar()};$('q').oninput=()=>{if(run)$('play').click();$('play').textContent='Retomar após consulta'};await consultar()
 }
 if(i===3){
 if(!res||last!=q){let x=await api('busca',q);if(id!=serial)return;res=x;last=q}
 el.innerHTML='<p>'+esc(q)+'</p><div class="grid">'+[res.lex[0],res.vet[0]].map((x,j)=>'<article><small>'+(j?'VETORIAL　·　SIM '+fmt(1-x.distancia):'LEXICAL')+'</small><p>'+esc(trecho(x))+'…</p>'+fonte(x)+'</article>').join('')+'</div><b>'+(res.lex[0].id===res.vet[0].id?'Os dois métodos escolheram o mesmo primeiro trecho.':'Os primeiros resultados são diferentes. Confira qual sustenta a resposta.')+'</b>'
 }
 if(i===4){
 let x=await api('filtro');if(id!=serial)return
 el.innerHTML='<p>Como criar um gerador com yield?</p><small>CAPÍTULO 9　/　GERADORES　/　LIMITE 5　/　'+x.itens.length+' RESULTADO(S)</small><div class="grid">'+x.itens.map(r=>'<article>'+fonte(r)+'<p>'+esc(r.texto.slice(0,325))+'…</p></article>').join('')+'</div><pre>def contar():\n    yield 1\n    yield 2</pre>'+(D.ensaio?'Filtro local em chunks.json':'Filtro executado no PostgreSQL')
 }
 if(i===5){
 el.textContent=D.llm?'Gerando a resposta com Qwen em CPU…':'Recuperando evidências…'
 let x=await api('fora');if(id!=serial)return
 el.innerHTML='<p>'+esc(D.externo)+'</p><small>IDS RECUPERADOS　'+esc(x.ids.join(' · '))+'</small><p></p><article class="dark"><small>QWEN3-0.6B　/　'+(D.llm?'GERAÇÃO AO VIVO':'RESPOSTA SALVA · Q11')+'</small><h2>'+esc(x.resposta)+'</h2></article><p>'+esc(x.msg.split('Evidências em JSON')[0])+'</p><details><summary>Ver prompt completo com IDs e URLs</summary><pre>'+esc(x.msg)+'</pre></details>'
 }
 if(i===6)el.innerHTML='<small>RESULTADOS SALVOS　/　10 PERGUNTAS COBERTAS</small><table><tr><th>Método</th><th>k</th><th>Recall</th><th>MRR</th><th>Mediana</th></tr>'+D.medias.map(x=>'<tr><td>'+esc(x.metodo)+'</td><td>'+esc(x.k)+'</td><td>'+fmt(100*x.recall,0)+'%</td><td>'+fmt(x.MRR,2)+'</td><td>'+fmt(x.ms)+' ms</td></tr>').join('')+'</table><p>HNSW no plano automático em <b>'+D.uso+' de '+D.n+'</b> consultas. Medianas do top 5 antes e depois da criação do índice, nas 12 perguntas, de '+fmt(D.antes)+' para '+fmt(D.depois)+' ms.</p><small>Diagnóstico separado com preferência pelo índice · '+D.forcado+' de '+D.nd+' planos usaram HNSW.</small>'
 if(i===7)el.innerHTML='<small>Q4　/　RESPOSTA SALVA DO MODELO</small><p></p><article class="dark"><h2>'+esc(D.salvas['4'])+'</h2></article><div class="grid"><article><h2>Conferir a evidência</h2>O trecho 4.06.1 sustenta a regra. A saída salva omitiu o ID solicitado.</article><article><h2>Medir as recusas</h2>Em Q2 e Q3, o modelo recusou perguntas com evidência disponível.</article></div><b>Encontrar um trecho relevante é o primeiro passo. Verificar a afirmação completa a avaliação.</b>'
 }catch(e){if(id==serial)el.innerHTML=falha(e)}
}
render();setInterval(tick,200)
</script></html>"""

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Demonstração local do assistente RAG')
    modo=parser.add_mutually_exclusive_group()
    modo.add_argument('--ensaio',action='store_true',help='Usar arquivos locais, sem PostgreSQL')
    modo.add_argument('--llm',action='store_true',help='Gerar Q11 ao vivo com Qwen já em cache')
    parser.add_argument('--sem-abrir',action='store_true',help='Mostrar URL sem abrir navegador')
    args=parser.parse_args()
    try:
        preparar()
        rota='/'+secrets.token_urlsafe(18)
        with HTTPServer(('127.0.0.1',0),Servidor) as http:
            origem='http://127.0.0.1:'+str(http.server_port)
            print('Abra '+origem+rota+' no navegador. Ctrl+C encerra.',flush=True)
            if not args.sem_abrir:webbrowser.open(origem+rota)
            http.serve_forever()
    except KeyboardInterrupt:
        print('Demonstração encerrada.')
    except Exception as e:
        print('Falha na preparação:',e)
        print('Confira o banco, a senha e o cache do modelo. Para ensaiar sem banco, use --ensaio.')
        sys.exit(1)
    finally:
        if 'db' in globals():db.close()

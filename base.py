from coleta import MODELO,REV,ler,hashtexto
import os, psycopg, numpy as np
from functools import lru_cache
from pathlib import Path
from psycopg.types.json import Jsonb
from pgvector.psycopg import register_vector

@lru_cache
def modelo():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(os.getenv('E5',MODELO),revision=REV,device='cpu')

def codificar(textos,prefixo):
    v=modelo().encode([prefixo+': '+t for t in textos],normalize_embeddings=True,batch_size=12)
    assert v.shape==(len(textos),384) and np.allclose(np.linalg.norm(v,axis=1),1)
    return v

def conectar():
    db=psycopg.connect(autocommit=True,prepare_threshold=None)
    db.execute(Path('banco.sql').read_text())
    register_vector(db)
    return db

def ingerir(db):
    dados=ler('chunks.json')
    m=ler('manifesto.json')
    assert (m['modelo'],m['revisao'])==(MODELO,REV)
    assert len(dados)>=100 and all(hashtexto(d['conteudo'])==d['sha256'] and d['tokens']<=320 for d in dados)
    vetores=codificar([d['conteudo'] for d in dados],'passage')
    with db.transaction():
        db.execute('DROP INDEX IF EXISTS tutorial_cos_hnsw')
        db.execute('TRUNCATE tutorial_e5')
        with db.cursor() as cur:
            for d,v in zip(dados,vetores):
                meta={**d,**{k:m[k] for k in ('modelo','revisao','limite','sobreposicao')}}
                del meta['conteudo']
                cur.execute('INSERT INTO tutorial_e5 VALUES (%s,%s,%s,%s,%s,%s,%s)',
                    (d['id'],d['cap'],d['secao'],Jsonb(meta),d['conteudo'],d['sha256'],v))
    db.execute('ANALYZE tutorial_e5')

def status(db):
    print(db.execute("SELECT version(),extversion FROM pg_extension WHERE extname='vector'").fetchone())
    print(db.execute("SELECT cap,count(*),min(vector_dims(embedding)),md5(string_agg(id||sha256||embedding::text,'' ORDER BY id)) FROM tutorial_e5 GROUP BY cap ORDER BY cap").fetchall())

if __name__=='__main__':
    import sys
    with conectar() as db:
        if sys.argv[1]=='ingerir':ingerir(db)
        status(db)

CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS tutorial_e5(
 id text PRIMARY KEY, cap integer NOT NULL, secao text NOT NULL,
 meta jsonb NOT NULL, conteudo text NOT NULL, sha256 text UNIQUE NOT NULL,
 embedding vector(384) NOT NULL
);

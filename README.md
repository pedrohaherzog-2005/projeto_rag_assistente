# Assistente do tutorial Python 3.12

Projeto de Pedro Henrique Alvarenga Herzog. A pasta contém o corpus limpo, o experimento medido, o relatório e os programas. O arquivo Git incluído permite recuperar o histórico com `git clone historico.bundle copia`. Também é possível executar a pasta extraída diretamente.

## 1. Ambiente no Windows 11

Abra o PowerShell na pasta que contém este README. Use Python 3.12 de 64 bits, Docker Desktop em execução com contêineres Linux e conexão para instalar os pacotes e baixar os modelos na primeira chamada. A inferência usa CPU no Windows, fora do Docker. Os pesos não estão no ZIP.

```powershell
py -3.12 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
$env:PGHOST = "127.0.0.1"
$env:PGPORT = "55432"
$env:PGDATABASE = "tutorial"
$env:PGUSER = "aluno"
$env:PGPASSWORD = [System.Net.NetworkCredential]::new("",(Read-Host "Senha local do banco" -AsSecureString)).Password
$env:OMP_NUM_THREADS = "4"
docker compose up -d --wait
```

Em outra sessão, repita as variáveis e use a mesma senha do volume. Em PostgreSQL existente com pgvector instalado, ajuste PGHOST, PGPORT, PGDATABASE, PGUSER e PGPASSWORD e dispense o Docker. Use uma base de estudos isolada. O usuário precisa criar a extensão e a tabela. O teste original usou PostgreSQL 16.2 e pgvector 0.6.2 via pgserver 0.1.4 em Linux. A imagem pg16 pode trazer outra revisão e outros planos.

## 2. Corpus e persistência

Use o snapshot fornecido para reproduzir as medições. A ingestão substitui somente a tabela tutorial_e5 e recria o cenário sem o índice tutorial_cos_hnsw. O diagnóstico imprime quantidade, dimensão e resumo de IDs, hashes e vetores por capítulo.

```powershell
& $py base.py ingerir | Tee-Object antes-local.txt
docker compose restart db
docker compose up -d --wait
& $py base.py status | Tee-Object depois-local.txt
Compare-Object (Get-Content antes-local.txt) (Get-Content depois-local.txt)
```

Saída vazia de Compare-Object indica igualdade. Para coletar novamente, em outra cópia execute `& $py coleta.py` antes da ingestão. O comando atualiza manifesto, licença, seções e chunks. A opção --cache relê os HTML locais de uma coleta anterior. Confira a revisão e os IDs se a documentação mudar. A variável opcional E5 aponta para uma cópia local da revisão do manifesto. QWEN aponta para uma pasta local de Qwen/Qwen3-0.6B. Deixe ambas ausentes para usar o Hub.

## 3. Revisão antes de buscar

Os rótulos em perguntas.json foram propostos por IA a partir da leitura dos trechos antes do ranking. A atividade pede revisão humana. Em uma cópia limpa, leia as perguntas e as seções em secoes.json. Confira se há outros trechos que respondem diretamente. Registre os IDs antes de consultar resultados. O script abaixo não lê rankings.

```powershell
& $py revisar.py
Copy-Item perguntas_revisadas.json perguntas.json
```

Guarde o original. Se houver mudança, refaça medições e atualize o relatório. Se o avaliador já viu o ranking, registre isso e peça revisão independente. Os arquivos em resultados representam o ensaio original e serão sobrescritos pelos scripts. Trabalhe em cópia.

## 4. Consultas e experimento

```powershell
& $py busca.py "Como combinar duas sequências com zip?" --lexical --k 5
& $py busca.py "Como combinar duas sequências com zip?" --k 3
& $py busca.py "Como criar um gerador?" --cap 9 --sec Geradores
& $py busca.py "Como configurar um firewall no roteador?" --gerar
& $py experimento.py
& $py diagnostico.py
& $py gerar.py
& $py reteste.py
```

O terminal exporta dados e prompt na tela. Acrescente --gerar para chamar o LLM. O filtro de seção aceita substring sem distinguir caixa. Pode haver menos de k resultados. O modo lexical conta termos distintos comuns, aplica casefold, decompõe acentos, retém palavras ASCII com dígitos e sublinhado e remove a lista explícita de termos frequentes em busca.py. Desempata por ID crescente. Valores zero podem preencher posições. O modo vetorial usa o operador de distância do pgvector.

experimento.py remove o índice do projeto e recria após as buscas exatas. Leia resultados/perguntas.csv no Excel com separador ponto e vírgula. Cada vetor de relevância segue a ordem dos IDs. Campos vazios significam inaplicável ou sem acerto. Os tempos em ms incluem a chamada ao banco e processamento local do ranking, excluindo a codificação da pergunta. tempos.json guarda repetições, planos.json guarda EXPLAIN e hnsw.csv mostra a escolha natural do plano. diagnostico.py testa filtros e desestimula varredura sequencial só na sessão. gerar.py e reteste.py usam os mesmos cinco prompts vetoriais de k=3 em formatos de chat distintos. Confira as respostas brutas e IDs contra chunks.json. A geração pode errar mesmo com fontes corretas.

## 5. Demonstração de até oito minutos

| Tempo | Ação |
|---|---|
| 0–1 min | Mostrar manifesto, licença, uma seção e o hash de um trecho. |
| 1–2 min | Executar a ingestão com pesos em cache e explicar prefixos, dimensão e persistência. |
| 2–4 min | Usar uma pergunta inédita do público nos dois modos. Comparar IDs e abrir a evidência pelo link. |
| 4–5 min | Aplicar --cap e --sec e mudar k. |
| 5–6 min | Mostrar a pergunta fora do domínio, o prompt e a saída. Usar a saída salva se a inferência demorar. |
| 6–7 min | Explicar Q8 e Q9, Recall e posição recíproca. |
| 7–7min45 | Mostrar planos e limites, inclusive a ausência de citação em Q4. |

Para encerrar sem remover dados, use `docker compose down` e `Remove-Item Env:PGPASSWORD`. Não publique credenciais. A entrega do repositório remoto e a apresentação ficam a cargo do grupo.

## 6. Conferência e autoria

Execute `& $py conferir.py` para recalcular as médias e checar hashes, dimensões de listas de resultados, ordem das distâncias, citações de exemplo e igualdade dos registros de persistência originais. A saída de geração é bruta. validacao.py sinaliza problemas de formato no terminal e não substitui a leitura humana. A avaliação por caso está na página 5 do relatório.

Documentação da Python Software Foundation, Copyright © 2001–2023 Python Software Foundation. A cópia foi limpa e segmentada. Consulte LICENCA-PYTHON.txt e https://docs.python.org/pt-br/3.12/license.html. O uso de ChatGPT e Qwen está declarado no relatório.

# Demonstração do assistente RAG | Python 3.12

**Pedro Henrique Alvarenga Herzog · Inteligência Artificial Aplicada**

A apresentação abre no navegador e percorre oito etapas em **7min45s**. A contagem começa quando você clica em **Iniciar**. Prepare o ambiente antes de começar a apresentação. As pausas e o tempo gasto voltando etapas podem consumir os 15 segundos de margem.

[Iniciar](#iniciar) · [Controles](#controles) · [Encerrar](#encerrar) · [Ensaiar](#ensaiar) · [Roteiro](#roteiro)

## Onde colocar os arquivos

Extraia a pasta `demo` na raiz do projeto, ao lado de `compose.yaml` e `busca.py`. Mantenha `demo/demo_8min.py` e `demo/README.md` juntos. O [README principal](../README.md), a pasta `.venv`, os dados e a pasta `resultados` continuam na raiz.

**Use o script que acompanha este README.** Ele localiza a raiz do projeto a partir da própria pasta. Se você já tinha uma cópia antiga na raiz, execute a versão de `demo` pelos comandos abaixo.

## Iniciar

### 1. Abrir o PowerShell na raiz do projeto

No Windows 11, abra a pasta do projeto no Explorador, digite `powershell` na barra de endereço e pressione **Enter**. Se o terminal já está aberto dentro de `demo`, use `Set-Location ..`.

Confira se os três caminhos existem. Cada comando deve retornar `True`.

```powershell
Test-Path .\demo\demo_8min.py
Test-Path .\.venv\Scripts\python.exe
Test-Path .\compose.yaml
```

Para o modo ao vivo, o ambiente Python deve ter as dependências instaladas, o modelo E5 deve estar disponível localmente e o banco deve conter os trechos do projeto. Se for a primeira execução, siga as seções 1 e 2 do [README principal](../README.md). **Se a ingestão já foi concluída, não a repita para iniciar a demo.**

### 2. Iniciar o banco

Abra o Docker Desktop e aguarde a inicialização. Se o banco já está em execução e a sessão do PowerShell continua configurada, vá para o passo 3.

Em uma sessão nova, use a mesma senha definida ao criar o banco. A senha digitada fica oculta. O script usa os padrões do `compose.yaml` do projeto, com banco `tutorial`, usuário `aluno` e endereço `127.0.0.1:55432`.

```powershell
$env:PGPASSWORD = [System.Net.NetworkCredential]::new("", (Read-Host "Senha do banco do projeto" -AsSecureString)).Password
docker compose up -d --wait
docker compose ps
```

Confirme que o serviço `db` está em execução e saudável (`healthy`). Mantenha o PowerShell aberto.

### 3. Abrir a apresentação

```powershell
.\.venv\Scripts\python.exe .\demo\demo_8min.py
```

Aguarde o carregamento do E5. Se o navegador não abrir, copie o endereço completo que aparece no terminal, incluindo o trecho após a porta. Ele muda a cada execução.

1. Clique em **Tela cheia** e confira se a primeira tela indica **Consultas ao vivo**.
2. Clique em **Iniciar**. As etapas avançam automaticamente.
3. Na terceira etapa, use a pergunta sugerida ou digite uma pergunta diferente das 12 usadas no experimento. Clique em **Consultar**. Se editou o texto, clique em **Retomar após consulta** para continuar a contagem.

> **Importante sobre os testes e as respostas**  
> As oito etapas foram testadas no navegador em ambiente Linux, com consultas ao PostgreSQL e pgvector. Os comandos deste guia são para o PowerShell no Windows 11. Ensaie no computador da apresentação para verificar o tempo e o ambiente local.
>
> No modo padrão, a busca lexical, a busca vetorial e o filtro são executados ao vivo. Para evitar atrasos, a resposta do Qwen à pergunta externa vem de `resultados/respostas.json` e aparece identificada como **Resposta salva · Q11**. O exemplo final de Q4, as métricas e a comparação de persistência também usam os registros salvos no projeto.
>
> A ingestão demonstrativa grava apenas um trecho em uma tabela temporária, descartada ao fim da transação. Os 208 trechos da tabela principal e o índice existente são preservados.

## Controles

| Ação | Como usar |
|---|---|
| Pausar e continuar | Use os botões ou a barra de espaço com o foco fora do campo e dos botões. |
| Avançar ou voltar | Use os botões ou as setas do teclado. O relógio vai para o início da etapa escolhida. |
| Ler evidências | Expanda um resultado pelo ID. **Abrir fonte** abre a documentação oficial em outra aba e requer internet. |
| Mostrar ou ocultar o roteiro | Use **Ocultar fala** ou **Mostrar fala**. As sugestões ficam visíveis para quem estiver vendo a tela compartilhada. |
| Sair da tela cheia | Pressione **Esc**. |
| Recomeçar | Ao fim da apresentação, clique em **Reiniciar**. |

## Encerrar

**Parar a apresentação e o servidor local**

1. Volte à janela do PowerShell que está executando o script.
2. Pressione **Ctrl+C** e aguarde o retorno do prompt `PS ...>`.
3. Feche a aba da demonstração.

Fechar somente a aba ou chegar a 07:45 deixa o servidor Python ativo. O PostgreSQL também continua em execução depois de **Ctrl+C**.

**Parar também o banco, se terminou de usar o projeto**

No mesmo PowerShell, na raiz do projeto, execute os comandos abaixo antes de limpar a senha da sessão.

```powershell
docker compose stop db
docker compose ps -a
Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
```

O serviço `db` deverá aparecer como encerrado (`Exited`). Esse procedimento preserva o volume e os dados. Para voltar a usar o banco, repita o passo 2. Evite `docker compose down -v`, pois a opção `-v` remove os volumes do projeto.

## Ensaiar

Para praticar sem Docker, PostgreSQL ou modelos carregados, use o modo de ensaio na raiz do projeto.

```powershell
.\.venv\Scripts\python.exe .\demo\demo_8min.py --ensaio
```

Esse modo reproduz a pergunta 8 e os rankings salvos, aplica o filtro nos arquivos locais e mantém o campo da pergunta bloqueado. Use o modo ao vivo para demonstrar uma pergunta inédita. Se a pasta `.venv` ainda não existe e o Python 3.12 está disponível no terminal, o ensaio também funciona com `python .\demo\demo_8min.py --ensaio`.

**Opções adicionais**

- `--sem-abrir` imprime o endereço local para você abrir manualmente no navegador.
- `--llm` gera a resposta de Q11 ao vivo com Qwen3-0.6B. Requer o modelo disponível localmente e pode demorar em CPU. Teste com antecedência. O exemplo final de Q4 continua usando a resposta salva.
- Escolha entre `--ensaio` e `--llm`. As duas opções são incompatíveis.

## Roteiro

| Tempo | O que mostrar |
|---|---|
| 00:00–00:40 | Objetivo do assistente, sete capítulos do tutorial e 208 trechos. |
| 00:40–01:40 | Ingestão temporária, hash, vetor de 384 dimensões e persistência. |
| 01:40–02:40 | Pergunta inédita e três primeiros resultados de cada método. |
| 02:40–03:45 | Comparação dos trechos, distância de cosseno e URL da fonte. |
| 03:45–04:45 | Filtro pelo capítulo 9 e pela seção Geradores, com até cinco resultados. |
| 04:45–05:50 | Pergunta sobre Kubernetes, prompt e resposta sem evidência. |
| 05:50–06:55 | Recall, MRR, latência e uso efetivo do índice HNSW. |
| 06:55–07:45 | Citação ausente, recusas indevidas e conclusão. |

## Se algo falhar

| Sintoma | O que conferir |
|---|---|
| Caminho ou módulo não encontrado | Confira os três caminhos do passo 1. Use o Python da `.venv` da raiz e a versão do script desta pasta. |
| Erro de conexão ou senha | Abra o Docker Desktop, repita o passo 2 com a senha original do volume e confira `docker compose ps`. |
| Banco e `chunks.json` divergem | Confira `.\.venv\Scripts\python.exe .\base.py status` e a base selecionada. A ingestão completa substitui os dados da tabela. |
| E5 ou Qwen indisponível | O script usa os modelos locais por padrão. Para praticar, use `--ensaio`. Para o modo ao vivo, prepare o E5 conforme o README principal. |
| O navegador não abre | Use `--sem-abrir` e copie a URL completa da execução atual. Mantenha o terminal aberto. |

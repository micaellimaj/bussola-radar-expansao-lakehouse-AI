# n8n: atualização semanal do Radar

O workflow [radar_expansao_semanal.json](radar_expansao_semanal.json) roda **toda segunda
às 06:00**. Ele compara o último período de cada API com o que já está salvo no Neon e, se
houver algo novo, roda o pipeline incremental, que atualiza bronze, silver e gold. A regra
está no [spec.md §5 e §6](../spec.md#6-automação-n8n).

```mermaid
flowchart LR
    T["Segunda 06:00"] --> P["Postgres<br/>último período salvo"]
    P --> H["HTTP<br/>IBGE /periodos (3)<br/>BCB últimos 10 dias (2)"]
    H --> C{"Tem dado novo?"}
    C -->|sim| E["Execute Command<br/>pipeline --modo incremental"]
    C -->|não| N["Nada novo"]
    E --> OK{"Saiu com 0?"}
    OK -->|sim| L["Postgres<br/>lote + top 5"]
    OK -->|não| F["Falha"]
    L --> R["Resumo"]
```

## O que você precisa

- Um dos dois jeitos de rodar o n8n. O workflow é o mesmo nos dois:
  - **Docker Desktop** rodando (a baleia verde): opção A;
  - **Windows sem Docker**, com Node 24 ou mais e o `.venv` do projeto: opção B. Serve
    para máquina sem administrador ou sem virtualização.
- O `.env` da raiz do repositório preenchido, com as duas variáveis do n8n
  (veja o [.env.example](../.env.example)):
  - `DATABASE_URL_N8N`: banco que o pipeline usa dentro do n8n. Comece com
    `${DATABASE_URL_DEV}`;
  - `N8N_ENCRYPTION_KEY`: gere uma vez e **não mude depois** de criar a credencial:
    `python -c "import secrets; print(secrets.token_hex(24))"`.

## 1. Subir o n8n

O nó *Rodar pipeline incremental* não tem caminho fixo. Ele monta o comando a partir da
variável `RADAR_COMANDO_PIPELINE`, que cada opção define do seu jeito:

| Opção | `RADAR_COMANDO_PIPELINE` | Quem define |
|---|---|---|
| A. Docker | `cd /opt/radar && /opt/venv/bin/python -m src.pipeline` | `docker-compose.yml` |
| B. Windows | `cd /d "<repositório>" && "<repositório>\.venv\Scripts\python.exe" -m src.pipeline` | `iniciar_windows.ps1` |

O nó completa com `--modo incremental --origem n8n 2>&1`. Para o n8n 2.x deixar o nó ler
a variável, as duas opções põem `N8N_BLOCK_ENV_ACCESS_IN_NODE=false`.

### Opção A: Docker

De dentro desta pasta (`n8n/`):

```bash
docker compose --env-file ../.env up -d --build
docker compose --env-file ../.env logs -f n8n
```

A primeira vez demora alguns minutos, porque instala o Python, as dependências do
`requirements.txt` e o n8n. Espere aparecer `Editor is now accessible via
http://localhost:5678`.

O repositório entra no contêiner em `/opt/radar`, somente leitura. O código **não** é
copiado para a imagem: mudou o código, o próximo disparo já usa a versão nova.

Confira que o pipeline roda lá dentro:

```bash
docker compose --env-file ../.env exec n8n /opt/venv/bin/python -m src.pipeline --help
```

### Opção B: Windows sem Docker

Uma vez, no PowerShell:

```powershell
node --version          # precisa ser 24 ou mais
npm i -g n8n            # instala só para o seu usuário, sem administrador
```

Depois, da raiz do repositório, sempre que for usar:

```powershell
.\n8n\iniciar_windows.ps1
```

O script lê o `.env`, define as mesmas variáveis do compose e sobe o n8n em
<http://localhost:5678>. Os dados do n8n ficam em `%USERPROFILE%\.n8n-radar`, separados
de qualquer outro n8n da máquina. **A janela precisa ficar aberta**: fechou, o n8n para e
o agendamento não roda.

Se o PowerShell recusar o script por política de execução, rode antes, na mesma janela,
`Set-ExecutionPolicy -Scope Process Bypass`. Isso vale só para aquela janela.

## 2. Criar a conta e a credencial

1. Abra <http://localhost:5678> e crie a conta de dono. Ela é local e fica só na sua
   máquina.
2. *Credentials* → *Add credential* → **Postgres**, com o nome
   **`Neon - Radar de Expansao`**, preenchida com os dados da string de conexão
   **direta** do Neon (host sem `-pooler`):

   | Campo | Valor |
   |---|---|
   | Host | `ep-….<regiao>.aws.neon.tech` |
   | Database | `neondb` |
   | User / Password | os da string de conexão |
   | Port | `5432` |
   | SSL | `require` |

   **A credencial precisa apontar para a mesma branch do `DATABASE_URL_N8N`.** Se o
   workflow ler a `production` e o pipeline gravar na `dev`, ele acha que sempre há
   novidade.

## 3. Importar e testar

1. Menu **⋯** → **Import from File** → `n8n/radar_expansao_semanal.json`.
2. Nos dois nós Postgres (*Ultimo periodo salvo* e *Conferir lote e top 5*), escolha a
   credencial `Neon - Radar de Expansao`.
3. **Execute Workflow.** Com a `dev` em dia, o caminho termina em *Nada novo*. Para ver o
   caminho completo, o jeito mais simples é testar numa segunda-feira de manhã: o dólar e
   a Selic da semana ainda não estão no banco.
4. Confira no Neon:

   ```sql
   select modo, origem_disparo, status, qtd_chamadas, iniciado_em
   from bronze.lote_ingestao order by iniciado_em desc limit 3;
   ```

## 4. Ligar o agendamento oficial

Só quando o squad combinar. A `production` só recebe a carga oficial (agents.md):

1. No `.env`, troque para `DATABASE_URL_N8N=${DATABASE_URL_PRODUCTION}` e reinicie o
   n8n: no Docker, `docker compose --env-file ../.env up -d`; no Windows, Ctrl+C e
   `.\n8n\iniciar_windows.ps1` de novo.
2. Troque a credencial Postgres do n8n para a branch `production`.
3. Ative o toggle **Active** do workflow.
4. Depois de uma execução bem-sucedida, salve o print em
   `docs/prints/n8n_execucao_sucesso.png`. É um entregável do desafio.
5. **Exporte de novo** o workflow (menu **⋯** → *Download*) por cima de
   `radar_expansao_semanal.json` se algo mudou na interface.

O n8n roda na máquina de quem o subiu. Se o computador estiver desligado na segunda às
06:00, a execução daquela semana não acontece. O enunciado pede o print de uma execução
bem-sucedida. Um print da execução disparada pelo agendamento mostra melhor que o
workflow roda sozinho.

## Problemas conhecidos

| Sintoma | Causa | O que fazer |
|---|---|---|
| O nó *Execute Command* não aparece | O n8n 2.x vem com ele desligado | O compose já põe `NODES_EXCLUDE=[]`. Recrie o contêiner |
| `n8n --version` falha no build com "Node.js version … is currently not supported" | O n8n subiu a versão mínima do Node (hoje, 24) | Troque `node:24` no Dockerfile pela versão pedida |
| O BCB responde 304 sem corpo | O `/ultimos/1` da Selic faz isso com o motor HTTP do Node | O workflow já usa a janela dos últimos 10 dias com as duas datas |
| *Rodar pipeline incremental* falha com "access to env vars denied" ou comando vazio | `RADAR_COMANDO_PIPELINE` não chegou ao n8n | Suba pelo compose ou pelo `iniciar_windows.ps1`, que definem a variável e `N8N_BLOCK_ENV_ACCESS_IN_NODE=false` |
| *Tem dado novo?* sempre "sim" | A credencial do n8n e o `DATABASE_URL_N8N` estão em branches diferentes | Deixe os dois na mesma branch |

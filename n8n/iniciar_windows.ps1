# Sobe o n8n do Radar de Expansao no Windows, sem Docker (Etapa 6). Guia: n8n/README.md
#
# Equivale ao docker-compose.yml: mesmas variaveis, mesmo workflow. Diferencas:
#   - o n8n vem do npm (n8n 2.x exige Node >= 24):   npm i -g n8n
#   - o pipeline roda com o .venv do proprio repositorio;
#   - os dados do n8n ficam em %USERPROFILE%\.n8n-radar (separados de outro n8n da maquina).
#
# Uso, da raiz do repositorio:   .\n8n\iniciar_windows.ps1
# A janela precisa ficar aberta: fechou, o n8n para e o agendamento nao roda.

$ErrorActionPreference = 'Stop'

$Raiz = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Raiz '.venv\Scripts\python.exe'
$ArquivoEnv = Join-Path $Raiz '.env'

if (-not (Get-Command n8n -ErrorAction SilentlyContinue)) {
    throw 'n8n nao encontrado. Instale com: npm i -g n8n'
}
if (-not (Test-Path $Python)) {
    throw "Python do projeto nao encontrado em $Python. Crie o .venv (README, 'Como rodar')."
}
if (-not (Test-Path $ArquivoEnv)) {
    throw '.env nao encontrado na raiz. Copie o .env.example e preencha.'
}

# Le o .env com o python-dotenv do projeto, que resolve ${OUTRA_VARIAVEL} como o compose.
function Read-VariavelEnv([string]$Nome) {
    $valor = & $Python -c "from dotenv import dotenv_values; import sys; print(dotenv_values(sys.argv[1]).get(sys.argv[2]) or '')" $ArquivoEnv $Nome
    if (-not $valor -or $valor.Contains('<')) {
        throw "Defina $Nome no .env (ainda vazio ou com o valor de exemplo)."
    }
    return $valor.Trim()
}

$env:N8N_ENCRYPTION_KEY = Read-VariavelEnv 'N8N_ENCRYPTION_KEY'
# Banco do pipeline dentro do n8n: o mesmo DATABASE_URL_N8N do Docker (dev para testar).
$env:DATABASE_URL = Read-VariavelEnv 'DATABASE_URL_N8N'

$env:N8N_USER_FOLDER = Join-Path $env:USERPROFILE '.n8n-radar'
$env:GENERIC_TIMEZONE = 'America/Sao_Paulo'
$env:TZ = 'America/Sao_Paulo'
$env:NODES_EXCLUDE = '[]'
$env:N8N_RUNNERS_ENABLED = 'true'
$env:N8N_BLOCK_ENV_ACCESS_IN_NODE = 'false'
$env:N8N_SECURE_COOKIE = 'false'
$env:N8N_PORT = '5678'
$env:PYTHONIOENCODING = 'utf-8'
# O no "Rodar pipeline incremental" completa com: --modo incremental --origem n8n 2>&1
$env:RADAR_COMANDO_PIPELINE = "cd /d `"$Raiz`" && `"$Python`" -m src.pipeline"

Write-Host "n8n do Radar: http://localhost:5678  (dados em $env:N8N_USER_FOLDER)"
Write-Host 'Deixe esta janela aberta. Ctrl+C desliga.'
n8n start

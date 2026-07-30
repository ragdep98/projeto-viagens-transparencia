"""
config.py
Parâmetros do projeto + leitura de credenciais do arquivo .env.
"""

import os
from dotenv import load_dotenv

load_dotenv()  # carrega variáveis do arquivo .env na raiz do projeto

# ---------------------------------------------------------------
# Credenciais do banco de dados (lidas do .env)
# ---------------------------------------------------------------
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "viagens_servico")

# ---------------------------------------------------------------
# Google Drive - arquivo .zip com os 4 CSVs
# ---------------------------------------------------------------
# Cole aqui o ID do arquivo no Google Drive (a parte do link entre
# "/d/" e "/view", por exemplo:
# https://drive.google.com/file/d/ESSE_TRECHO_AQUI/view -> DRIVE_FILE_ID
DRIVE_FILE_ID = os.getenv("DRIVE_FILE_ID", "")

# ---------------------------------------------------------------
# Diretórios e arquivos locais
# ---------------------------------------------------------------
DATA_DIR = "data"
ZIP_PATH = os.path.join(DATA_DIR, "viagens_2025_6meses.zip")

CSV_VIAGEM = "2025_Viagem.csv"
CSV_PAGAMENTO = "2025_Pagamento.csv"
CSV_PASSAGEM = "2025_Passagem.csv"
CSV_TRECHO = "2025_Trecho.csv"

# ---------------------------------------------------------------
# Parâmetros de leitura dos CSVs (conforme especificação)
# ---------------------------------------------------------------
CSV_SEP = ";"
CSV_ENCODING = "latin-1"
CHUNK_SIZE = 50_000  # linhas por bloco ao ler/inserir os CSVs

# ---------------------------------------------------------------
# Mapeamento tabela Raw -> colunas (usado pela carga em lote)
# ---------------------------------------------------------------
COLUNAS_RAW_VIAGEM = [
    "id_viagem", "num_proposta", "situacao", "viagem_urgente",
    "justificativa_urgencia", "cod_orgao_superior", "nome_orgao_superior",
    "cod_orgao_solicitante", "nome_orgao_solicitante", "cpf_viajante",
    "nome_viajante", "cargo", "funcao", "descricao_funcao",
    "data_inicio", "data_fim", "destinos", "motivo",
    "valor_diarias", "valor_passagens", "valor_devolucao", "valor_outros_gastos",
]

COLUNAS_RAW_PAGAMENTO = [
    "id_viagem", "num_proposta", "cod_orgao_superior", "nome_orgao_superior",
    "codigo_orgao_pagador", "nome_orgao_pagador", "codigo_ug_pagadora",
    "nome_ug_pagadora", "tipo_pagamento", "valor",
]

COLUNAS_RAW_PASSAGEM = [
    "id_viagem", "num_proposta", "meio_transporte",
    "pais_origem_ida", "uf_origem_ida", "cidade_origem_ida",
    "pais_destino_ida", "uf_destino_ida", "cidade_destino_ida",
    "pais_origem_volta", "uf_origem_volta", "cidade_origem_volta",
    "pais_destino_volta", "uf_destino_volta", "cidade_destino_volta",
    "valor_passagem", "taxa_servico", "data_emissao", "hora_emissao",
]

COLUNAS_RAW_TRECHO = [
    "id_viagem", "num_proposta", "sequencia_trecho",
    "origem_data", "origem_pais", "origem_uf", "origem_cidade",
    "destino_data", "destino_pais", "destino_uf", "destino_cidade",
    "meio_transporte", "numero_diarias", "missao",
]

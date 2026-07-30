"""
1_extrair.py
Fase 1 do pipeline - Extração e camada Raw.

- Baixa o .zip do Google Drive (se ainda não estiver em disco).
- Lê os 4 CSVs em blocos (chunks), sem alterar o conteúdo original.
- Carrega cada bloco nas tabelas Raw correspondentes.
- Idempotente: faz TRUNCATE nas tabelas Raw antes de carregar.
- Resiliente: try/except em cada etapa, com log do que aconteceu.
"""

import os
import zipfile

import gdown
import pandas as pd

import config
from banco import conectar, executar, inserir_em_lote


def baixar_zip():
    """Baixa o .zip do Google Drive para data/, se ainda não existir."""
    os.makedirs(config.DATA_DIR, exist_ok=True)

    if os.path.exists(config.ZIP_PATH):
        print(f"[extrair] Arquivo já existe em {config.ZIP_PATH}, pulando download.")
        return

    if not config.DRIVE_FILE_ID:
        raise ValueError(
            "DRIVE_FILE_ID não configurado no .env. "
            "Copie o ID do link de compartilhamento do Google Drive."
        )

    url = f"https://drive.google.com/uc?id={config.DRIVE_FILE_ID}"
    print(f"[extrair] Baixando zip do Google Drive...")
    try:
        gdown.download(url, config.ZIP_PATH, quiet=False)
    except Exception as e:
        raise RuntimeError(f"Falha ao baixar o arquivo do Google Drive: {e}")


def extrair_csvs():
    """Extrai os 4 CSVs do zip para a pasta data/, se ainda não extraídos."""
    csvs_esperados = [
        config.CSV_VIAGEM, config.CSV_PAGAMENTO,
        config.CSV_PASSAGEM, config.CSV_TRECHO,
    ]

    ja_extraidos = all(
        os.path.exists(os.path.join(config.DATA_DIR, nome))
        for nome in csvs_esperados
    )
    if ja_extraidos:
        print("[extrair] CSVs já extraídos, pulando descompactação.")
        return

    print("[extrair] Descompactando zip...")
    try:
        with zipfile.ZipFile(config.ZIP_PATH, "r") as z:
            z.extractall(config.DATA_DIR)
    except zipfile.BadZipFile as e:
        raise RuntimeError(f"Arquivo zip corrompido ou inválido: {e}")


def carregar_csv_em_blocos(nome_csv, tabela_raw, colunas):
    """
    Lê um CSV em blocos (chunks) e insere cada bloco na tabela Raw,
    sem alterar tipos ou conteúdo (tudo trafega como texto).
    """
    caminho = os.path.join(config.DATA_DIR, nome_csv)

    total_linhas = 0
    try:
        conexao = conectar()
    except Exception as e:
        print(f"[extrair] ERRO ao conectar no banco: {e}", flush=True)
        raise

    try:
        # TRUNCATE garante idempotência: rodar o script de novo não duplica dados
        executar(f"TRUNCATE TABLE {tabela_raw}", conexao=conexao)

        leitor = pd.read_csv(
            caminho,
            sep=config.CSV_SEP,
            encoding=config.CSV_ENCODING,
            dtype=str,               # mantém tudo como texto, fiel ao CSV original
            keep_default_na=False,   # não converte "" em NaN
            names=colunas,           # renomeia por posição (o CSV vem em português)
            header=0,                # pula a linha de cabeçalho original
            chunksize=config.CHUNK_SIZE,
        )

        for i, bloco in enumerate(leitor, start=1):
            linhas = [tuple(row) for row in bloco.itertuples(index=False, name=None)]
            inserir_em_lote(tabela_raw, colunas, linhas, conexao=conexao)
            total_linhas += len(linhas)
            print(f"[extrair] {tabela_raw}: bloco {i} carregado ({len(linhas)} linhas, total {total_linhas})", flush=True)

    except FileNotFoundError as e:
        print(f"[extrair] ERRO: arquivo não encontrado - {e}", flush=True)
        raise
    except Exception as e:
        print(f"[extrair] ERRO ao carregar {tabela_raw}: {e}", flush=True)
        raise
    finally:
        conexao.close()

    print(f"[extrair] Concluído: {total_linhas} linhas carregadas em {tabela_raw}.", flush=True)
    return total_linhas


def csvs_ja_existem():
    """Verifica se os 4 CSVs já estão presentes em data/."""
    nomes = [config.CSV_VIAGEM, config.CSV_PAGAMENTO, config.CSV_PASSAGEM, config.CSV_TRECHO]
    return all(os.path.exists(os.path.join(config.DATA_DIR, nome)) for nome in nomes)


def main():
    print("=== Fase 1 - Extração e camada Raw ===")

    if csvs_ja_existem():
        print("[extrair] CSVs já presentes em data/, pulando download/extração.")
    else:
        try:
            baixar_zip()
            extrair_csvs()
        except Exception as e:
            print(f"[extrair] Falha na etapa de download/extração: {e}")
            return

    tarefas = [
        (config.CSV_VIAGEM, "raw_viagem", config.COLUNAS_RAW_VIAGEM),
        (config.CSV_PAGAMENTO, "raw_pagamento", config.COLUNAS_RAW_PAGAMENTO),
        (config.CSV_PASSAGEM, "raw_passagem", config.COLUNAS_RAW_PASSAGEM),
        (config.CSV_TRECHO, "raw_trecho", config.COLUNAS_RAW_TRECHO),
    ]

    for nome_csv, tabela_raw, colunas in tarefas:
        try:
            carregar_csv_em_blocos(nome_csv, tabela_raw, colunas)
        except Exception as e:
            print(f"[extrair] Pulando para o próximo arquivo após erro em {nome_csv}: {e}", flush=True)
            continue

    print("=== Fase 1 concluída ===", flush=True)


if __name__ == "__main__":
    main()

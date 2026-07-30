"""
banco.py
Funções utilitárias de conexão e execução no MySQL.
"""

import pymysql
import pymysql.cursors

import config


def conectar():
    """Abre e retorna uma conexão com o banco MySQL configurado no .env."""
    return pymysql.connect(
        host=config.DB_HOST,
        port=config.DB_PORT,
        user=config.DB_USER,
        password=config.DB_PASSWORD,
        database=config.DB_NAME,
        charset="utf8mb4",
    )


def executar(query, params=None, conexao=None, commit=True):
    """
    Executa um comando SQL simples (TRUNCATE, DELETE, CREATE, etc.).
    Se `conexao` não for informada, abre e fecha uma conexão própria.
    """
    fechar_ao_final = conexao is None
    conexao = conexao or conectar()
    cursor = conexao.cursor()
    try:
        if params:
            cursor.execute(query, params)
        else:
            cursor.execute(query)
        if commit:
            conexao.commit()
    finally:
        cursor.close()
        if fechar_ao_final:
            conexao.close()


def inserir_em_lote(tabela, colunas, linhas, conexao=None):
    """
    Insere uma lista de tuplas `linhas` na `tabela`, respeitando a ordem
    das `colunas`. Usa executemany para inserir em bloco (mais rápido).

    tabela  : nome da tabela, ex. "raw_viagem"
    colunas : lista de nomes de colunas, ex. ["id_viagem", "num_proposta", ...]
    linhas  : lista de tuplas com os valores, na mesma ordem de `colunas`
    """
    if not linhas:
        return 0

    fechar_ao_final = conexao is None
    conexao = conexao or conectar()
    cursor = conexao.cursor()

    placeholders = ", ".join(["%s"] * len(colunas))
    colunas_sql = ", ".join(colunas)
    query = f"INSERT INTO {tabela} ({colunas_sql}) VALUES ({placeholders})"

    try:
        cursor.executemany(query, linhas)
        conexao.commit()
        return cursor.rowcount
    except Exception as e:
        conexao.rollback()
        raise e
    finally:
        cursor.close()
        if fechar_ao_final:
            conexao.close()

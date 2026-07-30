"""
2_transformar.py
Fase 2 do pipeline - Transformação e camada Silver.

Copia Raw -> Silver convertendo tipos (texto -> DECIMAL, texto -> DATE),
respeitando integridade referencial e calculando valor_total e duracao_dias.

As conversões rodam direto em SQL (INSERT ... SELECT), que é muito mais
rápido do que processar linha a linha em Python para volumes grandes.
"""

from banco import conectar, executar


def mostrar_warnings(conexao, limite=5):
    """Mostra os primeiros warnings do MySQL (motivo de linhas descartadas pelo IGNORE)."""
    cursor = conexao.cursor()
    cursor.execute(f"SHOW WARNINGS LIMIT {limite}")
    warnings = cursor.fetchall()
    cursor.close()
    if warnings:
        print(f"[transformar] {len(warnings)} warning(s) encontrados:", flush=True)
        for w in warnings:
            print(f"    {w}", flush=True)


def transformar_viagem(conexao):
    print("[transformar] Processando silver_viagem...", flush=True)
    query = """
        INSERT IGNORE INTO silver_viagem (
            id_viagem, num_proposta, situacao, viagem_urgente,
            cod_orgao_superior, nome_orgao_superior, nome_viajante, cargo,
            data_inicio, data_fim, destinos, motivo,
            valor_diarias, valor_passagens, valor_devolucao, valor_outros_gastos,
            valor_total, duracao_dias
        )
        SELECT
            id_viagem,
            num_proposta,
            situacao,
            viagem_urgente,
            cod_orgao_superior,
            COALESCE(NULLIF(nome_orgao_superior, ''), 'Não informado'),
            nome_viajante,
            cargo,
            STR_TO_DATE(NULLIF(data_inicio, ''), '%d/%m/%Y'),
            STR_TO_DATE(NULLIF(data_fim, ''), '%d/%m/%Y'),
            destinos,
            motivo,
            CAST(NULLIF(REPLACE(valor_diarias, ',', '.'), '') AS DECIMAL(10,2)),
            CAST(NULLIF(REPLACE(valor_passagens, ',', '.'), '') AS DECIMAL(10,2)),
            CAST(NULLIF(REPLACE(valor_devolucao, ',', '.'), '') AS DECIMAL(10,2)),
            CAST(NULLIF(REPLACE(valor_outros_gastos, ',', '.'), '') AS DECIMAL(10,2)),
            (
                COALESCE(CAST(NULLIF(REPLACE(valor_diarias, ',', '.'), '') AS DECIMAL(12,2)), 0)
                + COALESCE(CAST(NULLIF(REPLACE(valor_passagens, ',', '.'), '') AS DECIMAL(12,2)), 0)
                + COALESCE(CAST(NULLIF(REPLACE(valor_outros_gastos, ',', '.'), '') AS DECIMAL(12,2)), 0)
                - COALESCE(CAST(NULLIF(REPLACE(valor_devolucao, ',', '.'), '') AS DECIMAL(12,2)), 0)
            ),
            (
                DATEDIFF(
                    STR_TO_DATE(NULLIF(data_fim, ''), '%d/%m/%Y'),
                    STR_TO_DATE(NULLIF(data_inicio, ''), '%d/%m/%Y')
                ) + 1
            )
        FROM raw_viagem
    """
    executar(query, conexao=conexao)
    mostrar_warnings(conexao)


def transformar_pagamento(conexao):
    print("[transformar] Processando silver_pagamento...", flush=True)
    query = """
        INSERT IGNORE INTO silver_pagamento (
            id_viagem, num_proposta, nome_orgao_pagador, nome_ug_pagadora,
            tipo_pagamento, valor
        )
        SELECT
            r.id_viagem,
            r.num_proposta,
            r.nome_orgao_pagador,
            r.nome_ug_pagadora,
            COALESCE(NULLIF(r.tipo_pagamento, ''), 'Não informado'),
            CAST(NULLIF(REPLACE(r.valor, ',', '.'), '') AS DECIMAL(10,2))
        FROM raw_pagamento r
        INNER JOIN silver_viagem v ON v.id_viagem = r.id_viagem
    """
    executar(query, conexao=conexao)


def transformar_passagem(conexao):
    print("[transformar] Processando silver_passagem...", flush=True)
    query = """
        INSERT IGNORE INTO silver_passagem (
            id_viagem, meio_transporte, pais_origem_ida, uf_origem_ida,
            cidade_origem_ida, pais_destino_ida, uf_destino_ida, cidade_destino_ida,
            valor_passagem, taxa_servico, data_emissao
        )
        SELECT
            r.id_viagem,
            r.meio_transporte,
            r.pais_origem_ida,
            r.uf_origem_ida,
            r.cidade_origem_ida,
            r.pais_destino_ida,
            r.uf_destino_ida,
            r.cidade_destino_ida,
            CAST(NULLIF(REPLACE(r.valor_passagem, ',', '.'), '') AS DECIMAL(10,2)),
            CAST(NULLIF(REPLACE(r.taxa_servico, ',', '.'), '') AS DECIMAL(10,2)),
            STR_TO_DATE(NULLIF(r.data_emissao, ''), '%d/%m/%Y')
        FROM raw_passagem r
        INNER JOIN silver_viagem v ON v.id_viagem = r.id_viagem
    """
    executar(query, conexao=conexao)


def transformar_trecho(conexao):
    print("[transformar] Processando silver_trecho...", flush=True)
    query = """
        INSERT IGNORE INTO silver_trecho (
            id_viagem, sequencia_trecho, origem_data, origem_uf, origem_cidade,
            destino_data, destino_uf, destino_cidade, meio_transporte, numero_diarias
        )
        SELECT
            r.id_viagem,
            CAST(NULLIF(r.sequencia_trecho, '') AS UNSIGNED),
            STR_TO_DATE(NULLIF(r.origem_data, ''), '%d/%m/%Y'),
            r.origem_uf,
            r.origem_cidade,
            STR_TO_DATE(NULLIF(r.destino_data, ''), '%d/%m/%Y'),
            r.destino_uf,
            r.destino_cidade,
            r.meio_transporte,
            CAST(NULLIF(REPLACE(r.numero_diarias, ',', '.'), '') AS DECIMAL(10,2))
        FROM raw_trecho r
        INNER JOIN silver_viagem v ON v.id_viagem = r.id_viagem
    """
    executar(query, conexao=conexao)


def contar(conexao, tabela):
    cursor = conexao.cursor()
    cursor.execute(f"SELECT COUNT(*) FROM {tabela}")
    total = cursor.fetchone()[0]
    cursor.close()
    return total


def main():
    print("=== Fase 2 - Transformação e camada Silver ===", flush=True)
    conexao = conectar()

    try:
        # Idempotência: limpa a Silver antes de recarregar
        executar("SET FOREIGN_KEY_CHECKS=0", conexao=conexao)
        for tabela in ["silver_trecho", "silver_passagem", "silver_pagamento", "silver_viagem"]:
            executar(f"TRUNCATE TABLE {tabela}", conexao=conexao)
        executar("SET FOREIGN_KEY_CHECKS=1", conexao=conexao)

        transformar_viagem(conexao)
        transformar_pagamento(conexao)
        transformar_passagem(conexao)
        transformar_trecho(conexao)

        for tabela in ["silver_viagem", "silver_pagamento", "silver_passagem", "silver_trecho"]:
            total = contar(conexao, tabela)
            print(f"[transformar] {tabela}: {total} linhas", flush=True)

    except Exception as e:
        print(f"[transformar] ERRO: {e}", flush=True)
        raise
    finally:
        conexao.close()

    print("=== Fase 2 concluída ===", flush=True)


if __name__ == "__main__":
    main()

"""
test_conexao.py
Script simples só para testar a conexão com o MySQL usando as credenciais do .env.
"""

import banco

print("Tentando conectar...")
try:
    conexao = banco.conectar()
    print("Conectou com sucesso!")
    conexao.close()
    print("Conexão fechada.")
except Exception as e:
    print(f"ERRO ao conectar: {e}")

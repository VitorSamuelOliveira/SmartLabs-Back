#!/usr/bin/env python
"""Popula o banco de dados SmartLabs - escolha CSV ou SQL."""
import os
import sys
import subprocess
import mysql.connector
from mysql.connector import Error
from dotenv import load_dotenv

load_dotenv()

DB_CONFIG = {
    'host': os.getenv('DB_HOST'),
    'port': os.getenv('DB_PORT'),
    'user': os.getenv('DB_USER'),
    'password': os.getenv('DB_PASSWORD'),
    'database': os.getenv('DB_NAME'),
    'raise_on_warnings': False,  # INSERT IGNORE generates warnings, not errors
    'use_pure': True
}

SQL_DIR = 'data/sql'


def execute_sql_file(cursor, file_path):
    with open(file_path, 'r', encoding='utf-8') as file:
        sql_content = file.read()
    statements = [stmt.strip() for stmt in sql_content.split(';') if stmt.strip()]
    for statement in statements:
        if statement:
            cursor.execute(statement)


def run_sql_seed():
    if not DB_CONFIG['database']:
        print("Erro: DB_NAME não definido no .env")
        return False

    if not os.path.exists(SQL_DIR):
        print(f"Erro: Diretório '{SQL_DIR}' não encontrado.")
        return False

    try:
        print(f"Conectando ao banco '{DB_CONFIG['database']}' em {DB_CONFIG['host']}...")
        connection = mysql.connector.connect(**DB_CONFIG)

        if connection.is_connected():
            cursor = connection.cursor()

            sql_files = sorted([f for f in os.listdir(SQL_DIR) if f.endswith('.sql')])

            if not sql_files:
                print(f"Nenhum arquivo .sql encontrado em '{SQL_DIR}'.")
                return False

            for sql_file in sql_files:
                file_path = os.path.join(SQL_DIR, sql_file)
                print(f"Executando {sql_file}...")
                execute_sql_file(cursor, file_path)

            connection.commit()
            print("Importação SQL concluída com sucesso!")
            return True

    except Error as e:
        print(f"Erro de Banco de Dados: {e}")
        if 'connection' in locals() and connection.is_connected():
            connection.rollback()
            print("Rollback executado.")
    except Exception as e:
        print(f"Erro inesperado: {e}")
    finally:
        if 'connection' in locals() and connection.is_connected():
            cursor.close()
            connection.close()
            print("Conexão MySQL encerrada.")
    return False


def run_django_command(cmd):
    """Executa comando Django usando o mesmo Python do script atual."""
    python_exe = sys.executable
    result = subprocess.run([python_exe, 'manage.py'] + cmd, capture_output=True, text=True)
    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(result.stderr, file=sys.stderr)
    return result.returncode == 0


def run_csv_seed():
    print("Executando seed via CSV (import_csv)...")
    return run_django_command(['import_csv'])


def ensure_demo_users():
    print("Criando/atualizando usuários demo (lin, senai.admin, senai)...")
    return run_django_command(['create_demo_users'])


def main():
    print("=" * 50)
    print("SmartLabs - População do Banco de Dados")
    print("=" * 50)
    print()
    print("Os usuários demo SEMPRE serão criados primeiro:")
    print("  - lin / 123 (admin)")
    print("  - senai.admin / senai123 (admin)")
    print("  - senai / senai123 (user)")
    print()

    if not ensure_demo_users():
        print("Falha ao criar usuários demo. Abortando.")
        sys.exit(1)

    print()
    print("Escolha o tipo de seed:")
    print("  1 - CSV (data/csv/) - via Django serializers")
    print("  2 - SQL (data/sql/) - INSERTs diretos no MySQL")
    print()

    choice = input("Opção [1/2]: ").strip()

    if choice == '1':
        print("\nExecutando seed via CSV...")
        success = run_csv_seed()
    elif choice == '2':
        print("\nExecutando seed via SQL...")
        success = run_sql_seed()
    else:
        print("Opção inválida.")
        sys.exit(1)

    if not success:
        sys.exit(1)

    print("\n[OK] Populacao concluida!")


if __name__ == '__main__':
    main()
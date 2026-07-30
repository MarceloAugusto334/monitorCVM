import subprocess
import sqlite3
import pandas as pd
from datetime import datetime
from pathlib import Path

DB_PATH = "administradores.db"
PASTA_DADOS = "data"

def executar_script(nome_script):
    print(f"Executando: {nome_script}")
    try:
        resultado = subprocess.run(
            ["python", f"src/{nome_script}"],
            capture_output=True,
            text=True
        )
        print(resultado.stdout)
        if resultado.stderr:
            print(f"Erros: {resultado.stderr}")
        return resultado.returncode == 0
    except Exception as e:
        print(f"Erro ao executar {nome_script}: {e}")
        return False

def gerar_resumo():
    conn = sqlite3.connect(DB_PATH)
    
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM administradores")
    total_adm = cursor.fetchone()[0]
    
    try:
        cursor.execute("SELECT COUNT(*) FROM resultados_twitter WHERE status = 'encontrado'")
        encontrados = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM resultados_twitter WHERE status = 'nao_encontrado'")
        nao_encontrados = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM resultados_twitter")
        total_buscados = cursor.fetchone()[0]
    except:
        encontrados = 0
        nao_encontrados = 0
        total_buscados = 0
    
    print("")
    print("RELATORIO DO MONITOR")
    print("")
    print(f"Administradores no banco: {total_adm}")
    print(f"Diretores buscados no Twitter: {total_buscados}")
    print(f"  Encontrados: {encontrados}")
    print(f"  Nao encontrados: {nao_encontrados}")
    if total_buscados > 0:
        print(f"  Taxa de sucesso: {encontrados/total_buscados*100:.1f}%")
    print("")
    
    try:
        cursor.execute("""
            SELECT nome_encontrado, username, seguidores 
            FROM resultados_twitter 
            WHERE status = 'encontrado' 
            ORDER BY seguidores DESC 
            LIMIT 5
        """)
        top5 = cursor.fetchall()
        if top5:
            print("Top 5 diretores com mais seguidores:")
            for nome, username, seguidores in top5:
                print(f"  {nome} (@{username}) - {seguidores} seguidores")
            print("")
    except:
        pass
    
    conn.close()

def exportar_relatorio():
    try:
        conn = sqlite3.connect(DB_PATH)
        
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='resultados_twitter'")
        if not cursor.fetchone():
            print("Tabela resultados_twitter ainda nao existe.")
            conn.close()
            return
        
        df = pd.read_sql_query("SELECT * FROM resultados_twitter", conn)
        conn.close()
        
        if not df.empty:
            Path(PASTA_DADOS).mkdir(parents=True, exist_ok=True)
            caminho = Path(PASTA_DADOS) / f"relatorio_monitor_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            df.to_csv(caminho, index=False, encoding='utf-8')
            print(f"Relatorio exportado para: {caminho}")
    except Exception as e:
        print(f"Erro ao exportar relatorio: {e}")

def executar_monitor_completo():
    print("=" * 50)
    print("MONITOR CVM - EXECUCAO COMPLETA")
    print("=" * 50)
    print("")
    
    print("Passo 1: Atualizando dados da CVM...")
    if not executar_script("extracao.py"):
        print("Falha na extracao. Continuando com dados existentes.")
    
    print("")
    print("Passo 2: Buscando novos diretores no Twitter...")
    if not executar_script("buscar_twitter.py"):
        print("Falha na busca do Twitter.")
    
    print("")
    print("Passo 3: Gerando resumo...")
    gerar_resumo()
    
    print("")
    print("Passo 4: Exportando relatorio...")
    exportar_relatorio()
    
    print("")
    print("MONITOR FINALIZADO")

def executar_somente_twitter():
    print("=" * 50)
    print("MONITOR CVM - APENAS TWITTER")
    print("=" * 50)
    print("")
    
    print("Buscando diretores no Twitter...")
    if executar_script("buscar_twitter.py"):
        print("")
        gerar_resumo()
        exportar_relatorio()
    
    print("")
    print("MONITOR FINALIZADO")

if __name__ == "__main__":
    executar_monitor_completo()
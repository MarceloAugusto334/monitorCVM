import time
import random
import sqlite3
import pandas as pd
import os
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

DB_PATH = "administradores.db"
PASTA_RESULTADOS = "data"

def conectar_banco():
    return sqlite3.connect(DB_PATH)

def criar_tabela_resultados(conn):
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS resultados_twitter (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome_buscado TEXT,
            nome_encontrado TEXT,
            username TEXT,
            bio TEXT,
            seguidores INTEGER,
            tweets INTEGER,
            url TEXT,
            data_busca TEXT,
            status TEXT
        )
    """)
    conn.commit()

def buscar_perfil_twitter(nome, auth_token):
    from Scweet import Scweet
    s = Scweet(auth_token=auth_token)
    
    try:
        perfil = s.get_profile(nome)
        if perfil:
            return {
                'nome_encontrado': perfil.get('name'),
                'username': perfil.get('username'),
                'bio': perfil.get('description'),
                'seguidores': perfil.get('followers_count'),
                'tweets': perfil.get('tweets_count'),
                'url': f"https://twitter.com/{perfil.get('username')}",
                'status': 'encontrado'
            }
    except Exception as e:
        print(f"Erro ao buscar {nome}: {e}")
    
    return None

def processar_busca(limit_nomes=None):
    auth_token = os.getenv("TWITTER_AUTH_TOKEN")
    
    if not auth_token:
        print("Erro: TWITTER_AUTH_TOKEN nao encontrado no arquivo .env")
        print("Crie o arquivo .env com: TWITTER_AUTH_TOKEN=seu_token_aqui")
        return
    
    print("Iniciando busca no Twitter...")
    print("")
    
    conn = conectar_banco()
    criar_tabela_resultados(conn)
    
    cursor = conn.cursor()
    
    if limit_nomes:
        cursor.execute("""
            SELECT DISTINCT DIRETOR  
            FROM administradores 
            WHERE DIRETOR IS NOT NULL 
            AND trim(DIRETOR) != ''
            LIMIT ?
        """, (limit_nomes,))
    else:
        cursor.execute("""
            SELECT DISTINCT DIRETOR  
            FROM administradores 
            WHERE DIRETOR IS NOT NULL 
            AND trim(DIRETOR) != ''
        """)
    
    nomes = [linha[0].strip() for linha in cursor.fetchall()]
    
    print(f"Total de nomes para buscar: {len(nomes)}")
    print("")
    
    encontrados = 0
    nao_encontrados = 0
    
    for idx, nome in enumerate(nomes, 1):
        print(f"[{idx}/{len(nomes)}] Buscando: {nome}")
        
        resultado = buscar_perfil_twitter(nome, auth_token)
        
        if resultado:
            cursor.execute("""
                INSERT INTO resultados_twitter 
                (nome_buscado, nome_encontrado, username, bio, seguidores, tweets, url, data_busca, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                nome,
                resultado['nome_encontrado'],
                resultado['username'],
                resultado['bio'],
                resultado['seguidores'],
                resultado['tweets'],
                resultado['url'],
                datetime.now().isoformat(),
                'encontrado'
            ))
            encontrados += 1
            print(f"  Encontrado: @{resultado['username']}")
        else:
            cursor.execute("""
                INSERT INTO resultados_twitter 
                (nome_buscado, data_busca, status)
                VALUES (?, ?, ?)
            """, (
                nome,
                datetime.now().isoformat(),
                'nao_encontrado'
            ))
            nao_encontrados += 1
            print(f"  Nao encontrado")
        
        conn.commit()
        
        delay = random.uniform(3, 7)
        print(f"  Aguardando {delay:.1f} segundos...")
        time.sleep(delay)
    
    print("")
    print("Resumo da busca:")
    print(f"  Encontrados: {encontrados}")
    print(f"  Nao encontrados: {nao_encontrados}")
    print(f"  Total: {encontrados + nao_encontrados}")
    
    conn.close()

def exportar_resultados():
    conn = conectar_banco()
    df = pd.read_sql_query("SELECT * FROM resultados_twitter", conn)
    conn.close()
    
    if not df.empty:
        Path(PASTA_RESULTADOS).mkdir(parents=True, exist_ok=True)
        caminho = Path(PASTA_RESULTADOS) / f"resultados_twitter_{datetime.now().strftime('%Y%m%d')}.csv"
        df.to_csv(caminho, index=False, encoding='utf-8')
        print(f"Resultados exportados para: {caminho}")
        print(f"Total: {len(df)} registros")
        return df
    else:
        print("Nenhum resultado para exportar.")
        return None

def gerar_relatorio():
    conn = conectar_banco()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) FROM resultados_twitter WHERE status = 'encontrado'")
    encontrados = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM resultados_twitter WHERE status = 'nao_encontrado'")
    nao_encontrados = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM resultados_twitter")
    total = cursor.fetchone()[0]
    
    print("")
    print("RELATORIO FINAL")
    print("")
    print(f"Total processado: {total}")
    if total > 0:
        print(f"Encontrados: {encontrados} ({encontrados/total*100:.1f}%)")
        print(f"Nao encontrados: {nao_encontrados} ({nao_encontrados/total*100:.1f}%)")
    print("")
    
    conn.close()

if __name__ == "__main__":
    processar_busca(limit_nomes=10)
    exportar_resultados()
    gerar_relatorio()
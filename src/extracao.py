import requests
import pandas as pd
import sqlite3
import os
import zipfile
import io
from datetime import datetime
from pathlib import Path

URL_ADM_FII = "https://dados.cvm.gov.br/dados/ADM_FII/CAD/DADOS/cad_adm_fii.csv"
URL_ADM_CART_ZIP = "https://dados.cvm.gov.br/dados/ADM_CART/CAD/DADOS/cad_adm_cart.zip"

PASTA_DADOS = "data"
DB_PATH = "administradores.db"

def baixar_e_extrair_fontes(pasta_destino):
    Path(pasta_destino).mkdir(parents=True, exist_ok=True)
    data_hoje = datetime.now().strftime('%Y%m%d')
    
    caminho_fii = os.path.join(pasta_destino, f"adm_fii_{data_hoje}.csv")
    print(f"Baixando lista de FIIs de: {URL_ADM_FII}")
    try:
        r = requests.get(URL_ADM_FII, timeout=30)
        r.raise_for_status()
        with open(caminho_fii, 'wb') as f:
            f.write(r.content)
        print("Lista de FIIs salva com sucesso.")
    except Exception as e:
        print(f"Erro ao baixar FIIs: {e}")
        return None, None

    caminho_cart_csv = os.path.join(pasta_destino, f"cad_adm_cart_{data_hoje}.csv")
    print(f"Baixando arquivo compactado (ZIP) de: {URL_ADM_CART_ZIP}")
    try:
        r = requests.get(URL_ADM_CART_ZIP, timeout=30)
        r.raise_for_status()
        
        with zipfile.ZipFile(io.BytesIO(r.content)) as z:
            arquivos_internos = z.namelist()
            csv_alvo = [arq for arq in arquivos_internos if arq.endswith('.csv')]
            
            if csv_alvo:
                print(f"Extraindo {csv_alvo[0]} do pacote ZIP...")
                with open(caminho_cart_csv, 'wb') as f:
                    f.write(z.read(csv_alvo[0]))
                print("Cadastro de diretores extraido com sucesso.")
            else:
                print("Nenhum arquivo CSV encontrado dentro do ZIP.")
                return caminho_fii, None
                
        return caminho_fii, caminho_cart_csv
    except Exception as e:
        print(f"Erro ao processar o arquivo ZIP: {e}")
        return caminho_fii, None

def processar_e_salvar(caminho_fii, caminho_cart, db_path=DB_PATH):
    if not caminho_fii or not caminho_cart:
        print("Operacao abortada por falta de arquivos de origem.")
        return False
        
    print("Cruzando tabelas usando o CNPJ como chave relacional...")
    try:
        df_fii = pd.read_csv(caminho_fii, encoding='latin-1', sep=';', dtype=str)
        df_cart = pd.read_csv(caminho_cart, encoding='latin-1', sep=';', dtype=str)
        
        df_fii.columns = [str(c).strip().upper() for c in df_fii.columns]
        df_cart.columns = [str(c).strip().upper() for c in df_cart.columns]
        
        df_fii['CNPJ'] = df_fii['CNPJ'].str.replace(r'\D', '', regex=True)
        df_cart['CNPJ'] = df_cart['CNPJ'].str.replace(r'\D', '', regex=True)
        
        df_final = pd.merge(df_fii, df_cart, on='CNPJ', how='inner', suffixes=('', '_CART'))
        
        conn = sqlite3.connect(db_path)
        df_final.to_sql('administradores', conn, if_exists='replace', index=False)
        conn.close()
        
        print(f"Banco SQLite populado. Total de {len(df_final)} registros mapeados com Diretores.")
        return True
    except Exception as e:
        print(f"Erro no processamento dos dados: {e}")
        return False

def preparar_dados_twitter(db_path=DB_PATH):
    print("\nIsolando os nomes das Pessoas Fisicas para o scraping...")
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        cursor.execute("PRAGMA table_info(administradores)")
        colunas = [info[1] for info in cursor.fetchall()]
        
        coluna_alvo = None
        palavras_chave = ['DIRETOR_RESPONSAVEL', 'RESPONSAVEL', 'DIRETOR']
        for col in colunas:
            if any(palavra in col for palavra in palavras_chave):
                coluna_alvo = col
                break
                
        if not coluna_alvo:
            print(f"Alerta: coluna de diretor nao localizada. Campos salvos: {colunas}")
            conn.close()
            return []
            
        print(f"Coluna mapeada: '{coluna_alvo}'")
        
        query = f"""
            SELECT DISTINCT {coluna_alvo} 
            FROM administradores 
            WHERE {coluna_alvo} IS NOT NULL 
            AND trim({coluna_alvo}) != ''
        """
        cursor.execute(query)
        lista_diretores = [linha[0].strip() for linha in cursor.fetchall()]
        conn.close()
        
        print(f"Sucesso: {len(lista_diretores)} alvos unicos prontos para o bot.")
        print("\nAmostra para a proxima fase (Scraping no X):")
        for nome in lista_diretores[:5]:
            print(f"  - {nome}")
            
        return lista_diretores
    except Exception as e:
        print(f"Erro ao consultar base final: {e}")
        return []

if __name__ == "__main__":
    print("Pipeline CVM - Extracao de ZIP")
    print("")
    
    csv_fii, csv_cart = baixar_e_extrair_fontes(PASTA_DADOS)
    
    if csv_fii and csv_cart:
        if processar_e_salvar(csv_fii, csv_cart):
            lista_alvos = preparar_dados_twitter()
            if lista_alvos:
                print("\nFinalizado. A lista de alvos de pessoas fisicas esta pronta.")
import unicodedata
import re
import pandas as pd

def normalizar_texto(texto):
    """
    Padroniza o texto para melhorar a precisão da comparação:
    - Remove acentos e caracteres especiais.
    - Converte para minúsculas.
    - Remove espaços extras.
    """
    if not isinstance(texto, str):
        texto = str(texto) if texto is not None else ""
    
    texto_normalizado = unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode('utf-8')
    texto_normalizado = texto_normalizado.lower()
    
    # Mantém apenas letras, números e espaços
    texto_normalizado = re.sub(r'[^a-zA-Z0-9\s]', ' ', texto_normalizado)
    return " ".join(texto_normalizado.split())

def limpar_caminho_arquivo(caminho):
    """Remove aspas e espaços de caminhos arrastados para o terminal/GUI."""
    if not caminho:
        return ""
    return caminho.strip().strip('"').strip("'")

def detectar_e_limpar_cabecalho(dataframe):
    """
    Analisa as primeiras linhas para encontrar o cabeçalho real e 
    trata colunas multi-nível (Ex: UF na linha superior e 'Custo' na inferior).
    """
    palavras_chave = ['custo', 'item', 'descricao', 'codigo', 'preco', 'unid', 'valor']
    indice_cabecalho = 0
    max_campos_validos = 0
    
    for i in range(min(15, len(dataframe))):
        linha_normalizada = dataframe.iloc[i].apply(normalizar_texto)
        campos_validos = linha_normalizada.str.contains('|'.join(palavras_chave)).sum()
        
        if campos_validos > max_campos_validos:
            max_campos_validos = campos_validos
            indice_cabecalho = i

    if indice_cabecalho > 0:
        linha_superior = dataframe.iloc[indice_cabecalho - 1].ffill()
        linha_atual = dataframe.iloc[indice_cabecalho]
        
        novas_colunas = []
        for uf, nome in zip(linha_superior, linha_atual):
            uf_str = str(uf).strip() if pd.notna(uf) else ""
            nome_str = str(nome).strip() if pd.notna(nome) else ""
            nome_norm = normalizar_texto(nome_str)
            
            if len(uf_str) == 2 and uf_str.isupper() and any(k in nome_norm for k in ['custo', 'valor', 'preco']):
                novas_colunas.append(f"{nome_str} - {uf_str}")
            elif nome_str:
                novas_colunas.append(nome_str)
            else:
                novas_colunas.append(f"Coluna_{len(novas_colunas)}")
        
        dataframe.columns = novas_colunas
        dataframe = dataframe.iloc[indice_cabecalho + 1:].reset_index(drop=True)
    else:
        dataframe.columns = dataframe.iloc[indice_cabecalho]
        dataframe = dataframe.iloc[indice_cabecalho + 1:].reset_index(drop=True)
    
    return dataframe.loc[:, dataframe.columns.notna()]
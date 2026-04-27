import pandas as pd
import os
from src.utils import detectar_e_limpar_cabecalho

def obter_nomes_abas(caminho_arquivo):
    """Retorna a lista de nomes das abas de um arquivo Excel."""
    extensao = os.path.splitext(caminho_arquivo)[-1].lower()
    if extensao == '.xlsx':
        try:
            return pd.ExcelFile(caminho_arquivo).sheet_names
        except:
            return []
    return []

def carregar_planilha(caminho_arquivo, aba=0):
    """
    Carrega o ficheiro e aplica a lógica de limpeza de cabeçalhos complexos.
    O parâmetro 'aba' pode ser o índice (int) ou o nome da aba (str).
    """
    extensao_arquivo = os.path.splitext(caminho_arquivo)[-1].lower()
    
    if extensao_arquivo == '.xlsx':
        df = pd.read_excel(caminho_arquivo, sheet_name=aba, header=None)
    elif extensao_arquivo == '.csv':
        df = pd.read_csv(caminho_arquivo, header=None)
    else:
        raise ValueError(f"Formato não suportado: {extensao_arquivo}")

    return detectar_e_limpar_cabecalho(df)
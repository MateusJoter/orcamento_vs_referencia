import pandas as pd
from rapidfuzz import process, fuzz
from src.utils import normalizar_texto
import json
import os

def realizar_matching(tabela_orcamento, tabela_referencia_mestre, col_item_orc, col_preco_orc, col_unid_orc):
    """
    Executa o matching inicial. Verifica banco de dados De-Para, mas 
    sempre calcula o Fuzzy original para fins de auditoria.
    """
    db_path = "data/mappings.json"
    mapeamentos_conhecidos = {}
    if os.path.exists(db_path):
        with open(db_path, 'r', encoding='utf-8') as f:
            mapeamentos_conhecidos = json.load(f)

    def processar_linha(item_nome):
        item_limpo = normalizar_texto(item_nome)
        
        # Calcula sempre o Fuzzy primeiro para manter o histórico
        res = process.extractOne(
            item_limpo, 
            tabela_referencia_mestre['item_referencia_limpo'], 
            scorer=fuzz.token_sort_ratio
        )
        fuzzy_score = res[1] if res else 0
        
        # Se existe De-Para manual conhecido
        if item_limpo in mapeamentos_conhecidos:
            m = mapeamentos_conhecidos[item_limpo]
            return m['ref_preco'], 100, m['ref_fonte'], m['ref_unid'], fuzzy_score

        # Caso contrário, usa o resultado do Fuzzy
        if res:
            nome, score, idx = res
            row = tabela_referencia_mestre.iloc[idx]
            return row['preco_referencia_limpo'], score, row['fonte_referencia_limpo'], row['unid_referencia_limpo'], score
            
        return None, 0, None, None, 0

    resultados = tabela_orcamento[col_item_orc].apply(processar_linha)
    
    tabela_orcamento['Preco_Referencia_Sugerido'] = [r[0] for r in resultados]
    tabela_orcamento['Confianca_Final_%'] = [r[1] for r in resultados]
    tabela_orcamento['Fonte_da_Referencia'] = [r[2] for r in resultados]
    unidades_ref = [r[3] for r in resultados]
    tabela_orcamento['Score_Fuzzy_Original'] = [r[4] for r in resultados]

    tabela_orcamento['Comparativo_Unidades'] = [
        f"{o} vs {r}" if r else "N/A" 
        for o, r in zip(tabela_orcamento[col_unid_orc], unidades_ref)
    ]
    
    p_orc = pd.to_numeric(tabela_orcamento[col_preco_orc], errors='coerce')
    p_ref = pd.to_numeric(tabela_orcamento['Preco_Referencia_Sugerido'], errors='coerce')
    tabela_orcamento['Orcado_Referencia_Razao'] = (p_orc / p_ref).round(4)
    
    return tabela_orcamento
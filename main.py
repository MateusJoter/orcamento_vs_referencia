import customtkinter as ctk
import pandas as pd
import os
import json
from src import carregador, processador, interface

# Configuração de Cores baseada na imagem de referência
COLOR_BG = "#2e394d"        # Azul escuro profundo
COLOR_CYAN = "#40e0d0"      # Ciano vibrante para inputs/opções
COLOR_CORAL = "#f7a299"     # Coral/Salmão para botão principal
COLOR_TEXT = "#ffffff"      # Branco para legibilidade
FONT_MAIN = ("Poppins", 13)
FONT_BOLD = ("Poppins", 16, "bold")
FONT_TITLE = ("Poppins", 20, "bold")

ctk.set_appearance_mode("dark")

class SheetSelector(ctk.CTkToplevel):
    """Janela pop-up para seleção de aba do Excel estilizada."""
    def __init__(self, parent, abas, callback):
        super().__init__(parent)
        self.title("Selecionar Aba")
        self.geometry("380x250")
        self.configure(fg_color=COLOR_BG)
        self.callback = callback
        
        self.grab_set()
        self.attributes("-topmost", True)
        
        ctk.CTkLabel(self, text="Múltiplas abas encontradas", font=FONT_BOLD, text_color=COLOR_TEXT).pack(pady=(20, 5))
        ctk.CTkLabel(self, text="Selecione a que deseja processar:", font=FONT_MAIN, text_color=COLOR_TEXT).pack(pady=5)
        
        self.combo = ctk.CTkOptionMenu(
            self, values=abas, width=220, 
            fg_color=COLOR_CYAN, button_color=COLOR_CYAN, 
            button_hover_color="#36c9ba", text_color="#000000", font=FONT_MAIN
        )
        self.combo.pack(pady=15)
        
        self.btn = ctk.CTkButton(
            self, text="CONFIRMAR", command=self.confirmar, 
            fg_color=COLOR_CORAL, text_color=COLOR_BG, font=FONT_BOLD, hover_color="#e5938a"
        )
        self.btn.pack(pady=20)

    def confirmar(self):
        self.callback(self.combo.get())
        self.destroy()

class ReferenceRow(ctk.CTkFrame):
    """Linha individual para configurar colunas de cada referência."""
    def __init__(self, parent, nome_arquivo, colunas, df_referencia):
        super().__init__(parent, fg_color="#3d4b63", corner_radius=10)
        self.df = df_referencia
        self.nome = nome_arquivo # Já inclui o nome da aba
        self.pack(fill="x", pady=5, padx=5)

        # Label do Nome do Arquivo (Exibe Nome + Aba)
        self.lbl_nome = ctk.CTkLabel(self, text=f"📄 {self.nome[:45]}", font=("Poppins", 11, "bold"), text_color=COLOR_CYAN)
        self.lbl_nome.pack(side="top", anchor="w", padx=10, pady=(5, 0))

        # Container dos Combos
        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="x", padx=5, pady=5)

        self.cb_item = self.criar_combo(self.container, colunas, "Coluna Item")
        self.cb_preco = self.criar_combo(self.container, colunas, "Coluna Preço")
        self.cb_unid = self.criar_combo(self.container, colunas, "Coluna Unidade")

        # Botão de Remover
        self.btn_del = ctk.CTkButton(self.container, text="X", width=30, fg_color="#e74c3c", hover_color="#c0392b", command=self.remover)
        self.btn_del.pack(side="right", padx=5)

    def criar_combo(self, parent, colunas, placeholder):
        cb = ctk.CTkOptionMenu(
            parent, values=colunas, font=("Poppins", 10), 
            fg_color="#2e394d", button_color=COLOR_CYAN, button_hover_color="#36c9ba", 
            text_color="white", corner_radius=8, width=120
        )
        cb.set(placeholder)
        cb.pack(side="left", padx=2)
        return cb

    def remover(self):
        self.destroy()

class ManualReviewWindow(ctk.CTkToplevel):
    """Interface de Curadoria de Dados estilizada."""
    def __init__(self, parent, itens_pendentes, mestre_ref, callback_fim):
        super().__init__(parent)
        self.title("De-Para Manual")
        self.geometry("1000x650")
        self.configure(fg_color=COLOR_BG)
        self.parent = parent
        self.itens_pendentes = itens_pendentes
        self.mestre_ref = mestre_ref
        self.callback_fim = callback_fim
        self.mapeamentos_novos = {}
        self.indice_atual = 0

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # Painel Esquerdo: Item Orçado
        self.frame_esq = ctk.CTkFrame(self, fg_color="#364156", corner_radius=20)
        self.frame_esq.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")
        
        ctk.CTkLabel(self.frame_esq, text="ITEM EM ANÁLISE", font=FONT_BOLD, text_color=COLOR_CYAN).pack(pady=20)
        self.txt_item_nome = ctk.CTkLabel(self.frame_esq, text="", font=FONT_MAIN, wraplength=350)
        self.txt_item_nome.pack(pady=30, padx=20)
        
        self.lbl_status = ctk.CTkLabel(self.frame_esq, text="", font=("Poppins", 12))
        self.lbl_status.pack(side="bottom", pady=20)

        # Painel Direito: Pesquisa
        self.frame_dir = ctk.CTkFrame(self, fg_color="transparent")
        self.frame_dir.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")
        
        self.entry_busca = ctk.CTkEntry(
            self.frame_dir, placeholder_text="Pesquisar na referência...", 
            width=350, height=45, corner_radius=25, fg_color="#3d4b63", border_color=COLOR_CYAN
        )
        self.entry_busca.pack(pady=10)
        self.entry_busca.bind("<KeyRelease>", self.executar_busca)

        self.scroll_res = ctk.CTkScrollableFrame(self.frame_dir, fg_color="#364156", corner_radius=15)
        self.scroll_res.pack(pady=10, fill="both", expand=True)

        self.btn_pular = ctk.CTkButton(
            self, text="MANTER SUGESTÃO FUZZY", command=self.proximo_item,
            fg_color="transparent", border_width=2, border_color="#7f8c8d", font=FONT_MAIN
        )
        self.btn_pular.grid(row=1, column=0, columnspan=2, pady=20)

        self.atualizar_visual()

    def atualizar_visual(self):
        if self.indice_atual < len(self.itens_pendentes):
            item = self.itens_pendentes[self.indice_atual]
            self.txt_item_nome.configure(text=item['nome_original'])
            self.lbl_status.configure(text=f"PENDENTE {self.indice_atual + 1} DE {len(self.itens_pendentes)}")
            self.entry_busca.delete(0, 'end')
            for child in self.scroll_res.winfo_children(): child.destroy()
        else:
            self.finalizar()

    def executar_busca(self, event=None):
        termo = self.entry_busca.get()
        if len(termo) < 3: return
        for child in self.scroll_res.winfo_children(): child.destroy()
        
        termo_norm = processador.normalizar_texto(termo)
        matches = self.mestre_ref[self.mestre_ref['item_referencia_limpo'].str.contains(termo_norm, na=False)].head(15)
        
        for _, row in matches.iterrows():
            txt = f"{row['item_referencia_limpo'][:60]}... | R$ {row['preco_referencia_limpo']}"
            btn = ctk.CTkButton(
                self.scroll_res, text=txt, anchor="w", fg_color="#455a7a", 
                hover_color=COLOR_CYAN, font=("Poppins", 11), height=35, command=lambda r=row: self.vincular(r)
            )
            btn.pack(fill="x", pady=2, padx=5)

    def vincular(self, row_ref):
        item = self.itens_pendentes[self.indice_atual]
        self.mapeamentos_novos[item['nome_limpo']] = {
            'ref_item': row_ref['item_referencia_limpo'], 'ref_preco': row_ref['preco_referencia_limpo'],
            'ref_unid': row_ref['unid_referencia_limpo'], 'ref_fonte': row_ref['fonte_referencia_limpo']
        }
        self.proximo_item()

    def proximo_item(self):
        self.indice_atual += 1
        self.atualizar_visual()

    def finalizar(self):
        self.callback_fim(self.mapeamentos_novos)
        self.destroy()

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Comparador de Orçamento v1.0")
        self.geometry("700x900")
        self.configure(fg_color=COLOR_BG)
        
        self.df_orc = None
        self.aba_orc_selecionada = ""
        self.ref_rows = [] 
        self.db_path = "data/mappings.json"
        os.makedirs("data", exist_ok=True)

        ctk.CTkLabel(self, text="COMPARADOR DE ORÇAMENTO", font=FONT_TITLE, text_color=COLOR_TEXT).pack(pady=(40, 20))

        # --- SEÇÃO ORÇAMENTO (DELIMITADA) ---
        self.frame_orc_main = ctk.CTkFrame(self, fg_color="#364156", corner_radius=15, border_width=1, border_color=COLOR_CYAN)
        self.frame_orc_main.pack(fill="x", padx=30, pady=10)
        
        ctk.CTkLabel(self.frame_orc_main, text="1. ORÇAMENTO PRINCIPAL", font=FONT_BOLD, text_color=COLOR_CYAN).pack(pady=(15, 5))
        
        self.btn_orc = self.criar_botao_principal(self.frame_orc_main, "SELECIONAR ARQUIVO", self.carregar_orcamento)
        self.btn_orc.pack(pady=10)
        
        self.lbl_status_orc = ctk.CTkLabel(self.frame_orc_main, text="Nenhum arquivo carregado", font=("Poppins", 11), text_color="#bdc3c7")
        self.lbl_status_orc.pack()

        self.frame_cols_orc = ctk.CTkFrame(self.frame_orc_main, fg_color="transparent")
        self.cb_item_orc = self.criar_combo_simples(self.frame_cols_orc, "Item Orçado")
        self.cb_preco_orc = self.criar_combo_simples(self.frame_cols_orc, "Preço Orçado")
        self.cb_unid_orc = self.criar_combo_simples(self.frame_cols_orc, "Unidade Orçada")

        # --- SEÇÃO REFERÊNCIAS (DELIMITADA) ---
        self.frame_ref_main = ctk.CTkFrame(self, fg_color="#364156", corner_radius=15, border_width=1, border_color="#7f8c8d")
        self.frame_ref_main.pack(fill="both", expand=True, padx=30, pady=10)
        
        ctk.CTkLabel(self.frame_ref_main, text="2. BASES DE REFERÊNCIA", font=FONT_BOLD, text_color="#bdc3c7").pack(pady=(15, 5))
        
        self.btn_ref = self.criar_botao_principal(self.frame_ref_main, "ADICIONAR BASE", self.carregar_referencias)
        self.btn_ref.pack(pady=10)

        # Área de rolagem para as referências individuais
        self.scroll_refs = ctk.CTkScrollableFrame(self.frame_ref_main, fg_color="transparent", height=250)
        self.scroll_refs.pack(fill="both", expand=True, padx=10, pady=10)

        # --- BOTÃO FINAL ---
        self.btn_run = ctk.CTkButton(
            self, text="GERAR COMPARATIVO FINAL", font=FONT_BOLD, width=320, height=60, 
            corner_radius=30, fg_color=COLOR_CORAL, text_color=COLOR_BG, hover_color="#e5938a",
            command=self.iniciar
        )
        self.btn_run.pack(pady=(20, 20))

    def criar_botao_principal(self, parent, texto, comando):
        return ctk.CTkButton(
            parent, text=texto, font=FONT_MAIN, width=280, height=45, 
            corner_radius=22, fg_color=COLOR_CYAN, text_color="#000000", 
            hover_color="#36c9ba", command=comando
        )

    def criar_combo_simples(self, parent, placeholder):
        cb = ctk.CTkOptionMenu(
            parent, values=[placeholder], font=("Poppins", 10), 
            fg_color="#2e394d", button_color=COLOR_CYAN, button_hover_color="#36c9ba", 
            text_color="white", corner_radius=10, width=120
        )
        cb.pack(side="left", padx=5)
        return cb

    def carregar_orcamento(self):
        cams = interface.selecionar_arquivos_gui("Selecione o Orçamento")
        if cams:
            caminho = cams[0]
            abas = carregador.obter_nomes_abas(caminho)
            if len(abas) > 1:
                SheetSelector(self, abas, lambda aba: self.finalizar_carregamento_orcamento(caminho, aba))
            else:
                self.finalizar_carregamento_orcamento(caminho, 0)

    def finalizar_carregamento_orcamento(self, caminho, aba):
        try:
            self.df_orc = carregador.carregar_planilha(caminho, aba=aba)
            self.caminho_original = caminho
            self.aba_orc_selecionada = str(aba)
            cols = list(self.df_orc.columns)
            self.cb_item_orc.configure(values=cols); self.cb_preco_orc.configure(values=cols); self.cb_unid_orc.configure(values=cols)
            
            # Atualizado para exibir aba no status
            info_aba = f" ({aba})" if aba != 0 else ""
            self.lbl_status_orc.configure(text=f"OK: {os.path.basename(caminho)[:35]}...{info_aba}", text_color=COLOR_CYAN)
            self.frame_cols_orc.pack(pady=10)
        except Exception as e:
            interface.exibir_mensagem("Erro", str(e), "erro")

    def carregar_referencias(self):
        novos_cams = interface.selecionar_arquivos_gui("Adicionar Base de Referência")
        for caminho in novos_cams:
            abas = carregador.obter_nomes_abas(caminho)
            if len(abas) > 1:
                SheetSelector(self, abas, lambda aba, c=caminho: self.adicionar_linha_referencia(c, aba))
            else:
                self.adicionar_linha_referencia(caminho, 0)

    def adicionar_linha_referencia(self, caminho, aba):
        try:
            df = carregador.carregar_planilha(caminho, aba=aba)
            # Nome agora inclui obrigatoriamente a aba para identificação
            nome = f"{os.path.basename(caminho)} [{aba}]"
            row = ReferenceRow(self.scroll_refs, nome, list(df.columns), df)
            self.ref_rows.append(row)
        except Exception as e:
            interface.exibir_mensagem("Erro", f"Erro ao carregar {os.path.basename(caminho)}: {e}", "erro")

    def iniciar(self):
        # Validação do Orçamento
        if self.df_orc is None:
            interface.exibir_mensagem("Aviso", "Carregue primeiro o orçamento principal.", "aviso")
            return

        # Validação das Referências Ativas
        referencias_validas = [r for r in self.ref_rows if r.winfo_exists()]
        if not referencias_validas:
            interface.exibir_mensagem("Aviso", "Adicione pelo menos uma base de referência.", "aviso")
            return

        bases_consolidadas = []
        for r in referencias_validas:
            c_item = r.cb_item.get()
            c_preco = r.cb_preco.get()
            c_unid = r.cb_unid.get()

            if "Coluna" in c_item or "Coluna" in c_preco:
                interface.exibir_mensagem("Erro", f"Configure as colunas da base:\n{r.nome}", "erro")
                return

            bases_consolidadas.append(pd.DataFrame({
                'item_referencia_limpo': r.df[c_item].apply(processador.normalizar_texto),
                'preco_referencia_limpo': r.df[c_preco],
                'unid_referencia_limpo': r.df[c_unid] if "Coluna" not in c_unid else "N/D",
                'fonte_referencia_limpo': r.nome # Nome aqui já contém [Aba]
            }))

        self.mestre_ref = pd.concat(bases_consolidadas, ignore_index=True)
        
        # Matching
        self.df_final = processador.realizar_matching(
            self.df_orc, self.mestre_ref, 
            self.cb_item_orc.get(), self.cb_preco_orc.get(), self.cb_unid_orc.get()
        )

        baixa_conf = self.df_final[self.df_final['Confianca_Final_%'] < 80]
        if len(baixa_conf) > 0:
            if interface.confirmar_acao("Curadoria Manual", f"Existem {len(baixa_conf)} itens com baixa confiança. Abrir De-Para?"):
                itens = [{'index': i, 'nome_original': r[self.cb_item_orc.get()], 'nome_limpo': processador.normalizar_texto(r[self.cb_item_orc.get()])} for i, r in baixa_conf.iterrows()]
                ManualReviewWindow(self, itens, self.mestre_ref, self.concluir)
            else: self.concluir({})
        else: self.concluir({})

    def concluir(self, mapeamentos):
        for nome_limpo, dados in mapeamentos.items():
            indices = self.df_final[self.df_final[self.cb_item_orc.get()].apply(processador.normalizar_texto) == nome_limpo].index
            for i in indices:
                self.df_final.at[i, 'Preco_Referencia_Sugerido'] = dados['ref_preco']
                self.df_final.at[i, 'Fonte_da_Referencia'] = dados['ref_fonte']
                self.df_final.at[i, 'Confianca_Final_%'] = 100
                p_orc = pd.to_numeric(self.df_final.at[i, self.cb_preco_orc.get()], errors='coerce')
                self.df_final.at[i, 'Orcado_Referencia_Razao'] = round(p_orc / dados['ref_preco'], 4) if dados['ref_preco'] > 0 else 0

        if mapeamentos:
            db = {}
            if os.path.exists(self.db_path):
                with open(self.db_path, 'r', encoding='utf-8') as f: db = json.load(f)
            db.update(mapeamentos)
            with open(self.db_path, 'w', encoding='utf-8') as f: json.dump(db, f, indent=4, ensure_ascii=False)

        # Nome do arquivo de saída agora reflete a aba processada
        nome_base = os.path.splitext(os.path.basename(self.caminho_original))[0]
        saida = f"resultado_{nome_base}_{self.aba_orc_selecionada}.xlsx"
        
        self.df_final.to_excel(saida, index=False)
        interface.exibir_mensagem("Sucesso", f"Orçamento exportado com sucesso!\n{saida}")

if __name__ == "__main__":
    app = App()
    app.mainloop()
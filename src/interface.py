import customtkinter as ctk
from tkinter import filedialog, messagebox
from src.utils import limpar_caminho_arquivo

class SheetSelector(ctk.CTkToplevel):
    """Janela pop-up para seleção de aba do Excel."""
    def __init__(self, parent, abas, callback):
        super().__init__(parent)
        self.title("Selecionar Aba")
        self.geometry("300x200")
        self.callback = callback
        
        # Mantém o foco nesta janela
        self.grab_set()
        
        ctk.CTkLabel(self, text="Escolha a aba desejada:", font=("Roboto", 14)).pack(pady=20)
        
        self.combo = ctk.CTkOptionMenu(self, values=abas)
        self.combo.pack(pady=10)
        
        self.btn = ctk.CTkButton(self, text="Confirmar", command=self.confirmar)
        self.btn.pack(pady=20)

    def confirmar(self):
        self.callback(self.combo.get())
        self.destroy()

def selecionar_arquivos_gui(titulo):
    ficheiros = filedialog.askopenfilenames(
        title=titulo,
        filetypes=[("Planilhas", "*.xlsx *.csv"), ("Todos os arquivos", "*.*")]
    )
    return [limpar_caminho_arquivo(f) for f in ficheiros]

def exibir_mensagem(titulo, mensagem, tipo="info"):
    if tipo == "erro":
        messagebox.showerror(titulo, mensagem)
    else:
        messagebox.showinfo(titulo, mensagem)

def confirmar_acao(titulo, mensagem):
    return messagebox.askyesno(titulo, mensagem)
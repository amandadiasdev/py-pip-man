import os
import tkinter as tk
from py_pip_man.core.analyzers.coordinator import analyze_file, analyze_project
from tkinter import ttk, filedialog, messagebox

try:
    from PIL import Image, ImageTk
except ModuleNotFoundError:
    Image = None
    ImageTk = None

BG = "#08142B"
HDR_BG = "#091531"
CARD = "#0B1833"
PRI = "#4D59B1"
PRI2 = "#CE73D7"
TAB_ON = "#314C9A"
T_TITLE = "#F4F7FF"
T_MAIN = "#D8DDF1"
T_MID = "#B0BCE0"
BORDER = "#2B3E68"
BLUE = "#57A7FF"

estado = {
    "root": None,
    "tree": None,
    "logo_ref": None,
    "lbl_arquivo": None,
    "val_total": None,
    "val_ghost": None,
    "val_zombie": None,
    "val_missing": None,
    "val_unused": None,
    "botoes_filtro": {},
    "filtro_ativo": "todos",
    "linhas_tabela": [],
    "resultado": {},
    "graph": None,
    "caminho_analisado": None,
    "tipo_analise": None, 
    "val_declared": None, 

}

def obter_itens(resultado, chave):
    """
    Retorna a lista de itens de uma categoria do resultado.
    Aceita o formato novo do coordinator:
    {
        "ghost_dependencies": {
            "type": "ghost_dependencies",
            "items": [...]
        }
    }
    """
    bloco = resultado.get(chave, {})

    if isinstance(bloco, dict):
        itens = bloco.get("items", [])
        if isinstance(itens, list):
            return itens

    return []

def montar_linhas_tabela(resultado: dict) -> list[dict]:
    linhas = []

    for item in obter_itens(resultado, "declared-dependencies"):
        linhas.append({"nome": item.get("nome", "-"), "status": "declared"})

    for item in obter_itens(resultado, "ghost_dependencies"):
        linhas.append({"nome": item.get("name", "-"), "status": "ghost"})

    for item in obter_itens(resultado, "zombie_dependencies"):
        linhas.append({"nome": item.get("name", "-"), "status": "zombie"})

    for item in obter_itens(resultado, "missing_dependencies"):
        linhas.append({"nome": item.get("name", "-"), "status": "missing"})

    for item in obter_itens(resultado, "unused_dependencies"):
        linhas.append({"nome": item.get("name", "-"), "status": "unused"})

    linhas.sort(key=lambda item: (item["status"], item["nome"]))
    return linhas

def calcular_contadores(resultado: dict) -> dict:
    declared = len(obter_itens(resultado, "declared_dependencies"))
    ghost = len(obter_itens(resultado, "ghost_dependencies"))
    zombie = len(obter_itens(resultado, "zombie_dependencies"))
    missing = len(obter_itens(resultado, "missing_dependencies"))
    unused = len(obter_itens(resultado, "unused_dependencies"))

    total = declared + ghost + zombie + missing + unused

    return {
        "todos": total,
        "declared": declared,
        "ghost": ghost,
        "zombie": zombie,
        "missing": missing,
        "unused": unused,
    }

def filtrar_linhas(linhas: list[dict], filtro: str) -> list[dict]:
    """Filtra as linhas conforme o filtro selecionado."""
    if filtro == "todos":
        return linhas
    return [linha for linha in linhas if linha["status"] == filtro]

#Interface
def atualizar_metricas():
    """Atualiza os cards de métricas."""
    contadores = calcular_contadores(estado["resultado"])

    estado["val_total"].config(text=str(contadores["todos"]))
    estado["val_declared"].config(text=str(contadores["declared"]))
    estado["val_ghost"].config(text=str(contadores["ghost"]))
    estado["val_zombie"].config(text=str(contadores["zombie"]))
    estado["val_missing"].config(text=str(contadores["missing"]))
    estado["val_unused"].config(text=str(contadores["unused"]))

def atualizar_texto_filtros():
    """Atualiza os textos dos filtros com contagem dinâmica."""
    contadores = calcular_contadores(estado["resultado"])

    textos = {
        "todos": f"Todos ({contadores['todos']})",
        "declared": f"Declared ({contadores['declared']})",
        "ghost": f"Ghost ({contadores['ghost']})",
        "zombie": f"Zombie ({contadores['zombie']})",
        "missing": f"Missing ({contadores['missing']})",
        "unused": f"Unused ({contadores['unused']})",
    }

    for chave, botao in estado["botoes_filtro"].items():
        botao.config(text=textos[chave])

def preencher_tabela():
    """Preenche a Treeview com base no filtro atual."""
    tree = estado["tree"]
    if tree is None:
        return

    for item in tree.get_children():
        tree.delete(item)

    linhas_filtradas = filtrar_linhas(
        estado["linhas_tabela"],
        estado["filtro_ativo"]
    )

    for linha in linhas_filtradas:
        tree.insert(
            "",
            "end",
            values=(linha["nome"], linha["status"].upper()),
            tags=("r",)
        )

def aplicar_filtro(chave: str):
    """Ativa o filtro selecionado e atualiza a tabela."""
    estado["filtro_ativo"] = chave

    for nome, botao in estado["botoes_filtro"].items():
        ativo = nome == chave
        botao.config(
            bg=TAB_ON if ativo else BG,
            fg=T_TITLE if ativo else T_MID
        )

    preencher_tabela()

def atualizar_label_caminho():
    """Atualiza o texto do card de upload."""
    caminho = estado["caminho_analisado"]
    tipo = estado["tipo_analise"]

    if not caminho:
        estado["lbl_arquivo"].config(
            text="Selecione um arquivo Python/requirements ou uma pasta do projeto"
        )
        return

    nome = os.path.basename(caminho)

    if tipo == "arquivo":
        texto = f"Arquivo analisado: {nome}"
    else:
        texto = f"Projeto analisado: {nome}"

    estado["lbl_arquivo"].config(text=texto)

def exportar_csv():
    """Exporta a tabela atual para CSV."""
    if not estado["linhas_tabela"]:
        messagebox.showwarning("Exportar CSV", "Não há dados para exportar.")
        return

    caminho = filedialog.asksaveasfilename(
        title="Salvar CSV",
        defaultextension=".csv",
        filetypes=[("CSV", "*.csv")]
    )

    if not caminho:
        return

    try:
        with open(caminho, "w", encoding="utf-8", newline="") as arquivo:
            arquivo.write("dependencia;status\n")
            for linha in estado["linhas_tabela"]:
                arquivo.write(f"{linha['nome']};{linha['status']}\n")

        messagebox.showinfo("Exportar CSV", f"CSV exportado com sucesso:\n{caminho}")

    except OSError as erro:
        messagebox.showerror("Erro ao exportar CSV", str(erro))

def exportar_relatorio():
    """Exporta um relatório textual."""
    if not estado["resultado"]:
        messagebox.showwarning("Exportar Relatório", "Não há dados para exportar.")
        return

    caminho = filedialog.asksaveasfilename(
        title="Salvar relatório",
        defaultextension=".txt",
        filetypes=[("Texto", "*.txt")]
    )

    if not caminho:
        return

    contadores = calcular_contadores(estado["resultado"])

    try:
        with open(caminho, "w", encoding="utf-8") as arquivo:
            arquivo.write("RELATÓRIO DE ANÁLISE DE DEPENDÊNCIAS\n")
            arquivo.write("=" * 50 + "\n\n")
            arquivo.write(f"Tipo de análise: {estado['tipo_analise']}\n")
            arquivo.write(f"Caminho analisado: {estado['caminho_analisado']}\n\n")

            arquivo.write("RESUMO\n")
            arquivo.write("-" * 50 + "\n")
            arquivo.write(f"Declared: {contadores['declared']}\n")
            arquivo.write(f"Total: {contadores['todos']}\n")
            arquivo.write(f"Ghost: {contadores['ghost']}\n")
            arquivo.write(f"Zombie: {contadores['zombie']}\n")
            arquivo.write(f"Missing: {contadores['missing']}\n")
            arquivo.write(f"Unused: {contadores['unused']}\n\n")

            arquivo.write("DETALHAMENTO\n")
            arquivo.write("-" * 50 + "\n")
            for linha in estado["linhas_tabela"]:
                arquivo.write(f"{linha['nome']} -> {linha['status']}\n")

            if estado["graph"] is not None:
                arquivo.write("\nGRAFO\n")
                arquivo.write("-" * 50 + "\n")
                arquivo.write(f"Número de nós: {estado['graph'].number_of_nodes()}\n")
                arquivo.write(f"Número de arestas: {estado['graph'].number_of_edges()}\n")

        messagebox.showinfo("Exportar Relatório", f"Relatório exportado com sucesso:\n{caminho}")

    except OSError as erro:
        messagebox.showerror("Erro ao exportar relatório", str(erro))

def processar_retorno_analise(graph, resultado: dict, caminho: str, tipo: str):
    """Atualiza o estado e a interface após a análise."""
    estado["graph"] = graph
    estado["resultado"] = resultado
    estado["linhas_tabela"] = montar_linhas_tabela(resultado)
    estado["caminho_analisado"] = caminho
    estado["tipo_analise"] = tipo

    atualizar_label_caminho()
    atualizar_metricas()
    atualizar_texto_filtros()
    preencher_tabela()

def analisar_arquivo():
    caminho = filedialog.askopenfilename(
        title="Selecionar arquivo",
        filetypes=[
            ("Arquivos suportados", "*.py *.txt"),
            ("Python", "*.py"),
            ("Requirements", "*.txt"),
            ("Todos", "*.*"),
        ]
    )

    if not caminho:
        return

    try:
        graph, resultado = analyze_file(caminho)

        if resultado is None:
            raise ValueError("Nenhum resultado retornado")

        if not isinstance(resultado, dict):
            raise ValueError("Formato de resultado inválido")

        processar_retorno_analise(graph, resultado, caminho, "arquivo")

    except Exception as erro:
        messagebox.showerror("Erro na análise", str(erro))

def analisar_projeto():
    """Seleciona e analisa uma pasta de projeto."""
    caminho = filedialog.askdirectory(
        title="Selecionar pasta do projeto"
    )

    if not caminho:
        return

    try:
        graph, resultado = analyze_project(caminho)
        
        if resultado is None:
         raise ValueError("Nenhum resultado retornado")

        if not isinstance(resultado, dict):
         raise ValueError("Formato de resultado inválido") 
        
        processar_retorno_analise(graph, resultado, caminho, "projeto")
    
    except Exception as erro:
        messagebox.showerror("Erro na análise", str(erro))

#interface
def configurar_estilo():
    estilo = ttk.Style()
    estilo.theme_use("clam")

    estilo.configure(
        "T.Treeview",
        background=BG,
        fieldbackground=BG,
        foreground=T_MAIN,
        rowheight=40,
        borderwidth=0,
        relief="flat",
        font=("Helvetica", 11),
    )

    estilo.configure(
        "T.Treeview.Heading",
        background="#11264A",
        foreground=T_MID,
        font=("Helvetica", 10, "bold"),
        relief="flat",
        borderwidth=0,
    )

    estilo.map(
        "T.Treeview",
        background=[("selected", "#243A69")],
        foreground=[("selected", T_TITLE)],
    )

    estilo.layout("T.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])

    estilo.configure(
        "Vertical.TScrollbar",
        background=BG,
        troughcolor=BG,
        bordercolor=BG,
        arrowcolor=T_MID,
        darkcolor=BG,
        lightcolor=BG,
    )

def criar_cabecalho(parent):
    cabecalho = tk.Frame(parent, bg=HDR_BG, height=110)
    cabecalho.pack(fill="x")
    cabecalho.pack_propagate(False)

    interno = tk.Frame(cabecalho, bg=HDR_BG)
    interno.pack(fill="both", expand=True, padx=20, pady=14)

    esquerda = tk.Frame(interno, bg=HDR_BG)
    esquerda.pack(side="left", anchor="w")

    logo_path = os.path.join(os.path.dirname(__file__), "logo.png")

    try:
        if Image is not None and ImageTk is not None and os.path.exists(logo_path):
            imagem = Image.open(logo_path)
            imagem.thumbnail((420, 100))
            estado["logo_ref"] = ImageTk.PhotoImage(imagem)
            tk.Label(esquerda, image=estado["logo_ref"], bg=HDR_BG).pack(
                anchor="w", padx=(5, 0), pady=(15, 0)
            )
        else:
            tk.Label(
                esquerda,
                text="pypiman",
                bg=HDR_BG,
                fg=T_TITLE,
                font=("Helvetica", 24, "bold"),
            ).pack(anchor="w", padx=(5, 0), pady=(20, 0))
    except Exception:
        tk.Label(
            esquerda,
            text="pypiman",
            bg=HDR_BG,
            fg=T_TITLE,
            font=("Helvetica", 24, "bold"),
        ).pack(anchor="w", padx=(5, 0), pady=(20, 0))

    botoes = tk.Frame(interno, bg=HDR_BG)
    botoes.pack(side="right")

    tk.Button(
        botoes,
        text="Exportar CSV",
        command=exportar_csv,
        bg=PRI,
        fg="white",
        activebackground=PRI2,
        activeforeground="white",
        relief="flat",
        bd=0,
        font=("Helvetica", 11, "bold"),
        cursor="hand2",
        padx=18,
        pady=10,
    ).pack(side="right", padx=(8, 0))

    tk.Button(
        botoes,
        text="Exportar Relatório",
        command=exportar_relatorio,
        bg=PRI,
        fg="white",
        activebackground=PRI2,
        activeforeground="white",
        relief="flat",
        bd=0,
        font=("Helvetica", 11, "bold"),
        cursor="hand2",
        padx=18,
        pady=10,
    ).pack(side="right")

def criar_card_upload(parent):
    card = tk.Frame(
        parent,
        bg=CARD,
        highlightbackground=BORDER,
        highlightthickness=1,
        bd=0,
        height=170,
    )
    card.pack(fill="x", pady=(0, 12))
    card.pack_propagate(False)

    titulo = tk.Label(
        card,
        text="IMPORTAÇÃO",
        bg=CARD,
        fg=T_TITLE,
        font=("Helvetica", 13, "bold"),
    )
    titulo.pack(pady=(18, 8))

    estado["lbl_arquivo"] = tk.Label(
        card,
        text="Selecione um arquivo Python/requirements ou uma pasta do projeto",
        bg=CARD,
        fg=T_MID,
        font=("Helvetica", 10),
    )
    estado["lbl_arquivo"].pack(pady=(0, 14))

    botoes = tk.Frame(card, bg=CARD)
    botoes.pack()

    tk.Button(
        botoes,
        text="Analisar Arquivo",
        command=analisar_arquivo,
        bg=PRI,
        fg="white",
        activebackground=PRI2,
        activeforeground="white",
        relief="flat",
        bd=0,
        font=("Helvetica", 11, "bold"),
        cursor="hand2",
        padx=18,
        pady=10,
    ).pack(side="left", padx=8)

    tk.Button(
        botoes,
        text="Analisar Projeto",
        command=analisar_projeto,
        bg=PRI,
        fg="white",
        activebackground=PRI2,
        activeforeground="white",
        relief="flat",
        bd=0,
        font=("Helvetica", 11, "bold"),
        cursor="hand2",
        padx=18,
        pady=10,
    ).pack(side="left", padx=8)

def criar_card_metrica(parent, titulo):
    card = tk.Frame(
        parent,
        bg=CARD,
        highlightbackground=BORDER,
        highlightthickness=1,
        bd=0,
        height=90,
    )
    card.pack(side="left", expand=True, fill="x", padx=6)
    card.pack_propagate(False)

    interno = tk.Frame(card, bg=CARD)
    interno.pack(fill="both", expand=True, padx=14, pady=10)

    esquerda = tk.Frame(interno, bg=CARD)
    esquerda.pack(side="left", fill="both", expand=True)

    tk.Label(
        esquerda,
        text=titulo,
        bg=CARD,
        fg=T_MAIN,
        font=("Helvetica", 11),
    ).pack(anchor="w", pady=(14, 0))

    direita = tk.Frame(interno, bg=CARD)
    direita.pack(side="right", fill="y")

    numero = tk.Label(
        direita,
        text="0",
        bg=CARD,
        fg=T_TITLE,
        font=("Helvetica", 24, "bold"),
    )
    numero.pack(anchor="e", pady=(10, 0))

    return numero

def criar_linha_metricas(parent):
    linha1 = tk.Frame(parent, bg=BG)
    linha1.pack(fill="x", pady=(0, 12))

    estado["val_total"] = criar_card_metrica(linha1, "Total")
    estado["val_declared"] = criar_card_metrica(linha1, "Declared")
    estado["val_ghost"] = criar_card_metrica(linha1, "Ghost")
    estado["val_zombie"] = criar_card_metrica(linha1, "Zombie")

    linha2 = tk.Frame(parent, bg=BG)
    linha2.pack(fill="x", pady=(0, 12))

    estado["val_missing"] = criar_card_metrica(linha2, "Missing")
    estado["val_unused"] = criar_card_metrica(linha2, "Unused")

def criar_filtros(parent):
    area = tk.Frame(parent, bg=BG, height=56)
    area.pack(fill="x")
    area.pack_propagate(False)

    linha = tk.Frame(area, bg=BG)
    linha.pack(fill="both", expand=True, padx=16, pady=6)

    centro = tk.Frame(linha, bg=BG)
    centro.pack(expand=True)

    definicoes = [
        ("Todos (0)", "todos"),
        ("Declared (0)", "declared"),
        ("Ghost (0)", "ghost"),
        ("Zombie (0)", "zombie"),
        ("Missing (0)", "missing"),
        ("Unused (0)", "unused"),
    ]

    for texto, chave in definicoes:
        botao = tk.Button(
            centro,
            text=texto,
            bg=BG,
            fg=T_MID,
            activebackground=BG,
            activeforeground=T_TITLE,
            relief="flat",
            bd=0,
            cursor="hand2",
            font=("Helvetica", 12),
            padx=14,
            pady=8,
            command=lambda c=chave: aplicar_filtro(c),
        )
        botao.pack(side="left", padx=6)
        estado["botoes_filtro"][chave] = botao

def criar_secao_tabela(parent):
    painel = tk.Frame(parent, bg=BG)
    painel.pack(fill="both", expand=True)

    barra = tk.Frame(painel, bg=BG, height=55)
    barra.pack(fill="x")
    barra.pack_propagate(False)

    tk.Label(
        barra,
        text="Resultados da Análise",
        bg=BG,
        fg=T_TITLE,
        font=("Helvetica", 13, "bold"),
    ).pack(anchor="w", padx=14, pady=(10, 0))

    card = tk.Frame(
        painel,
        bg=BG,
        highlightbackground="#6A728A",
        highlightthickness=1,
        bd=0,
    )
    card.pack(fill="both", expand=True)

    criar_filtros(card)

    tk.Frame(card, bg="#6A728A", height=1).pack(fill="x")

    frame_tabela = tk.Frame(card, bg=BG)
    frame_tabela.pack(fill="both", expand=True)
    tk.Frame(frame_tabela, bg="#243A69", height=1).pack(fill="x", side="top")

    interno = tk.Frame(frame_tabela, bg=BG)
    interno.pack(fill="both", expand=True)

    colunas = ("nome", "status")
    estado["tree"] = ttk.Treeview(
        interno,
        columns=colunas,
        show="headings",
        style="T.Treeview",
    )

    cabecalhos = {
        "nome": "DEPENDÊNCIA",
        "status": "STATUS",
    }

    larguras = {
        "nome": 420,
        "status": 180,
    }

    for coluna in colunas:
        estado["tree"].heading(coluna, text=cabecalhos[coluna], anchor="center")
        estado["tree"].column(coluna, width=larguras[coluna], anchor="center")

    estado["tree"].tag_configure("r", background=BG, foreground=T_MAIN)

    scrollbar = ttk.Scrollbar(
        interno,
        orient="vertical",
        command=estado["tree"].yview,
        style="Vertical.TScrollbar",
    )

    estado["tree"].configure(yscrollcommand=scrollbar.set)
    estado["tree"].pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    aplicar_filtro("todos")

def construir_interface():
    root = estado["root"]

    wrapper = tk.Frame(root, bg=BG)
    wrapper.pack(fill="both", expand=True)

    criar_cabecalho(wrapper)

    corpo = tk.Frame(wrapper, bg=BG)
    corpo.pack(fill="both", expand=True, padx=20, pady=14)

    criar_card_upload(corpo)
    criar_linha_metricas(corpo)
    criar_secao_tabela(corpo)

def iniciar_gui():
    estado["root"] = tk.Tk()
    estado["root"].title("pypiman")
    estado["root"].geometry("1180x760")
    estado["root"].minsize(980, 700)
    estado["root"].configure(bg=BG)

    configurar_estilo()
    construir_interface()
    atualizar_label_caminho()
    estado["root"].mainloop()

if __name__ == "__main__":
    iniciar_gui()
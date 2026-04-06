import os
import sys
import csv
import subprocess
import tkinter as tk
import tempfile
from py_pip_man.gui.relatorio_pdf import gerar_relatorio_pdf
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

LOGO_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "logo.png"))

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

def abrir_arquivo(caminho):
    """Abre um arquivo no programa padrão do sistema operacional."""
    try:
        if sys.platform == "win32":
            os.startfile(caminho)
        elif sys.platform == "darwin":
            subprocess.call(["open", caminho])
        else:
            subprocess.call(["xdg-open", caminho])
    except OSError as erro:
        messagebox.showerror("Erro ao abrir arquivo", str(erro))

def obter_itens(resultado, chave):
    """
    Retorna uma lista de itens de uma determinada categoria do resultado da análise.

    Esta função é robusta a diferentes formatos de retorno do coordinator, aceitando:
    - Dicionários no formato: {"chave": {"items": [...]}}
    - Listas diretas: {"chave": [...]}
    - Variações de chave com "_" ou "-"

    Parâmetros:
        resultado (dict): Dicionário retornado pelo coordinator.
        chave (str): Nome da categoria a ser extraída.

    Retorno:
        list: Lista de itens da categoria ou lista vazia caso não exista.
    """
    bloco = resultado.get(chave)

    if bloco is None:
        if "_" in chave:
            bloco = resultado.get(chave.replace("_", "-"))
        elif "-" in chave:
            bloco = resultado.get(chave.replace("-", "_"))

    if isinstance(bloco, dict):
        itens = bloco.get("items", [])
        if isinstance(itens, list):
            return itens

    if isinstance(bloco, list):
        return bloco

    return []

def extrair_nome_item(item):
    """Extrai o nome de um item, independentemente do formato."""
    if isinstance(item, dict):
        return item.get("name", item.get("nome", "-"))
    return str(item)

def montar_linhas_tabela(resultado: dict) -> list:
    """
    Constrói a lista de linhas que será exibida na tabela da interface.

    Cada linha contém o nome da dependência e seu status
    (declared, ghost, zombie, missing, unused).

    Parâmetros:
        resultado (dict): Resultado retornado pela análise.

    Retorno:
        list: Lista de dicionários no formato:
              {"nome": str, "status": str}
    """
    linhas = []

    categorias = [
        ("declared_dependencies", "declared"),
        ("ghost_dependencies", "ghost"),
        ("zombie_dependencies", "zombie"),
        ("missing_dependencies", "missing"),
        ("unused_dependencies", "unused"),
    ]

    for chave, status in categorias:
        for item in obter_itens(resultado, chave):
            linhas.append({
                "nome": extrair_nome_item(item),
                "status": status,
            })

    linhas.sort(key=lambda item: (item["status"], item["nome"]))
    return linhas

def calcular_contadores(resultado: dict) -> dict:
    """
    Calcula as métricas de dependências para exibição nos cards da interface.

    Parâmetros:
        resultado (dict): Resultado da análise.

    Retorno:
        dict: Dicionário com contagem de cada tipo de dependência:
              {
                  "todos": int,
                  "declared": int,
                  "ghost": int,
                  "zombie": int,
                  "missing": int,
                  "unused": int
              }
    """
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

def filtrar_linhas(linhas: list, filtro: str) -> list:
    """Filtra as linhas conforme o filtro selecionado."""
    if filtro == "todos":
        return linhas
    return [linha for linha in linhas if linha["status"] == filtro]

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
    """
    Exporta os resultados da análise para um arquivo CSV.

    O arquivo é aberto automaticamente após a geração.
    Exibe aviso caso não existam dados para exportação.
    """
    if not estado["linhas_tabela"]:
        messagebox.showwarning("Exportar CSV", "Não há dados para exportar.")
        return

    try:
        pasta_temp = tempfile.gettempdir()
        caminho = os.path.join(pasta_temp, "resultado_dependencias.csv")

        with open(caminho, "w", encoding="utf-8", newline="") as arquivo:
            writer = csv.writer(arquivo, delimiter=";")
            writer.writerow(["dependencia", "status"])
            for linha in estado["linhas_tabela"]:
                writer.writerow([linha["nome"], linha["status"]])

        abrir_arquivo(caminho)

    except OSError as erro:
        messagebox.showerror("Erro ao exportar CSV", str(erro))

def exportar_relatorio():
    """
    Gera um relatório em PDF com os dados da análise e abre automaticamente.

    Inclui:
    - Informações da análise
    - Contadores de dependências
    - Lista detalhada
    - Informações do grafo (se disponível)

    Exibe mensagens de erro em caso de falha na geração.
    """
    if not estado["resultado"]:
        messagebox.showwarning("Exportar Relatório", "Não há dados para exportar.")
        return

    try:
        contadores = calcular_contadores(estado["resultado"])

        nome_analisado = "---"
        if estado["caminho_analisado"]:
            nome_analisado = os.path.basename(estado["caminho_analisado"])

        dados_relatorio = {
            "tipo_analise": estado["tipo_analise"] or "---",
            "nome_analisado": nome_analisado,
            "caminho_analisado": estado["caminho_analisado"] or "---",
            "contadores": contadores,
            "linhas": estado["linhas_tabela"],
            "grafo": estado["graph"],
        }

        pasta_temp = tempfile.gettempdir()
        caminho_pdf = os.path.join(pasta_temp, "relatorio_dependencias.pdf")

        gerar_relatorio_pdf(caminho_pdf, LOGO_PATH, dados_relatorio)

        abrir_arquivo(caminho_pdf)

    except OSError as erro:
        messagebox.showerror("Erro ao exportar relatório", str(erro))
    except ValueError as erro:
        messagebox.showerror("Erro nos dados do relatório", str(erro))

def processar_retorno_analise(graph, resultado: dict, caminho: str, tipo: str):
    """
    Processa o retorno da análise e atualiza o estado global e a interface gráfica.

    Essa função centraliza a integração entre a camada de análise (coordinator)
    e a GUI, preparando os dados para exibição.

    Parâmetros:
        graph: Grafo de dependências retornado pela análise.
        resultado (dict): Resultado da análise.
        caminho (str): Caminho do arquivo ou projeto analisado.
        tipo (str): Tipo de análise ("arquivo" ou "projeto").
    """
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
    """
    Abre um seletor de arquivos e executa a análise de um único arquivo.

    Utiliza a função analyze_file do coordinator e trata possíveis erros
    de leitura e inconsistência de dados retornados.
    """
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

    except ValueError as erro:
        messagebox.showerror("Erro na análise", str(erro))
    except OSError as erro:
        messagebox.showerror("Erro ao ler arquivo", str(erro))

def analisar_projeto():
    """
    Seleleciona e xecuta a análise de um projeto completo.

    Utiliza a função analyze_project do coordinator e trata possíveis erros
    de leitura e inconsistência de dados retornados.
    """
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

    except ValueError as erro:
        messagebox.showerror("Erro na análise", str(erro))
    except OSError as erro:
        messagebox.showerror("Erro ao ler projeto", str(erro))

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

    try:
        if Image is not None and ImageTk is not None and os.path.exists(LOGO_PATH):
            imagem = Image.open(LOGO_PATH)
            imagem.thumbnail((420, 100))
            estado["logo_ref"] = ImageTk.PhotoImage(imagem)
            tk.Label(esquerda, image=estado["logo_ref"], bg=HDR_BG).pack(
                anchor="w", padx=(5, 0), pady=(15, 0)
            )
        else:
            tk.Label(
                esquerda,
                text="pypipman",
                bg=HDR_BG,
                fg=T_TITLE,
                font=("Helvetica", 24, "bold"),
            ).pack(anchor="w", padx=(5, 0), pady=(20, 0))
    except OSError:
        tk.Label(
            esquerda,
            text="pypipman",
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
    """
    Inicializa e executa a interface gráfica da aplicação.

    Configura a janela principal, estilos e componentes da GUI.
    """
    estado["root"] = tk.Tk()
    estado["root"].title("pypipman")
    estado["root"].geometry("1180x760")
    estado["root"].minsize(980, 700)
    estado["root"].configure(bg=BG)

    configurar_estilo()
    construir_interface()
    atualizar_label_caminho()
    estado["root"].mainloop()

if __name__ == "__main__":
    iniciar_gui()
  
import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm


def desenhar_cabecalho_pdf(pdf, largura, altura, logo_path):
    """
    Desenha o cabeçalho do relatório PDF.

    Inclui:
    - Logo à esquerda (caso exista e seja válida)
    - Título do relatório à direita
    - Linha separadora inferior

    Parâmetros:
        pdf (canvas.Canvas): Objeto PDF do reportlab.
        largura (float): Largura da página.
        altura (float): Altura da página.
        logo_path (str): Caminho da imagem da logo.
    """
    logo_desenhada = False

    x_logo = 18 * mm
    y_logo = altura - 30 * mm
    largura_logo = 42 * mm
    altura_logo = 16 * mm

    if logo_path and os.path.exists(logo_path):
        try:
            pdf.drawImage(
                logo_path,
                x_logo,
                y_logo,
                width=largura_logo,
                height=altura_logo,
                preserveAspectRatio=True,
            )
            logo_desenhada = True
        except OSError:
            logo_desenhada = False

    if not logo_desenhada:
        pdf.setFont("Helvetica-Bold", 18)
        pdf.drawString(18 * mm, altura - 20 * mm, "pypiman")

    pdf.setFillColorRGB(0, 0, 0)
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawRightString(
        largura - 18 * mm,
        altura - 20 * mm,
        "Relatório"
    )

    pdf.setLineWidth(0.8)
    pdf.line(
        18 * mm,
        altura - 38 * mm,
        largura - 18 * mm,
        altura - 38 * mm
    )


def desenhar_rodape_pdf(pdf, largura):
    """
    Desenha o rodapé do relatório PDF.

    Inclui:
    - Data e hora de geração
    - Nome da ferramenta
    - Linha separadora superior

    Parâmetros:
        pdf (canvas.Canvas): Objeto PDF do reportlab.
        largura (float): Largura da página.
    """
    data_geracao = datetime.now().strftime("%d/%m/%Y às %H:%M:%S")

    pdf.setLineWidth(0.5)
    pdf.line(18 * mm, 18 * mm, largura - 18 * mm, 18 * mm)

    pdf.setFont("Helvetica-Oblique", 9)
    pdf.drawString(18 * mm, 13 * mm, f"Emitido em: {data_geracao}")
    pdf.drawRightString(largura - 18 * mm, 13 * mm, "PyPipMan - Dependency Report")


def quebrar_texto(texto, tamanho_maximo):
    """
    Divide um texto longo em múltiplas linhas com base em um tamanho máximo.

    Parâmetros:
        texto (str): Texto a ser dividido.
        tamanho_maximo (int): Número máximo de caracteres por linha.

    Retorno:
        list: Lista de strings representando as linhas quebradas.
    """
    palavras = str(texto).split()
    linhas = []
    linha_atual = ""

    for palavra in palavras:
        teste = palavra if not linha_atual else f"{linha_atual} {palavra}"
        if len(teste) <= tamanho_maximo:
            linha_atual = teste
        else:
            if linha_atual:
                linhas.append(linha_atual)
            linha_atual = palavra

    if linha_atual:
        linhas.append(linha_atual)

    return linhas


def escrever_bloco_texto(pdf, x, y, texto, tamanho_maximo=90, espacamento=6):
    """
    Escreve um bloco de texto no PDF com quebra automática de linha.

    Parâmetros:
        pdf (canvas.Canvas): Objeto PDF.
        x (float): Posição horizontal inicial.
        y (float): Posição vertical inicial.
        texto (str): Texto a ser escrito.
        tamanho_maximo (int): Tamanho máximo por linha.
        espacamento (int): Espaçamento entre linhas (em mm).

    Retorno:
        float: Nova posição vertical (y) após escrever o texto.
    """
    linhas = quebrar_texto(texto, tamanho_maximo)

    for linha in linhas:
        pdf.drawString(x, y, linha)
        y -= espacamento * mm

    return y


def iniciar_nova_pagina_tabela(pdf, largura, altura, logo_path):
    """
    Cria uma nova página no PDF para continuação da tabela.

    Redesenha:
    - Cabeçalho da página
    - Cabeçalho da tabela

    Parâmetros:
        pdf (canvas.Canvas): Objeto PDF.
        largura (float): Largura da página.
        altura (float): Altura da página.
        logo_path (str): Caminho da logo.

    Retorno:
        float: Nova posição vertical inicial da tabela.
    """
    desenhar_rodape_pdf(pdf, largura)
    pdf.showPage()
    desenhar_cabecalho_pdf(pdf, largura, altura, logo_path)

    y = altura - 45 * mm

    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(18 * mm, y, "DEPENDÊNCIA")
    pdf.drawString(120 * mm, y, "STATUS")
    y -= 4 * mm

    pdf.setLineWidth(0.4)
    pdf.line(18 * mm, y, largura - 18 * mm, y)
    y -= 6 * mm

    pdf.setFont("Helvetica", 10)
    return y


def desenhar_tabela_pdf(pdf, largura, altura, y, linhas, logo_path):
    """
    Desenha a tabela de dependências no PDF.

    Cada linha contém:
    - Nome da dependência
    - Status (DECLARED, GHOST, etc.)

    Faz paginação automática caso o conteúdo ultrapasse o limite da página.

    Parâmetros:
        pdf (canvas.Canvas): Objeto PDF.
        largura (float): Largura da página.
        altura (float): Altura da página.
        y (float): Posição vertical inicial.
        linhas (list): Lista de dependências.
        logo_path (str): Caminho da logo.

    Retorno:
        float: Nova posição vertical após desenhar a tabela.
    """
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(18 * mm, y, "Detalhamento das Dependências")
    y -= 8 * mm

    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(18 * mm, y, "DEPENDÊNCIA")
    pdf.drawString(120 * mm, y, "STATUS")
    y -= 4 * mm

    pdf.setLineWidth(0.4)
    pdf.line(18 * mm, y, largura - 18 * mm, y)
    y -= 6 * mm

    pdf.setFont("Helvetica", 10)

    for linha in linhas:
        nome = str(linha.get("nome", "-"))
        status = str(linha.get("status", "-")).upper()

        nome_quebrado = quebrar_texto(nome, 45)
        quantidade_linhas = max(len(nome_quebrado), 1)
        altura_linha = quantidade_linhas * 6 * mm

        if y - altura_linha < 30 * mm:
            y = iniciar_nova_pagina_tabela(pdf, largura, altura, logo_path)

        y_linha = y
        for parte in nome_quebrado:
            pdf.drawString(18 * mm, y_linha, parte)
            y_linha -= 6 * mm

        pdf.drawString(120 * mm, y, status)
        y -= altura_linha

    return y


def gerar_relatorio_pdf(caminho_pdf, logo_path, dados_relatorio):
    """
    Gera o relatório completo em PDF com base nos dados da análise.

    O relatório inclui:
    - Cabeçalho com logo
    - Informações da análise (tipo, nome, caminho)
    - Resumo com contadores de dependências
    - Tabela detalhada de dependências
    - Informações do grafo (se disponível)
    - Rodapé com data de geração

    Parâmetros:
        caminho_pdf (str): Caminho onde o PDF será salvo.
        logo_path (str): Caminho da imagem da logo.
        dados_relatorio (dict): Dicionário contendo:
            - tipo_analise (str)
            - nome_analisado (str)
            - caminho_analisado (str)
            - contadores (dict)
            - linhas (list)
            - grafo (opcional)

    Retorno:
        None
    """
    pdf = canvas.Canvas(caminho_pdf, pagesize=A4)
    largura, altura = A4

    desenhar_cabecalho_pdf(pdf, largura, altura, logo_path)

    y = altura - 55 * mm

    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(18 * mm, y, "Informações da Análise")
    y -= 8 * mm

    pdf.setFont("Helvetica", 11)
    pdf.drawString(
        18 * mm,
        y,
        f"Tipo de análise: {dados_relatorio.get('tipo_analise', '---')}"
    )
    y -= 7 * mm

    pdf.drawString(
        18 * mm,
        y,
        f"Projeto/Arquivo analisado: {dados_relatorio.get('nome_analisado', '---')}"
    )
    y -= 7 * mm

    y = escrever_bloco_texto(
        pdf,
        18 * mm,
        y,
        f"Caminho analisado: {dados_relatorio.get('caminho_analisado', '---')}",
        tamanho_maximo=85,
        espacamento=6
    )

    y -= 4 * mm

    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(18 * mm, y, "Resumo")
    y -= 8 * mm

    pdf.setFont("Helvetica", 11)

    contadores = dados_relatorio.get("contadores", {})

    resumo = [
        f"Total de dependências: {contadores.get('todos', 0)}",
        f"Declared: {contadores.get('declared', 0)}",
        f"Ghost: {contadores.get('ghost', 0)}",
        f"Zombie: {contadores.get('zombie', 0)}",
        f"Missing: {contadores.get('missing', 0)}",
        f"Unused: {contadores.get('unused', 0)}",
    ]

    for linha in resumo:
        pdf.drawString(18 * mm, y, linha)
        y -= 6 * mm

    y -= 6 * mm

    linhas = dados_relatorio.get("linhas", [])
    y = desenhar_tabela_pdf(pdf, largura, altura, y, linhas, logo_path)

    grafo = dados_relatorio.get("grafo")
    if grafo is not None:
        y -= 8 * mm

        if y < 40 * mm:
            desenhar_rodape_pdf(pdf, largura)
            pdf.showPage()
            desenhar_cabecalho_pdf(pdf, largura, altura, logo_path)
            y = altura - 45 * mm

        pdf.setFont("Helvetica-Bold", 13)
        pdf.drawString(18 * mm, y, "Informações do Grafo")
        y -= 8 * mm

        pdf.setFont("Helvetica", 11)

        try:
            nos = grafo.number_of_nodes()
            arestas = grafo.number_of_edges()
            pdf.drawString(18 * mm, y, f"Número de nós: {nos}")
            y -= 6 * mm
            pdf.drawString(18 * mm, y, f"Número de arestas: {arestas}")
        except AttributeError:
            pdf.drawString(18 * mm, y, "Informações do grafo indisponíveis.")

    desenhar_rodape_pdf(pdf, largura)
    pdf.save()
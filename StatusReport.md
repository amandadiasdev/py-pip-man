<p align="center">
    <img src="./docs/img/DevTeamPy.jpeg" alt="DevTeamPy Logo" width="200" height="200" />
    <h3 align="center">DevTeamPy Status Report</h3>
    <p align="center">🚀 O melhor time de Resolução de Problemas III 🚀</p>
    <p align="center"><a href="#" target="_blank">Projeto 1</a> &#183;
    <a href="#" target="_blank">Projeto 2</a> &#183;
    <a href="#" target="_blank">Projeto 3</a> &#183;
    <a href="#" target="_blank">Projeto 4</a></p>
</p>

---

# Projeto 1

<details>
<summary>Informações do projeto</summary>

Projetos Python acumulam dependências ao longo do tempo, e é comum que bibliotecas fiquem desatualizadas, sem uso ou com vulnerabilidades conhecidas.

O objetivo deste projeto é desenvolver uma ferramenta que:
1. Analise arquivos de configuração de dependências (pyproject.toml ou requirements.txt) e o código-fonte do projeto.
2. Cruze as dependências declaradas com os imports reais encontrados no código-fonte.
3. Identifique três situações:
    a) Dependências declaradas mas não utilizadas no código (dependências "zumbis").
    b) Imports usados no código mas não declarados como dependências (dependências "fantasmas").
    c) Dependências com versões desatualizadas.

A checagem de versões deve ser feita consultando o repositório PyPI para verificar a versão mais recente disponível. O sistema deve permitir que o usuário configure arquivos e diretórios a serem ignorados (e.g., tests/, docs/), de modo que a análise foque somente no código principal do projeto-alvo.

A ferramenta deve:

1. Gerar um relatório estruturado, em interface gráfica, que indique:
    a) Total de dependências
        - Lista de dependências
        - Quantidade
        - Tamanho
        - Idade (data atual - data de lançamento da versão usada)
    b) Dependências zumbis
        - Lista de dependências
        - Quantidade
        - Tamanho
        - Idade (data atual - data de lançamento da versão usada)
    c) Dependências fantasmas
        - Lista de dependências
        - Quantidade
        - Tamanho
        - Idade (data atual - data de lançamento da versão usada)

2. Permitir exportar um relatório para acompanhamento ao longo do tempo. O relatório deve:
    a) Ser visualizável em interface gráfica
    b) Ser exportável em CSV

Histórias de Usuário
01. Como desenvolvedor, quero selecionar um projeto Python apontando para o diretório do código, para que a ferramenta analise as dependências e os imports.
02. Como desenvolvedor, quero que a ferramenta ignore arquivos e diretórios configurados (e.g., tests/, docs/), para focar na análise do código principal.
03. Como desenvolvedor, que a ferramenta cruze as dependências declaradas com os imports encontrados no código, para identificar dependências que são declaradas mas não usadas (dependências zumbis).
04. Como desenvolvedor, quero que a ferramenta identifique imports usados no código mas não declarados como dependências, para evitar falhas em outros ambientes (dependências fantasmas).
05. Como desenvolvedor, quero que a ferramenta consulte uma fonte de dados externa (i.e., PyPI) para verificar se as dependências usadas no projeto estão desatualizadas, para avaliar a necessidade de atualizações.
06. Como desenvolvedor, quero visualizar um relatório estruturado em interface gráfica com indicadores sobre as dependências para entender rapidamente a saúde do projeto. Quero que o relatório inclua, no mínimo, estatísticas do número de dependências, tamanho e idade das dependências, com informações estratificadas por categoria (total, zumbis, fantasmas, desatualizadas).
07. Como desenvolvedor, quero exportar o relatório das dependências do projeto em formato CSV, para acompanhar a evolução ao longo do tempo e realizar análises complementares.

Regras de Implementação
01. O projeto deve ser implementado em Python, utilizando o paradigma de programação procedural.
02. A análise de dependências deve ser feita através da varredura dos arquivos de configuração (e.g., pyproject.toml e requirements.txt) e do código-fonte (arquivos .py) do projeto.
03. A consulta de versões de dependências deve ser feita utilizando a API pública do PyPI (https://pypi.org/pypi/NOME_DA_DEPENDENCIA/json).
04. A configuração do projeto (diretório raiz, exclusões) deve ser feita através de interface gráfica.
05. O projeto deve ser implementado de forma modular, com funções e módulos separados de acordo com as responsabilidades de cada parte do sistema.

Dicas de Implementação
01. Utilize ferramentas como uv (https://uv.pypa.io/) ou Poetry (https://python-poetry.org/) para gestão de ambiente virtual e dependências do sistema.
02. Explore bibliotecas do Python como Streamlit (http://streamlit.io/) e Gradio (https://gradio.app/) para criar a interface gráfica.
03. Use módulos de leitura de arquivos ou manipulação de código nativos do Python para gerenciar o código-fonte do projeto de entrada cujas dependências serão analisadas.

Conceitos-Chave
01. Dependências de software.
02. Gerenciamento de ambientes virtuais e dependências.
03. Definição de interfaces gráficas.
04. Manipulação de arquivos.
05. Consumo de APIs externas.
06. Modularização de código.

</details>

<details>
<summary><h1>Semana 1: 16/03 -- 23/03</h1></summary>

Durante essa semana, a equipe dedicou-se em:
* Definir a metodologia de gestão do projeto;
* Entender os requisitos do sistema.
* Prototipar em alto nivel as funcionalidades identificadas.

## Gestão de projeto -- Definição de tarefas e planejamento

Inicialmente, a equipe se reuniu para estabelecer a disposição de trabalho baseado em suas proficiencias técnicas individuais. Diogo volutariou-se para estabelecer a posição de liderança, sem objeções. Conforme as sprints avançam, a escolha de lider de projeto pode sofrer alteração conforme a demanda dos membros da equipe. Além disso, foram definidas as funções prinicipais de cada membro baseado na afinidade. Para fins didáticos e de aperfeiçoamento pessoal, será aplicado uma metodologia de revezamento ponderado, onde a cada semana intercaladamente, alguns membros trocarão de função, permitindo conhecer o projeto de multiplas perspectivas. Dessa forma, a distribuição da carga de trabalho nessa sprint decorreu da seguinte forma:

| Função | Membros |
|-----------|-----------|
|Levantamento/Análise de Requisitos| ALL|
|Diagramação| Rafaela, Vitória|
|Prototipação (Toolkit)| Roger, Diogo|
|Prototipação (GUI)| Amanda, Milena|
|Documentação| Diogo|

## Levantamento e análise de requisitos

Nessa sprint foram realizados os processos fundamentais de levantamento e análise de requisitos para identificar e projetar as funcionalidades exigidas. Essa etapa é fundamental pois diminui consideravelmente o risco de refatoração estrutural e possibilita entregas consistentes. Dessa forma, os seguintes requisitos foram estabelecidos:

### Requisitos funcionais:

| Requisito | Descrição |
|-----------|-----------|
|RF-1| O sistema deve identificar e listar as bibliotecas utilizadas em um código Python.|
|RF-2| O sistema deve alertar quando uma biblioteca é utilizada no código mas não é importada.|
|RF-3| O sistema deve informar quando uma biblioteca é importada mas não é utilizada|
|RF-4| O sistema deve alertar quando o conjunto de bibliotecas importadas e presented no arquivo de dependencias não é o mesmo.|
|RF-4| O sistema deve alertar quando bibliotecas estão desatualizadas.|

### Requisitos não-funcionais

| Requisito | Descrição |
|-----------|-----------|
|RNF-1| A interface deve ser simples e com informações distribuídas homogeneamente.|
|RNF-2| O sistema deve ser padronizado facilitando o uso entre interface gráfica e linha de comando.|

### Diagramação

![Fluxograma](./)

## Prototipação -- Top-Down

A partir dos requisitos elicitados iniciou-se o desenvolvimento de uma casca do projeto, definindo as funcionalidades básicas e suas principais sub-rotinas associadas. Cada funcionalidade principal do sistema foi definida como um módulo, que por sua vez possui multiplas funções de cunho semelhantes. 

**Modulos do sistema:**

<!-- * Identificação de  -->
* APIWrapper: Para acessar informações das bibliotecas via API.
* DependencyManager: Processa arquivos `requirements.txt` e `.toml`.
* SintaxCheck: Busca por dependencias fantasma e zumbi em códigos Python.
* API: Usando FastAPI.
* GUI: Interface Gráfica.
* AuxFunctions: Funções sem módulo especifico.

---

## SintaxCheck

```python
"""
This module is responsible for handling ASM instances and identify module usage and imports.
"""

from typing import Callable, List

def extract_tokens(patterns: dict, processing_function: Callable) -> ast, dict:
    """
    Identifies, classify and treat regex patterns on a document.

    Args:
        patterns (dict): Regex patterns and their respective labels.
        processing_function (Callable, optional): Function that processes tokens on demand.

    Returns:
        ast: Tree containing the identified patterns.
        dict: Observations and aditional information.
    """
    pass

def process_token(current_token, asm) -> any:
    """
    Takes the current token and the current ASM tree, processing nodes on demand.

    Args:
        current_token (str): Token being read.
        asm: Current tree structure.

    Returns: 
        any: Structure contaning aditional information.
    """
    pass

def find_inconsistences(asm, observations: dict = None) -> dict:
    """
    Identifies the isolated nodes (unused or unimported modules)

    Args:
        asm (asm): Tree that contains the import files.
        observations (dict, optional): Additional information provided by the process_token function.

    Returns:
        dict: Inconsistences and further details. 

    """
    pass

def get_nodes_by_label(asm, label: str):
    pass

def join_ast_by_attr(ast, ast2, attribute) -> asm:
    pass

def check_imported_libraries(asm, library_names: List[str]) -> List[str]:
    """
    Check if a list of libraries is imported in a python code.

    Args:
        asm (asm): Tree that contains the import files.
        library_names (List[str]): Name of the libraries to check.

    Returns:
        List[str]: Returns the libraries that are not present in the list of the imported libraries.
    """
    pass

def sintax_check(filename: str, patterns: dict) -> dict:
    """
    Finds incoscistences in the code:
    * Ghost dependencies
    * Zombie dependecies 

    Args:
        filename: Name of the file to analyze
        patterns: Label and RegEx to search in the file.

    Return:
        dict: Inconcsistences found in the file.
    """
    imports_regex = ""
    usage_regex = ""

    patterns = {
        "import": "" # Regex pattern for imports (import pandas, from edge_sim_py import )
        "usage": "" # Regex pattern for usage (e.g. BaseHeuristic, function_that_was_imported, float)
    }

    asm_tree, observations = extract_tokens(patterns, process_token)

    inconsistences = find_inconsistences(asm_tree, observations)

    return inconsistences
```

---

## APIWrapper

```python

from pip_lib_man.api_wrapper import *

def get_lib_info(lib_name: str) -> dict:
    """
    Provide detailed informations about the library, including last version and dependencies.

    Args:
        lib_name (str): Name of the library

    Returns:
        dict: Contains the information orgazined as provided via API

    """
    pass

def main():
    pass

```

---

## DependencyManager: 

```python
"""
TODO
"""

from pip_lib_man.api_wrapper import *
from pip_lib_man.sintax_checker import *

def process_dependencies(current_token: str, ast) -> any:
    # At some moment uses api_wrapper to obtain information

def dependency_manager(code_filename: str, dependencies_filename: str):

    if file_format(filename) == "txt":
        dependency_patterns = {}
    elif file_format(filename) == "pytml":
        dependency_patterns = {}
    else:
        raise ValueError("...")
    
    dependency_ast, dependency_observations = extract_tokens(dependencies_filename, dependency_patterns, process_dependencies)

    code_ast, code_observations = extract_tokens(code_filename, code_patterns, process_token)

    dependency_nodes = get_nodes_by_label(dependency_ast, "dependency")
    dependency_names = [ d.name for d in dependency_nodes]
    # join_ast_by_attr(dependency_ast, code_ast, "name")

    unused_libraries = check_imported_libraries(code_ast, dependency_names)

    return unused_libraries
```

</details>

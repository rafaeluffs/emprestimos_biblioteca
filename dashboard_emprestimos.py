import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import os
from datetime import datetime
import glob

# Vamos configurar o visual dos nossos gráficos para ficarem bonitos e consistentes
# Usando um fundo com grade branca que facilita a leitura
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (15, 10)
plt.rcParams['font.size'] = 10

def carregar_dados():
    """Busca todos os arquivos de empréstimos e junta tudo em um único lugar"""
    # Procurar todos os arquivos Excel que começam com "emprestimos_"
    arquivos = glob.glob('emprestimos_*.xlsx')
    dfs = []
    
    # Para cada arquivo encontrado, vamos tentar ler
    for arquivo in sorted(arquivos):
        try:
            df = pd.read_excel(arquivo)
            # Se o arquivo não tiver uma coluna de ano, vamos pegar o ano do nome do arquivo
            # Por exemplo, se o arquivo se chama "emprestimos_2024.xlsx", pegamos o 2024
            if 'ano' not in df.columns.str.lower():
                ano = arquivo.split('_')[1].split('.')[0]
                df['ano'] = int(ano)
            dfs.append(df)
        except Exception as e:
            print(f"Erro ao ler {arquivo}: {e}")
    
    # Se conseguimos ler pelo menos um arquivo, juntamos tudo
    if dfs:
        df_completo = pd.concat(dfs, ignore_index=True)
        return df_completo
    return None

def preparar_dados(df):
    """Organiza os dados para que possamos trabalhar com eles facilmente"""
    # Primeiro, vamos padronizar os nomes das colunas para minúsculas e sem espaços
    # Isso evita problemas se alguém escreveu "Data Empréstimo" ou "data_emprestimo"
    df.columns = df.columns.str.lower().str.strip().str.replace(' ', '_')
    
    # Agora vamos tentar encontrar as colunas que precisamos
    colunas = df.columns.tolist()
    
    # Procurando a coluna que tem a data do empréstimo
    # Pode ter vários nomes diferentes, então vamos tentar vários
    col_data = None
    possiveis_datas = ['data', 'date', 'data_emprestimo', 'dataemprestimo', 'data_retirada', 
                       'data_retirada_emprestimo', 'dt', 'datetime']
    for col in colunas:
        for possivel in possiveis_datas:
            if possivel in col:
                col_data = col
                break
        if col_data:
            break
    
    # Se ainda não encontramos, vamos olhar o tipo de dado da coluna
    # Se for uma data mesmo, vamos usar ela
    if not col_data:
        for col in colunas:
            if df[col].dtype == 'datetime64[ns]' or 'data' in col or 'date' in col:
                col_data = col
                break
    
    # Agora vamos procurar a coluna que tem o nome da pessoa que fez o empréstimo
    col_pessoa = None
    possiveis_pessoas = ['pessoa', 'usuario', 'user', 'nome', 'pessoa_emprestimo', 
                         'cliente', 'beneficiario', 'solicitante']
    for col in colunas:
        for possivel in possiveis_pessoas:
            if possivel in col:
                col_pessoa = col
                break
        if col_pessoa:
            break
    
    # Procurando a coluna que diz o tipo de material (livro, notebook, etc)
    # Preferimos a coluna "nome tipo obra" porque ela tem os nomes completos
    col_tipo = None
    # Primeiro tentamos encontrar especificamente "nome tipo obra"
    for col in colunas:
        if 'nome_tipo_obra' in col or 'nome tipo obra' in col.lower().replace(' ', '_'):
            col_tipo = col
            break
    
    # Se não encontramos, vamos tentar outras palavras que podem indicar o tipo
    if not col_tipo:
        possiveis_tipos = ['tipo', 'item', 'material', 'tipo_item', 'categoria', 'produto', 
                           'equipamento', 'descricao', 'nome_item']
        for col in colunas:
            for possivel in possiveis_tipos:
                if possivel in col:
                    col_tipo = col
                    break
            if col_tipo:
                break
    
    # Se encontramos uma coluna de data, vamos garantir que ela seja tratada como data
    # Isso permite fazer cálculos de tempo depois
    if col_data:
        try:
            df[col_data] = pd.to_datetime(df[col_data], errors='coerce')
        except:
            pass
    
    return df, col_data, col_pessoa, col_tipo

def preparar_dados_serie_temporal_notebooks_livros(df, col_tipo):
    """Organiza os dados para mostrar como notebooks e livros variaram ao longo dos anos"""
    if col_tipo is None:
        print("Erro: Coluna de tipo não encontrada!")
        return None
    
    # Vamos garantir que os valores de tipo sejam texto, não números
    if df[col_tipo].dtype != 'object':
        df[col_tipo] = df[col_tipo].astype(str)
    
    # Limpar os valores: remover espaços extras e colocar tudo em minúsculas
    # Isso ajuda a comparar depois (ex: "Livro" e "livro" viram a mesma coisa)
    df[col_tipo] = df[col_tipo].astype(str).str.strip()
    df['tipo_normalizado'] = df[col_tipo].str.lower()
    
    # Primeiro vamos identificar os notebooks
    # Precisamos fazer isso antes dos livros porque "notebook" contém a palavra "book"
    # Se procurarmos "book" primeiro, vamos pegar notebooks também!
    mask_notebooks = df['tipo_normalizado'].str.contains(
        r'^notebook|^notebooks|^laptop|^netbook', case=False, na=False, regex=True
    )
    
    # Agora identificamos os livros, mas excluímos explicitamente os notebooks
    # Usamos ^ no início para garantir que comece com "livro", não que contenha "book"
    # Assim não pegamos "notebook" por engano
    mask_livros = (df['tipo_normalizado'].str.contains(
        r'^livro|^livros', case=False, na=False, regex=True
    )) & (~mask_notebooks)  # Garantir que não seja notebook
    
    # Criamos uma nova coluna que classifica cada registro
    df['tipo_categoria'] = 'Outros'
    df.loc[mask_notebooks, 'tipo_categoria'] = 'Notebooks'
    df.loc[mask_livros, 'tipo_categoria'] = 'Livros'
    
    # Vamos trabalhar só com notebooks e livros, ignorando o resto
    df_filtrado = df[df['tipo_categoria'].isin(['Notebooks', 'Livros'])].copy()
    
    if df_filtrado.empty:
        print("Erro: Nenhum registro com Notebooks ou Livros encontrado!")
        print(f"Valores únicos na coluna '{col_tipo}':")
        print(df[col_tipo].value_counts().head(10))
        return None
    
    # Verificando se temos a informação do ano
    if 'ano' not in df_filtrado.columns:
        print("Erro: Coluna 'ano' não encontrada!")
        return None
    
    # Focando apenas no período que nos interessa: 2014 a 2024
    df_filtrado = df_filtrado[(df_filtrado['ano'] >= 2014) & (df_filtrado['ano'] <= 2024)].copy()
    
    # Contando quantos empréstimos de cada tipo aconteceram em cada ano
    serie_temporal = df_filtrado.groupby(['ano', 'tipo_categoria']).size().reset_index(name='quantidade')
    
    # Queremos garantir que todos os anos apareçam, mesmo que não tenha tido empréstimos
    # Isso faz o gráfico ficar mais completo e fácil de ler
    todos_anos = pd.DataFrame({'ano': range(2014, 2025)})
    todos_tipos = pd.DataFrame({'tipo_categoria': ['Notebooks', 'Livros']})
    
    # Criamos todas as combinações possíveis de ano e tipo
    combinacoes = todos_anos.merge(todos_tipos, how='cross')
    # Agora juntamos com os dados reais, preenchendo com zero onde não há dados
    serie_temporal = combinacoes.merge(serie_temporal, on=['ano', 'tipo_categoria'], how='left')
    serie_temporal['quantidade'] = serie_temporal['quantidade'].fillna(0).astype(int)
    
    # Organizando por ano para ficar em ordem cronológica
    serie_temporal = serie_temporal.sort_values('ano')
    
    return serie_temporal

def criar_grafico_serie_temporal_notebooks_livros(serie_temporal):
    """Desenha um gráfico de linha mostrando como notebooks e livros variaram ao longo dos anos"""
    if serie_temporal is None or serie_temporal.empty:
        print("Erro: Dados insuficientes para criar o gráfico!")
        return
    
    # Criando a área onde vamos desenhar o gráfico
    fig, ax = plt.subplots(figsize=(14, 8))
    
    # Separando os dados: uma linha para notebooks, outra para livros
    dados_notebooks = serie_temporal[serie_temporal['tipo_categoria'] == 'Notebooks']
    dados_livros = serie_temporal[serie_temporal['tipo_categoria'] == 'Livros']
    
    # Desenhando a linha dos notebooks em azul forte, com bolinhas nos pontos
    sns.lineplot(data=dados_notebooks, x='ano', y='quantidade', 
                 marker='o', linewidth=2.5, markersize=8, 
                 label='Notebooks', color='#0066CC', ax=ax)
    # Desenhando a linha dos livros em verde, com quadradinhos nos pontos
    sns.lineplot(data=dados_livros, x='ano', y='quantidade', 
                 marker='s', linewidth=2.5, markersize=8, 
                 label='Livros', color='green', ax=ax)
    
    # Adicionando título e nomes dos eixos para deixar claro o que estamos vendo
    ax.set_title(
        'Série Temporal de Empréstimos por Tipo (2014-2024)',
        fontsize=16,
        fontweight='bold',
        pad=20
    )
    ax.set_xlabel('Ano', fontsize=13, fontweight='bold')
    ax.set_ylabel('Quantidade de Empréstimos', fontsize=13, fontweight='bold')
    
    # Garantindo que todos os anos apareçam no eixo X
    ax.set_xticks(range(2014, 2025))
    ax.set_xticklabels(range(2014, 2025), rotation=0)
    
    # Adicionando uma legenda para explicar o que cada linha significa
    ax.legend(loc='best', fontsize=12, framealpha=0.9)
    
    # Ajustando o espaçamento para que tudo fique bem organizado
    plt.tight_layout()
    
    # Salvando o gráfico em alta qualidade para poder usar em apresentações
    plt.savefig('serie_temporal_notebooks_livros.png', dpi=300, bbox_inches='tight')
    print("\n[OK] Gráfico salvo como 'serie_temporal_notebooks_livros.png'")
    
    # Mostrando um resumo dos números para quem quiser ver os detalhes
    print("\nEstatísticas:")
    print(f"Total Notebooks: {dados_notebooks['quantidade'].sum():.0f}")
    print(f"Total Livros: {dados_livros['quantidade'].sum():.0f}")
    
    # Mostrando o gráfico na tela
    plt.show()

def preparar_dados_top10_ocupacoes(df):
    """Organiza os dados para descobrir quais são as 10 ocupações que mais fazem empréstimos"""
    # Padronizando os nomes das colunas para facilitar a busca
    df.columns = df.columns.str.lower().str.strip().str.replace(' ', '_')
    
    # Procurando a coluna que tem a informação da ocupação
    col_ocupacao = None
    for col in df.columns:
        if 'ocupação' in col or 'ocupacao' in col or 'occupation' in col:
            col_ocupacao = col
            break
    
    if col_ocupacao is None:
        print(f"Erro: Coluna de ocupação não encontrada")
        return None, None
    
    # Focando apenas no período que nos interessa
    if 'ano' in df.columns:
        df_filtrado = df[(df['ano'] >= 2014) & (df['ano'] <= 2024)].copy()
    else:
        df_filtrado = df.copy()
    
    # Limpando os dados: removendo valores vazios ou inválidos
    # Depois contamos quantas vezes cada ocupação aparece e pegamos as 10 mais frequentes
    df_filtrado[col_ocupacao] = df_filtrado[col_ocupacao].astype(str).str.strip()
    ocupacoes = df_filtrado[df_filtrado[col_ocupacao].notna() & (df_filtrado[col_ocupacao] != 'nan') & (df_filtrado[col_ocupacao] != '')][col_ocupacao].value_counts().head(10)
    
    return ocupacoes, col_ocupacao

def preparar_dados_top5_ocupacoes_livros(df):
    """Prepara os dados para o gráfico das top 5 ocupações em empréstimos de livros"""
    # Normalizar nomes de colunas
    df.columns = df.columns.str.lower().str.strip().str.replace(' ', '_')
    
    # Identificar coluna de ocupação
    col_ocupacao = None
    for col in df.columns:
        if 'ocupação' in col or 'ocupacao' in col or 'occupation' in col:
            col_ocupacao = col
            break
    
    # Identificar coluna de tipo obra
    col_tipo = None
    for col in df.columns:
        if 'nome_tipo_obra' in col:
            col_tipo = col
            break
    
    if col_ocupacao is None or col_tipo is None:
        print(f"Erro: Colunas não encontradas - Ocupação: {col_ocupacao}, Tipo obra: {col_tipo}")
        return None, None
    
    # Filtrar apenas livros
    df[col_tipo] = df[col_tipo].astype(str).str.strip()
    df['tipo_normalizado'] = df[col_tipo].str.lower()
    
    mask_livros = df['tipo_normalizado'].str.contains(r'^livro|^livros', case=False, na=False, regex=True)
    df_livros = df[mask_livros].copy()
    
    # Filtrar apenas anos de 2014 a 2024
    if 'ano' in df_livros.columns:
        df_livros = df_livros[(df_livros['ano'] >= 2014) & (df_livros['ano'] <= 2024)].copy()
    
    # Contar ocupações (excluir valores nulos/vazios)
    df_livros[col_ocupacao] = df_livros[col_ocupacao].astype(str).str.strip()
    ocupacoes = df_livros[df_livros[col_ocupacao].notna() & (df_livros[col_ocupacao] != 'nan') & (df_livros[col_ocupacao] != '')][col_ocupacao].value_counts().head(5)
    
    return ocupacoes, col_ocupacao

def criar_grafico_top10_ocupacoes(ocupacoes, col_ocupacao):
    """Cria o gráfico de barras decrescente das top 10 ocupações em empréstimos"""
    if ocupacoes is None or ocupacoes.empty:
        print("Erro: Dados insuficientes para criar o gráfico!")
        return
    
    # Criar figura
    fig, ax = plt.subplots(figsize=(12, 8))
    
    # Criar gráfico de barras usando seaborn (barras horizontais decrescentes)
    sns.barplot(x=ocupacoes.values, y=ocupacoes.index, hue=ocupacoes.index, palette='viridis', legend=False, ax=ax)
    
    # Configurar título e labels
    ax.set_title(
        'Top 10 Ocupações em Empréstimos (2014-2024)',
        fontsize=16,
        fontweight='bold',
        pad=20
    )
    ax.set_xlabel('Número de Empréstimos', fontsize=13, fontweight='bold')
    ax.set_ylabel('Ocupação', fontsize=13, fontweight='bold')
    
    # Adicionar valores nas barras
    for i, v in enumerate(ocupacoes.values):
        ax.text(v + max(ocupacoes.values) * 0.01, i, f' {int(v)}', 
                va='center', fontsize=11, fontweight='bold')
    
    # Ajustar layout
    plt.tight_layout()
    
    # Salvar figura
    plt.savefig('top10_ocupacoes.png', dpi=300, bbox_inches='tight')
    print("\n[OK] Gráfico salvo como 'top10_ocupacoes.png'")
    
    # Mostrar estatísticas
    print("\nTop 10 Ocupações:")
    for i, (ocupacao, quantidade) in enumerate(ocupacoes.items(), 1):
        print(f"{i}. {ocupacao}: {quantidade}")
    
    # Mostrar figura
    plt.show()

def criar_grafico_top5_ocupacoes_livros(ocupacoes, col_ocupacao):
    """Cria o gráfico das top 5 ocupações em empréstimos de livros"""
    if ocupacoes is None or ocupacoes.empty:
        print("Erro: Dados insuficientes para criar o gráfico!")
        return
    
    # Criar figura
    fig, ax = plt.subplots(figsize=(12, 8))
    
    # Criar gráfico de barras usando seaborn
    sns.barplot(x=ocupacoes.values, y=ocupacoes.index, palette='viridis', ax=ax)
    
    # Configurar título e labels
    ax.set_title(
        'Top 5 Ocupações em Empréstimos de Livros (2014-2024)',
        fontsize=16,
        fontweight='bold',
        pad=20
    )
    ax.set_xlabel('Número de Empréstimos', fontsize=13, fontweight='bold')
    ax.set_ylabel('Ocupação', fontsize=13, fontweight='bold')
    
    # Adicionar valores nas barras
    for i, v in enumerate(ocupacoes.values):
        ax.text(v + max(ocupacoes.values) * 0.01, i, f' {int(v)}', 
                va='center', fontsize=11, fontweight='bold')
    
    # Ajustar layout
    plt.tight_layout()
    
    # Salvar figura
    plt.savefig('top5_ocupacoes_livros.png', dpi=300, bbox_inches='tight')
    print("\n[OK] Gráfico salvo como 'top5_ocupacoes_livros.png'")
    
    # Mostrar estatísticas
    print("\nTop 5 Ocupações:")
    for i, (ocupacao, quantidade) in enumerate(ocupacoes.items(), 1):
        print(f"{i}. {ocupacao}: {quantidade}")
    
    # Mostrar figura
    plt.show()

def preparar_dados_categorias_usuario(df):
    """Prepara os dados para o gráfico de pizza de categorias de usuário"""
    # Salvar colunas originais antes de normalizar
    colunas_originais = df.columns.tolist()
    
    # Procurar pela coluna "Nome categoría usuário" (com acento) nas colunas originais
    col_categoria_original = None
    for col in colunas_originais:
        # Verificar se contém "nome", "categor" e "usuário/usuario" (case-insensitive)
        col_lower = col.lower()
        if 'nome' in col_lower and 'categor' in col_lower and ('usuario' in col_lower or 'usuário' in col_lower or 'usuário' in col):
            col_categoria_original = col
            break
    
    if col_categoria_original is None:
        print("Erro: Coluna 'Nome categoría usuário' não encontrada!")
        print("Colunas disponíveis:")
        for col in colunas_originais:
            if 'categoria' in col.lower() or 'usuario' in col.lower() or 'usuário' in col.lower():
                print(f"  - {col}")
        return None, None
    
    # Filtrar apenas anos de 2014 a 2024 ANTES de normalizar
    if 'ano' in df.columns:
        df_filtrado = df[(df['ano'] >= 2014) & (df['ano'] <= 2024)].copy()
    else:
        df_filtrado = df.copy()
    
    # Contar categorias usando a coluna original (excluir valores nulos/vazios)
    df_filtrado[col_categoria_original] = df_filtrado[col_categoria_original].astype(str).str.strip()
    categorias = df_filtrado[df_filtrado[col_categoria_original].notna() & 
                            (df_filtrado[col_categoria_original] != 'nan') & 
                            (df_filtrado[col_categoria_original] != '')][col_categoria_original].value_counts()
    
    # Retornar com o nome normalizado para usar depois
    import unicodedata
    col_categoria_normalizada = ''.join(c for c in unicodedata.normalize('NFD', col_categoria_original.lower().strip().replace(' ', '_')) if unicodedata.category(c) != 'Mn')
    
    return categorias, col_categoria_normalizada

def criar_grafico_pizza_categorias_usuario(categorias, col_categoria):
    """Cria o gráfico de pizza 3D exploded das categorias de usuário"""
    if categorias is None or categorias.empty:
        print("Erro: Dados insuficientes para criar o gráfico!")
        return
    
    # Criar figura
    fig, ax = plt.subplots(figsize=(10, 8))
    
    # Cores diferentes do exemplo (usar paleta do seaborn)
    cores = sns.color_palette("Set2", len(categorias))
    
    # Calcular porcentagens
    total = categorias.sum()
    porcentagens = (categorias.values / total) * 100
    
    # Criar gráfico de pizza com efeito exploded (separação entre fatias)
    explode = [0.05] * len(categorias)  # Separar todas as fatias
    
    # Função personalizada para mostrar porcentagens apenas se forem grandes o suficiente
    def make_autopct(values, threshold=1.0):
        def my_autopct(pct):
            if pct < threshold:
                return ''
            return f'{pct:.1f}%'
        return my_autopct
    
    # Criar gráfico de pizza
    wedges, texts, autotexts = ax.pie(
        categorias.values,
        labels=None,  # Não mostrar labels ao redor, vamos usar legenda
        autopct=make_autopct(porcentagens, threshold=1.0),  # Mostrar apenas se > 1%
        startangle=90,
        explode=explode,
        colors=cores,
        shadow=True,
        textprops={'fontsize': 12, 'fontweight': 'bold', 'color': 'white'}
    )
    
    # Configurar estilo das porcentagens (fundo escuro nas porcentagens)
    # Usar a cor da fatia como fundo, mas mais escuro
    for i, (autotext, color) in enumerate(zip(autotexts, cores)):
        if autotext.get_text():  # Só configurar se tiver texto
            # Escurecer a cor para o fundo do texto
            import matplotlib.colors as mcolors
            rgb = mcolors.to_rgb(color)
            darker_color = tuple(max(0, c * 0.5) for c in rgb)  # Tornar 50% mais escuro
            autotext.set_bbox(dict(boxstyle='round,pad=0.4', facecolor=darker_color, 
                                  alpha=0.9, edgecolor='white', linewidth=1.5))
    
    # Criar legenda com valores absolutos
    legend_labels = [f"{cat}: {int(val)}" for cat, val in categorias.items()]
    ax.legend(wedges, legend_labels, loc='center left', bbox_to_anchor=(1, 0, 0.5, 1), fontsize=11)
    
    # Configurar título
    ax.set_title(
        'Distribuição de Empréstimos por Categoria de Usuário (2014-2024)',
        fontsize=16,
        fontweight='bold',
        pad=20
    )
    
    # Ajustar layout
    plt.tight_layout()
    
    # Salvar figura
    plt.savefig('pizza_categorias_usuario.png', dpi=300, bbox_inches='tight')
    print("\n[OK] Gráfico salvo como 'pizza_categorias_usuario.png'")
    
    # Mostrar estatísticas
    print("\nCategorias de Usuário:")
    for i, (categoria, quantidade) in enumerate(categorias.items(), 1):
        porcentagem = (quantidade / total) * 100
        print(f"{i}. {categoria}: {quantidade} ({porcentagem:.1f}%)")
    
    # Mostrar figura
    plt.show()

def criar_pizza_categorias_usuario_grafico():
    """Função principal para criar gráfico de pizza de categorias de usuário"""
    print("=" * 70)
    print("Gráfico de Pizza - Categorias de Usuário (2014-2024)")
    print("=" * 70)
    print("\nCarregando dados de 2014 a 2024...")
    
    # Carregar dados
    df = carregar_dados()
    
    if df is None or df.empty:
        print("\n[ERRO] Erro: Não foi possível carregar os dados.")
        return
    
    print(f"[OK] Dados carregados: {len(df)} registros")
    
    # Preparar dados
    print("\nPreparando dados...")
    categorias, col_categoria = preparar_dados_categorias_usuario(df)
    
    if categorias is None:
        print("\n[ERRO] Erro ao preparar dados!")
        return
    
    print(f"[OK] Dados preparados")
    print(f"[OK] Coluna identificada: '{col_categoria}'")
    
    # Criar gráfico
    print("\nGerando gráfico...")
    criar_grafico_pizza_categorias_usuario(categorias, col_categoria)
    
    print("\n" + "=" * 70)
    print("[OK] Processo concluído com sucesso!")
    print("=" * 70)

def preparar_dados_categorias_idade(df):
    """Organiza os dados para descobrir quais faixas etárias mais fazem empréstimos"""
    # Guardando os nomes originais das colunas
    colunas_originais = df.columns.tolist()
    
    # Procurando a coluna que tem a idade das pessoas
    col_idade_original = None
    for col in colunas_originais:
        col_lower = col.lower()
        if col_lower == 'idade' or col_lower == 'age':
            col_idade_original = col
            break
    
    if col_idade_original is None:
        print("Erro: Coluna 'Idade' não encontrada!")
        print("Colunas disponíveis:")
        for col in colunas_originais[:20]:
            print(f"  - {col}")
        return None, None
    
    # Focando apenas no período que nos interessa
    if 'ano' in df.columns:
        df_filtrado = df[(df['ano'] >= 2014) & (df['ano'] <= 2024)].copy()
    else:
        df_filtrado = df.copy()
    
    # Convertendo as idades para números (pode ter alguns valores que não são números)
    df_filtrado[col_idade_original] = pd.to_numeric(df_filtrado[col_idade_original], errors='coerce')
    
    # Removendo registros onde não conseguimos converter a idade
    df_filtrado = df_filtrado[df_filtrado[col_idade_original].notna()].copy()
    
    # Agrupando as idades em faixas etárias
    def categorizar_idade(idade):
        if pd.isna(idade):
            return None
        idade = int(idade)
        if idade < 20:
            return '<20'
        elif 20 <= idade <= 29:
            return '20-29'
        elif 30 <= idade <= 39:
            return '30-39'
        elif 40 <= idade <= 49:
            return '40-49'
        else:  # idade >= 50
            return '50+'
    
    df_filtrado['categoria_idade'] = df_filtrado[col_idade_original].apply(categorizar_idade)
    
    # Removendo registros onde não conseguimos categorizar
    df_filtrado = df_filtrado[df_filtrado['categoria_idade'].notna()].copy()
    
    # Contando quantos empréstimos cada faixa etária fez
    categorias = df_filtrado['categoria_idade'].value_counts()
    
    # Organizando na ordem que faz sentido: das mais jovens para as mais velhas
    ordem_categorias = ['<20', '20-29', '30-39', '40-49', '50+']
    categorias_ordenadas = categorias.reindex([cat for cat in ordem_categorias if cat in categorias.index])
    
    return categorias_ordenadas, 'categoria_idade'

def criar_grafico_barras_categorias_idade(categorias, col_categoria):
    """Cria o gráfico de barras das categorias de idade"""
    if categorias is None or categorias.empty:
        print("Erro: Dados insuficientes para criar o gráfico!")
        return
    
    # Criar figura
    fig, ax = plt.subplots(figsize=(12, 8))
    
    # Criar gráfico de barras usando seaborn
    sns.barplot(x=categorias.index, y=categorias.values, hue=categorias.index, 
                palette='viridis', legend=False, ax=ax)
    
    # Configurar título e labels
    ax.set_title(
        'Empréstimos por Categoria de Idade (2014-2024)',
        fontsize=16,
        fontweight='bold',
        pad=20
    )
    ax.set_xlabel('Categoria de Idade', fontsize=13, fontweight='bold')
    ax.set_ylabel('Número de Empréstimos', fontsize=13, fontweight='bold')
    
    # Adicionar valores nas barras
    for i, v in enumerate(categorias.values):
        ax.text(i, v + max(categorias.values) * 0.01, f' {int(v)}', 
                ha='center', va='bottom', fontsize=11, fontweight='bold')
    
    # Ajustar layout
    plt.tight_layout()
    
    # Salvar figura
    plt.savefig('barras_categorias_idade.png', dpi=300, bbox_inches='tight')
    print("\n[OK] Gráfico salvo como 'barras_categorias_idade.png'")
    
    # Mostrar estatísticas
    print("\nEmpréstimos por Categoria de Idade:")
    total = categorias.sum()
    for i, (categoria, quantidade) in enumerate(categorias.items(), 1):
        porcentagem = (quantidade / total) * 100
        print(f"{i}. {categoria}: {quantidade} ({porcentagem:.1f}%)")
    
    # Mostrar figura
    plt.show()

def criar_barras_categorias_idade_grafico():
    """Função principal para criar gráfico de barras de categorias de idade"""
    print("=" * 70)
    print("Gráfico de Barras - Categorias de Idade (2014-2024)")
    print("=" * 70)
    print("\nCarregando dados de 2014 a 2024...")
    
    # Carregar dados
    df = carregar_dados()
    
    if df is None or df.empty:
        print("\n[ERRO] Erro: Não foi possível carregar os dados.")
        return
    
    print(f"[OK] Dados carregados: {len(df)} registros")
    
    # Preparar dados
    print("\nPreparando dados...")
    categorias, col_categoria = preparar_dados_categorias_idade(df)
    
    if categorias is None:
        print("\n[ERRO] Erro ao preparar dados!")
        return
    
    print(f"[OK] Dados preparados")
    
    # Criar gráfico
    print("\nGerando gráfico...")
    criar_grafico_barras_categorias_idade(categorias, col_categoria)
    
    print("\n" + "=" * 70)
    print("[OK] Processo concluído com sucesso!")
    print("=" * 70)

def preparar_dados_notebooks_livros_por_idade(df):
    """Organiza os dados para ver como notebooks e livros se relacionam com as faixas etárias"""
    # Guardando os nomes originais das colunas
    colunas_originais = df.columns.tolist()
    
    # Procurando a coluna de idade
    col_idade_original = None
    for col in colunas_originais:
        col_lower = col.lower()
        if col_lower == 'idade' or col_lower == 'age':
            col_idade_original = col
            break
    
    # Procurando a coluna que diz o tipo de material
    col_tipo_original = None
    for col in colunas_originais:
        col_lower = col.lower()
        if 'nome' in col_lower and 'tipo' in col_lower and 'obra' in col_lower:
            col_tipo_original = col
            break
    
    if col_idade_original is None or col_tipo_original is None:
        print(f"Erro: Colunas não encontradas - Idade: {col_idade_original}, Tipo obra: {col_tipo_original}")
        return None
    
    # Focando apenas no período que nos interessa
    if 'ano' in df.columns:
        df_filtrado = df[(df['ano'] >= 2014) & (df['ano'] <= 2024)].copy()
    else:
        df_filtrado = df.copy()
    
    # Convertendo idades para números
    df_filtrado[col_idade_original] = pd.to_numeric(df_filtrado[col_idade_original], errors='coerce')
    df_filtrado = df_filtrado[df_filtrado[col_idade_original].notna()].copy()
    
    # Agrupando as idades em faixas etárias
    def categorizar_idade(idade):
        if pd.isna(idade):
            return None
        idade = int(idade)
        if idade < 20:
            return '<20'
        elif 20 <= idade <= 29:
            return '20-29'
        elif 30 <= idade <= 39:
            return '30-39'
        elif 40 <= idade <= 49:
            return '40-49'
        else:  # idade >= 50
            return '50+'
    
    df_filtrado['categoria_idade'] = df_filtrado[col_idade_original].apply(categorizar_idade)
    df_filtrado = df_filtrado[df_filtrado['categoria_idade'].notna()].copy()
    
    # Separando notebooks e livros
    df_filtrado[col_tipo_original] = df_filtrado[col_tipo_original].astype(str).str.strip()
    df_filtrado['tipo_normalizado'] = df_filtrado[col_tipo_original].str.lower()
    
    # Identificando notebooks primeiro
    mask_notebooks = df_filtrado['tipo_normalizado'].str.contains(
        r'^notebook|^notebooks|^laptop|^netbook', case=False, na=False, regex=True
    )
    
    # Identificando livros, mas excluindo notebooks
    mask_livros = (df_filtrado['tipo_normalizado'].str.contains(
        r'^livro|^livros', case=False, na=False, regex=True
    )) & (~mask_notebooks)
    
    # Criando uma coluna que classifica cada registro
    df_filtrado['tipo_item'] = 'Outros'
    df_filtrado.loc[mask_notebooks, 'tipo_item'] = 'Notebooks'
    df_filtrado.loc[mask_livros, 'tipo_item'] = 'Livros'
    
    # Trabalhando só com notebooks e livros
    df_filtrado = df_filtrado[df_filtrado['tipo_item'].isin(['Notebooks', 'Livros'])].copy()
    
    # Contando quantos empréstimos de cada tipo cada faixa etária fez
    dados_agrupados = df_filtrado.groupby(['categoria_idade', 'tipo_item']).size().reset_index(name='quantidade')
    
    # Reorganizando os dados em uma tabela onde cada linha é uma faixa etária
    # e cada coluna é um tipo (notebooks ou livros)
    pivot_data = dados_agrupados.pivot(index='categoria_idade', columns='tipo_item', values='quantidade').fillna(0)
    
    # Organizando na ordem que faz sentido: das mais jovens para as mais velhas
    ordem_categorias = ['<20', '20-29', '30-39', '40-49', '50+']
    pivot_data = pivot_data.reindex([cat for cat in ordem_categorias if cat in pivot_data.index])
    
    return pivot_data

def criar_grafico_notebooks_livros_por_idade(pivot_data):
    """Desenha um gráfico de barras lado a lado mostrando notebooks e livros para cada faixa etária"""
    if pivot_data is None or pivot_data.empty:
        print("Erro: Dados insuficientes para criar o gráfico!")
        return
    
    # Preparando a área do gráfico
    fig, ax = plt.subplots(figsize=(12, 8))
    
    # Organizando os dados para desenhar
    x = pivot_data.index
    x_pos = range(len(x))
    width = 0.35  # Largura das barras
    
    # Pegando os valores de notebooks e livros para cada faixa etária
    notebooks = pivot_data['Notebooks'].values if 'Notebooks' in pivot_data.columns else [0] * len(x)
    livros = pivot_data['Livros'].values if 'Livros' in pivot_data.columns else [0] * len(x)
    
    # Desenhando as barras de notebooks (azul) e livros (verde) lado a lado
    bars1 = ax.bar([i - width/2 for i in x_pos], notebooks, width, label='Notebooks', color='#0066CC', alpha=0.8)
    bars2 = ax.bar([i + width/2 for i in x_pos], livros, width, label='Livros', color='green', alpha=0.8)
    
    # Colocando o número exato em cima de cada barra
    for bars in [bars1, bars2]:
        for bar in bars:
            height = bar.get_height()
            if height > 0:
                ax.text(bar.get_x() + bar.get_width()/2., height,
                       f'{int(height)}',
                       ha='center', va='bottom', fontsize=10, fontweight='bold')
    
    # Adicionando título e explicando o que cada eixo significa
    ax.set_title(
        'Empréstimos de Notebooks e Livros por Categoria de Idade (2014-2024)',
        fontsize=16,
        fontweight='bold',
        pad=20
    )
    ax.set_xlabel('Categoria de Idade', fontsize=13, fontweight='bold')
    ax.set_ylabel('Número de Empréstimos', fontsize=13, fontweight='bold')
    ax.set_xticks(x_pos)
    ax.set_xticklabels(x)
    ax.legend(fontsize=12)
    ax.grid(True, alpha=0.3, axis='y')
    
    # Organizando tudo
    plt.tight_layout()
    
    # Salvando em alta qualidade
    plt.savefig('notebooks_livros_por_idade.png', dpi=300, bbox_inches='tight')
    print("\n[OK] Gráfico salvo como 'notebooks_livros_por_idade.png'")
    
    # Mostrando um resumo dos números
    print("\nEmpréstimos por Categoria de Idade:")
    for categoria in pivot_data.index:
        n_notebooks = int(pivot_data.loc[categoria, 'Notebooks']) if 'Notebooks' in pivot_data.columns else 0
        n_livros = int(pivot_data.loc[categoria, 'Livros']) if 'Livros' in pivot_data.columns else 0
        total = n_notebooks + n_livros
        print(f"{categoria}: Notebooks={n_notebooks}, Livros={n_livros}, Total={total}")
    
    # Mostrando o gráfico
    plt.show()

def criar_notebooks_livros_por_idade_grafico():
    """Função principal para criar gráfico de notebooks e livros por categoria de idade"""
    print("=" * 70)
    print("Gráfico de Notebooks e Livros por Categoria de Idade (2014-2024)")
    print("=" * 70)
    print("\nCarregando dados de 2014 a 2024...")
    
    # Carregar dados
    df = carregar_dados()
    
    if df is None or df.empty:
        print("\n[ERRO] Erro: Não foi possível carregar os dados.")
        return
    
    print(f"[OK] Dados carregados: {len(df)} registros")
    
    # Preparar dados
    print("\nPreparando dados...")
    pivot_data = preparar_dados_notebooks_livros_por_idade(df)
    
    if pivot_data is None:
        print("\n[ERRO] Erro ao preparar dados!")
        return
    
    print(f"[OK] Dados preparados")
    
    # Criar gráfico
    print("\nGerando gráfico...")
    criar_grafico_notebooks_livros_por_idade(pivot_data)
    
    print("\n" + "=" * 70)
    print("[OK] Processo concluído com sucesso!")
    print("=" * 70)

def preparar_dados_serie_temporal_2024(df):
    """Organiza os dados para mostrar mês a mês como foram os empréstimos em 2024"""
    # Guardando os nomes originais das colunas antes de mexer neles
    colunas_originais = df.columns.tolist()
    
    # Procurando a coluna que tem a data do empréstimo
    col_data_original = None
    possiveis_datas = ['data de empréstimo', 'data emprestimo', 'data_emprestimo', 
                      'data de emprestimo', 'data', 'date']
    for col in colunas_originais:
        col_lower = col.lower()
        for possivel in possiveis_datas:
            if possivel in col_lower:
                col_data_original = col
                break
        if col_data_original:
            break
    
    # Procurando a coluna que diz o tipo de material (livro, notebook, etc)
    col_tipo_original = None
    for col in colunas_originais:
        col_lower = col.lower()
        if 'nome' in col_lower and 'tipo' in col_lower and 'obra' in col_lower:
            col_tipo_original = col
            break
    
    if col_data_original is None or col_tipo_original is None:
        print(f"Erro: Colunas não encontradas - Data: {col_data_original}, Tipo obra: {col_tipo_original}")
        return None
    
    # Focando só no ano de 2024
    if 'ano' in df.columns:
        df_filtrado = df[df['ano'] == 2024].copy()
    else:
        print("Erro: Coluna 'ano' não encontrada!")
        return None
    
    if df_filtrado.empty:
        print("Erro: Nenhum dado encontrado para o ano de 2024!")
        return None
    
    # Convertendo as datas para um formato que o Python entende como data
    df_filtrado[col_data_original] = pd.to_datetime(df_filtrado[col_data_original], errors='coerce')
    df_filtrado = df_filtrado[df_filtrado[col_data_original].notna()].copy()
    
    # Extraindo o mês de cada data (1 para janeiro, 2 para fevereiro, etc)
    df_filtrado['mes'] = df_filtrado[col_data_original].dt.month
    df_filtrado = df_filtrado[df_filtrado['mes'].notna()].copy()
    
    # Separando notebooks e livros
    df_filtrado[col_tipo_original] = df_filtrado[col_tipo_original].astype(str).str.strip()
    df_filtrado['tipo_normalizado'] = df_filtrado[col_tipo_original].str.lower()
    
    # Identificando notebooks primeiro (para não confundir com livros)
    mask_notebooks = df_filtrado['tipo_normalizado'].str.contains(
        r'^notebook|^notebooks|^laptop|^netbook', case=False, na=False, regex=True
    )
    
    # Identificando livros, mas excluindo notebooks
    mask_livros = (df_filtrado['tipo_normalizado'].str.contains(
        r'^livro|^livros', case=False, na=False, regex=True
    )) & (~mask_notebooks)
    
    # Criando uma coluna que classifica cada registro
    df_filtrado['tipo_item'] = 'Outros'
    df_filtrado.loc[mask_notebooks, 'tipo_item'] = 'Notebooks'
    df_filtrado.loc[mask_livros, 'tipo_item'] = 'Livros'
    
    # Trabalhando só com notebooks e livros
    df_filtrado = df_filtrado[df_filtrado['tipo_item'].isin(['Notebooks', 'Livros'])].copy()
    
    # Contando quantos empréstimos de cada tipo aconteceram em cada mês
    serie_temporal = df_filtrado.groupby(['mes', 'tipo_item']).size().reset_index(name='quantidade')
    
    # Garantindo que todos os 12 meses apareçam, mesmo que não tenha tido empréstimos
    todos_meses = pd.DataFrame({'mes': range(1, 13)})
    todos_tipos = pd.DataFrame({'tipo_item': ['Notebooks', 'Livros']})
    
    # Criando todas as combinações possíveis de mês e tipo
    combinacoes = todos_meses.merge(todos_tipos, how='cross')
    # Juntando com os dados reais, preenchendo com zero onde não há dados
    serie_temporal = combinacoes.merge(serie_temporal, on=['mes', 'tipo_item'], how='left')
    serie_temporal['quantidade'] = serie_temporal['quantidade'].fillna(0).astype(int)
    
    # Organizando por mês para ficar em ordem cronológica
    serie_temporal = serie_temporal.sort_values('mes')
    
    # Criando nomes bonitos para os meses (Jan, Fev, Mar, etc) para usar no gráfico
    meses_nomes = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 
                   'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']
    serie_temporal['mes_nome'] = serie_temporal['mes'].apply(lambda x: meses_nomes[x-1])
    
    return serie_temporal

def criar_grafico_serie_temporal_2024(serie_temporal):
    """Cria o gráfico de série temporal mensal de notebooks e livros em 2024"""
    if serie_temporal is None or serie_temporal.empty:
        print("Erro: Dados insuficientes para criar o gráfico!")
        return
    
    # Criar figura
    fig, ax = plt.subplots(figsize=(14, 8))
    
    # Separar dados por tipo
    dados_notebooks = serie_temporal[serie_temporal['tipo_item'] == 'Notebooks']
    dados_livros = serie_temporal[serie_temporal['tipo_item'] == 'Livros']
    
    # Criar gráfico de linha usando seaborn
    sns.lineplot(data=dados_notebooks, x='mes_nome', y='quantidade', 
                 marker='o', linewidth=2.5, markersize=8, 
                 label='Notebooks', color='#0066CC', ax=ax)
    sns.lineplot(data=dados_livros, x='mes_nome', y='quantidade', 
                 marker='s', linewidth=2.5, markersize=8, 
                 label='Livros', color='green', ax=ax)
    
    # Configurar título e labels
    ax.set_title(
        'Série Temporal de Empréstimos por Tipo - 2024',
        fontsize=16,
        fontweight='bold',
        pad=20
    )
    ax.set_xlabel('Mês', fontsize=13, fontweight='bold')
    ax.set_ylabel('Quantidade de Empréstimos', fontsize=13, fontweight='bold')
    
    # Configurar eixo X com todos os meses
    meses_nomes = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 
                   'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']
    ax.set_xticks(range(len(meses_nomes)))
    ax.set_xticklabels(meses_nomes, rotation=0)
    
    # Adicionar legenda
    ax.legend(loc='best', fontsize=12, framealpha=0.9)
    
    # Adicionar grade
    ax.grid(True, alpha=0.3, linestyle='--')
    
    # Ajustar layout
    plt.tight_layout()
    
    # Salvar figura
    plt.savefig('serie_temporal_2024.png', dpi=300, bbox_inches='tight')
    print("\n[OK] Gráfico salvo como 'serie_temporal_2024.png'")
    
    # Mostrar estatísticas
    print("\nEstatísticas 2024:")
    print(f"Total Notebooks: {dados_notebooks['quantidade'].sum():.0f}")
    print(f"Total Livros: {dados_livros['quantidade'].sum():.0f}")
    print("\nEmpréstimos por Mês:")
    for mes in range(1, 13):
        mes_nome = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 
                   'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez'][mes-1]
        n_notebooks = int(dados_notebooks[dados_notebooks['mes'] == mes]['quantidade'].values[0]) if len(dados_notebooks[dados_notebooks['mes'] == mes]) > 0 else 0
        n_livros = int(dados_livros[dados_livros['mes'] == mes]['quantidade'].values[0]) if len(dados_livros[dados_livros['mes'] == mes]) > 0 else 0
        print(f"{mes_nome}: Notebooks={n_notebooks}, Livros={n_livros}")
    
    # Mostrar figura
    plt.show()

def criar_serie_temporal_2024_grafico():
    """Função principal para criar gráfico de série temporal mensal de 2024"""
    print("=" * 70)
    print("Série Temporal de Empréstimos por Tipo - 2024")
    print("=" * 70)
    print("\nCarregando dados de 2024...")
    
    # Carregar dados
    df = carregar_dados()
    
    if df is None or df.empty:
        print("\n[ERRO] Erro: Não foi possível carregar os dados.")
        return
    
    print(f"[OK] Dados carregados: {len(df)} registros")
    
    # Preparar dados
    print("\nPreparando dados...")
    serie_temporal = preparar_dados_serie_temporal_2024(df)
    
    if serie_temporal is None:
        print("\n[ERRO] Erro ao preparar dados!")
        return
    
    print(f"[OK] Dados preparados: {len(serie_temporal)} registros")
    
    # Criar gráfico
    print("\nGerando gráfico...")
    criar_grafico_serie_temporal_2024(serie_temporal)
    
    print("\n" + "=" * 70)
    print("[OK] Processo concluído com sucesso!")
    print("=" * 70)

def criar_top10_ocupacoes_grafico():
    """Função principal para criar gráfico das top 10 ocupações em empréstimos"""
    print("=" * 70)
    print("Top 10 Ocupações em Empréstimos (2014-2024)")
    print("=" * 70)
    print("\nCarregando dados de 2014 a 2024...")
    
    # Carregar dados
    df = carregar_dados()
    
    if df is None or df.empty:
        print("\n[ERRO] Erro: Não foi possível carregar os dados.")
        return
    
    print(f"[OK] Dados carregados: {len(df)} registros")
    
    # Preparar dados
    print("\nPreparando dados...")
    ocupacoes, col_ocupacao = preparar_dados_top10_ocupacoes(df)
    
    if ocupacoes is None:
        print("\n[ERRO] Erro ao preparar dados!")
        return
    
    print(f"[OK] Dados preparados")
    
    # Criar gráfico
    print("\nGerando gráfico...")
    criar_grafico_top10_ocupacoes(ocupacoes, col_ocupacao)
    
    print("\n" + "=" * 70)
    print("[OK] Processo concluído com sucesso!")
    print("=" * 70)

def criar_top5_ocupacoes_livros_grafico():
    """Função principal para criar gráfico das top 5 ocupações em empréstimos de livros"""
    print("=" * 70)
    print("Top 5 Ocupações em Empréstimos de Livros (2014-2024)")
    print("=" * 70)
    print("\nCarregando dados de 2014 a 2024...")
    
    # Carregar dados
    df = carregar_dados()
    
    if df is None or df.empty:
        print("\n[ERRO] Erro: Não foi possível carregar os dados.")
        return
    
    print(f"[OK] Dados carregados: {len(df)} registros")
    
    # Preparar dados
    print("\nPreparando dados...")
    ocupacoes, col_ocupacao = preparar_dados_top5_ocupacoes_livros(df)
    
    if ocupacoes is None:
        print("\n[ERRO] Erro ao preparar dados!")
        return
    
    print(f"[OK] Dados preparados")
    
    # Criar gráfico
    print("\nGerando gráfico...")
    criar_grafico_top5_ocupacoes_livros(ocupacoes, col_ocupacao)
    
    print("\n" + "=" * 70)
    print("[OK] Processo concluído com sucesso!")
    print("=" * 70)

def criar_serie_temporal_notebooks_livros(df, col_data, col_pessoa, col_tipo):
    """Cria série temporal com pessoas que pegaram notebooks e livros"""
    if not all([col_data, col_pessoa, col_tipo]):
        print(f"Colunas faltando - Data: {col_data}, Pessoa: {col_pessoa}, Tipo: {col_tipo}")
        return None
    
    # Converter tipo para string se necessário
    if df[col_tipo].dtype != 'object':
        df[col_tipo] = df[col_tipo].astype(str)
    
    # Filtrar apenas notebooks e livros
    mask = df[col_tipo].str.contains('notebook|livro|laptop|book', case=False, na=False)
    df_filtrado = df[mask].copy()
    
    if df_filtrado.empty:
        print("Nenhum registro encontrado com notebooks ou livros")
        return None
    
    # Remover linhas com data inválida
    df_filtrado = df_filtrado[df_filtrado[col_data].notna()].copy()
    
    if df_filtrado.empty:
        return None
    
    # Criar coluna de data (mensal)
    df_filtrado['data_mes'] = df_filtrado[col_data].dt.to_period('M')
    
    # Agrupar por pessoa e tipo para identificar quem pegou o quê
    pessoa_tipos = df_filtrado.groupby([col_pessoa, col_tipo]).size().reset_index(name='count')
    
    # Identificar pessoas que pegaram notebooks
    mask_notebooks = pessoa_tipos[col_tipo].str.contains('notebook|laptop', case=False, na=False)
    pessoas_notebooks = set(pessoa_tipos[mask_notebooks][col_pessoa].unique())
    
    # Identificar pessoas que pegaram livros
    mask_livros = pessoa_tipos[col_tipo].str.contains('livro|book', case=False, na=False)
    pessoas_livros = set(pessoa_tipos[mask_livros][col_pessoa].unique())
    
    # Categorizar pessoas
    pessoas_ambos = pessoas_notebooks & pessoas_livros
    pessoas_so_notebooks = pessoas_notebooks - pessoas_livros
    pessoas_so_livros = pessoas_livros - pessoas_notebooks
    
    # Classificando cada pessoa: ela pegou só notebooks, só livros, ou ambos?
    df_filtrado['categoria'] = df_filtrado.apply(
        lambda row: 'Notebooks e Livros' if row[col_pessoa] in pessoas_ambos
        else ('Somente Notebooks' if row[col_pessoa] in pessoas_so_notebooks
              else ('Somente Livros' if row[col_pessoa] in pessoas_so_livros else 'Outros')),
        axis=1
    )
    
    # Trabalhando só com as categorias que nos interessam
    df_filtrado = df_filtrado[df_filtrado['categoria'] != 'Outros']
    
    # Contando quantos empréstimos de cada categoria aconteceram em cada mês
    serie_temporal = df_filtrado.groupby(['data_mes', 'categoria']).size().reset_index(name='quantidade')
    serie_temporal['data_mes'] = serie_temporal['data_mes'].astype(str)
    
    return serie_temporal

def criar_dashboard():
    """Cria um painel completo com vários gráficos mostrando diferentes aspectos dos empréstimos"""
    print("=" * 60)
    print("Dashboard de Empréstimos - Gerando Visualizações")
    print("=" * 60)
    print("\nCarregando dados...")
    df = carregar_dados()
    
    if df is None or df.empty:
        print("Erro: Não foi possível carregar os dados.")
        print("Certifique-se de que existem arquivos 'emprestimos_*.xlsx' no diretório.")
        return
    
    print(f"[OK] Dados carregados: {len(df)} registros")
    
    # Organizando os dados para poder trabalhar com eles
    df, col_data, col_pessoa, col_tipo = preparar_dados(df)
    
    print(f"\nColunas identificadas:")
    print(f"  - Data: {col_data if col_data else 'NÃO ENCONTRADA'}")
    print(f"  - Pessoa: {col_pessoa if col_pessoa else 'NÃO ENCONTRADA'}")
    print(f"  - Tipo: {col_tipo if col_tipo else 'NÃO ENCONTRADA'}")
    print("\nGerando gráficos...")
    
    # Criando uma grande área para colocar vários gráficos organizados
    fig = plt.figure(figsize=(20, 16))
    gs = fig.add_gridspec(4, 3, hspace=0.3, wspace=0.3)
    
    # Preparando os dados da série temporal primeiro, porque vamos usar em outros gráficos também
    serie_temporal = criar_serie_temporal_notebooks_livros(df, col_data, col_pessoa, col_tipo)
    
    # Gráfico 1: Série Temporal mostrando como notebooks e livros variaram ao longo do tempo
    ax1 = fig.add_subplot(gs[0, :])
    if serie_temporal is not None and not serie_temporal.empty:
        categorias = sorted(serie_temporal['categoria'].unique())
        cores_serie = sns.color_palette("husl", len(categorias))
        for idx, categoria in enumerate(categorias):
            dados_cat = serie_temporal[serie_temporal['categoria'] == categoria].sort_values('data_mes')
            ax1.plot(dados_cat['data_mes'], dados_cat['quantidade'], 
                    marker='o', label=categoria, linewidth=2.5, markersize=6, color=cores_serie[idx])
        ax1.set_title('Série Temporal: Empréstimos de Notebooks e Livros', fontsize=14, fontweight='bold')
        ax1.set_xlabel('Mês', fontsize=12)
        ax1.set_ylabel('Quantidade de Empréstimos', fontsize=12)
        ax1.legend(loc='best', fontsize=10)
        ax1.tick_params(axis='x', rotation=45)
        ax1.grid(True, alpha=0.3)
    else:
        ax1.text(0.5, 0.5, 'Dados insuficientes para série temporal', 
                ha='center', va='center', transform=ax1.transAxes, fontsize=12)
        ax1.set_title('Série Temporal: Empréstimos de Notebooks e Livros', fontsize=14, fontweight='bold')
    
    # Gráfico 2: Pizza mostrando a distribuição de todos os tipos de itens
    ax2 = fig.add_subplot(gs[1, 0])
    if col_tipo:
        tipos = df[col_tipo].value_counts().head(8)
        if len(tipos) > 0:
            cores = sns.color_palette("Set3", len(tipos))
            # Se os nomes forem muito longos, vamos cortar para não ficar feio
            labels = [label[:20] + '...' if len(str(label)) > 20 else str(label) for label in tipos.index]
            ax2.pie(tipos.values, labels=labels, autopct='%1.1f%%', startangle=90, colors=cores)
            ax2.set_title('Distribuição por Tipo de Item', fontsize=12, fontweight='bold')
        else:
            ax2.text(0.5, 0.5, 'Sem dados', ha='center', va='center', transform=ax2.transAxes)
            ax2.set_title('Distribuição por Tipo de Item', fontsize=12, fontweight='bold')
    else:
        ax2.text(0.5, 0.5, 'Coluna de tipo não encontrada', ha='center', va='center', transform=ax2.transAxes)
        ax2.set_title('Distribuição por Tipo de Item', fontsize=12, fontweight='bold')
    
    # Gráfico 3: Pizza mostrando a distribuição entre notebooks e livros
    ax3 = fig.add_subplot(gs[1, 1])
    if serie_temporal is not None and not serie_temporal.empty:
        categorias_total = serie_temporal.groupby('categoria')['quantidade'].sum()
        cores = sns.color_palette("pastel", len(categorias_total))
        ax3.pie(categorias_total.values, labels=categorias_total.index, autopct='%1.1f%%', 
               startangle=90, colors=cores)
        ax3.set_title('Distribuição: Notebooks vs Livros', fontsize=12, fontweight='bold')
    
    # Gráfico 4: Heatmap mostrando empréstimos por mês e tipo de item
    ax4 = fig.add_subplot(gs[1, 2])
    if col_data and col_tipo:
        df_temp = df.copy()
        df_temp['mes'] = pd.to_datetime(df_temp[col_data], errors='coerce').dt.month
        df_temp = df_temp[df_temp['mes'].notna()]
        if not df_temp.empty:
            # Vamos focar só nos 10 tipos mais comuns para não ficar muito grande
            top_tipos = df_temp[col_tipo].value_counts().head(10).index
            df_temp = df_temp[df_temp[col_tipo].isin(top_tipos)]
            heatmap_data = df_temp.groupby(['mes', col_tipo]).size().unstack(fill_value=0)
            if not heatmap_data.empty:
                sns.heatmap(heatmap_data, annot=True, fmt='d', cmap='YlOrRd', ax=ax4, 
                           cbar_kws={'label': 'Quantidade'}, linewidths=0.5)
                ax4.set_title('Heatmap: Empréstimos por Mês e Tipo', fontsize=12, fontweight='bold')
                ax4.set_xlabel('Tipo de Item', fontsize=10)
                ax4.set_ylabel('Mês', fontsize=10)
            else:
                ax4.text(0.5, 0.5, 'Sem dados', ha='center', va='center', transform=ax4.transAxes)
                ax4.set_title('Heatmap: Empréstimos por Mês e Tipo', fontsize=12, fontweight='bold')
        else:
            ax4.text(0.5, 0.5, 'Sem dados de data', ha='center', va='center', transform=ax4.transAxes)
            ax4.set_title('Heatmap: Empréstimos por Mês e Tipo', fontsize=12, fontweight='bold')
    else:
        ax4.text(0.5, 0.5, 'Dados insuficientes', ha='center', va='center', transform=ax4.transAxes)
        ax4.set_title('Heatmap: Empréstimos por Mês e Tipo', fontsize=12, fontweight='bold')
    
    # Gráfico 5: Barras mostrando as 10 pessoas que mais fizeram empréstimos
    ax5 = fig.add_subplot(gs[2, 0])
    if col_pessoa:
        top_pessoas = df[col_pessoa].value_counts().head(10)
        sns.barplot(x=top_pessoas.values, y=top_pessoas.index, palette='viridis', ax=ax5)
        ax5.set_title('Top 10: Pessoas que mais Emprestaram', fontsize=12, fontweight='bold')
        ax5.set_xlabel('Quantidade de Empréstimos', fontsize=10)
        ax5.set_ylabel('Pessoa', fontsize=10)
    
    # Gráfico 6: Barras mostrando quantos empréstimos aconteceram em cada ano
    ax6 = fig.add_subplot(gs[2, 1])
    if 'ano' in df.columns:
        emprestimos_ano = df['ano'].value_counts().sort_index()
        sns.barplot(x=emprestimos_ano.index, y=emprestimos_ano.values, palette='coolwarm', ax=ax6)
        ax6.set_title('Empréstimos por Ano', fontsize=12, fontweight='bold')
        ax6.set_xlabel('Ano', fontsize=10)
        ax6.set_ylabel('Quantidade', fontsize=10)
        ax6.tick_params(axis='x', rotation=45)
    
    # Gráfico 7: Heatmap mostrando a evolução dos empréstimos ao longo do tempo
    ax7 = fig.add_subplot(gs[2, 2])
    if col_data:
        df['mes_ano'] = pd.to_datetime(df[col_data], errors='coerce').dt.to_period('M')
        if col_tipo:
            pivot_data = df.groupby(['mes_ano', col_tipo]).size().unstack(fill_value=0)
            if not pivot_data.empty:
                sns.heatmap(pivot_data.T, annot=False, cmap='RdYlBu_r', ax=ax7, cbar_kws={'label': 'Quantidade'})
                ax7.set_title('Heatmap: Empréstimos ao Longo do Tempo', fontsize=12, fontweight='bold')
                ax7.set_xlabel('Mês/Ano', fontsize=10)
                ax7.set_ylabel('Tipo de Item', fontsize=10)
                ax7.tick_params(axis='x', rotation=90)
    
    # Gráfico 8: Barras empilhadas mostrando notebooks e livros mês a mês
    ax8 = fig.add_subplot(gs[3, :])
    if serie_temporal is not None and not serie_temporal.empty:
        pivot_serie = serie_temporal.pivot(index='data_mes', columns='categoria', values='quantidade').fillna(0)
        pivot_serie = pivot_serie.sort_index()
        cores_barras = sns.color_palette("Set2", len(pivot_serie.columns))
        pivot_serie.plot(kind='bar', stacked=True, ax=ax8, color=cores_barras, width=0.8)
        ax8.set_title('Empréstimos Acumulados: Notebooks e Livros por Mês', fontsize=12, fontweight='bold')
        ax8.set_xlabel('Mês', fontsize=10)
        ax8.set_ylabel('Quantidade de Empréstimos', fontsize=10)
        ax8.legend(title='Categoria', fontsize=9)
        ax8.tick_params(axis='x', rotation=45)
        ax8.grid(True, alpha=0.3, axis='y')
    else:
        ax8.text(0.5, 0.5, 'Dados insuficientes', ha='center', va='center', transform=ax8.transAxes)
        ax8.set_title('Empréstimos Acumulados: Notebooks e Livros por Mês', fontsize=12, fontweight='bold')
    
    # Adicionando um título geral para o dashboard
    plt.suptitle('Dashboard de Empréstimos - Análise Completa', fontsize=16, fontweight='bold', y=0.995)
    plt.tight_layout()
    plt.savefig('dashboard_emprestimos.png', dpi=300, bbox_inches='tight')
    print("\n" + "=" * 60)
    print("✓ Dashboard gerado com sucesso!")
    print("✓ Arquivo salvo como 'dashboard_emprestimos.png'")
    print("=" * 60)
    plt.show()

def criar_serie_temporal_notebooks_livros_grafico():
    """Função principal para criar gráfico de série temporal de notebooks e livros por ano"""
    print("=" * 70)
    print("Série Temporal de Empréstimos de Notebooks e Livros (2014-2024)")
    print("=" * 70)
    print("\nCarregando dados de 2014 a 2024...")
    
    # Carregar dados
    df = carregar_dados()
    
    if df is None or df.empty:
        print("\n[ERRO] Erro: Não foi possível carregar os dados.")
        return
    
    # Organizando os dados (isso padroniza os nomes das colunas)
    df, col_data, col_pessoa, col_tipo = preparar_dados(df)
    
    # Procurando especificamente pela coluna que tem os nomes dos tipos (livro, notebook, etc)
    if col_tipo is None or 'nome_tipo_obra' not in col_tipo:
        # Tentando encontrar a coluna correta
        for col in df.columns:
            if 'nome_tipo_obra' in col:
                col_tipo = col
                break
    
    if col_tipo is None:
        print("\n[ERRO] Erro: Coluna 'Nome tipo obra' não encontrada!")
        print("Colunas disponíveis:")
        for col in df.columns:
            print(f"  - {col}")
        return
    
    print(f"[OK] Coluna de tipo identificada: '{col_tipo}'")
    
    # Mostrando um resumo dos tipos que encontramos
    print(f"\nValores únicos na coluna '{col_tipo}' (top 10):")
    print(df[col_tipo].value_counts().head(10))
    
    # Organizando os dados para a série temporal
    print("\nPreparando dados para a série temporal...")
    serie_temporal = preparar_dados_serie_temporal_notebooks_livros(df, col_tipo)
    
    if serie_temporal is None:
        print("\n[ERRO] Erro ao preparar dados!")
        return
    
    print(f"[OK] Dados preparados: {len(serie_temporal)} registros")
    
    # Desenhando o gráfico
    print("\nGerando gráfico...")
    criar_grafico_serie_temporal_notebooks_livros(serie_temporal)
    
    print("\n" + "=" * 70)
    print("[OK] Processo concluído com sucesso!")
    print("=" * 70)

if __name__ == "__main__":
    # Para gerar o dashboard completo:
    # criar_dashboard()
    
    # Para gerar apenas o gráfico de série temporal de notebooks e livros:
    # criar_serie_temporal_notebooks_livros_grafico()
    
    # Para gerar o gráfico das top 5 ocupações em empréstimos de livros:
    # criar_top5_ocupacoes_livros_grafico()
    
    # Para gerar o gráfico das top 10 ocupações em empréstimos:
    # criar_top10_ocupacoes_grafico()
    
    # Para gerar o gráfico de pizza de categorias de usuário:
    # criar_pizza_categorias_usuario_grafico()
    
    # Para gerar o gráfico de barras de categorias de idade:
    # criar_barras_categorias_idade_grafico()
    
    # Para gerar o gráfico de notebooks e livros por categoria de idade:
    # criar_notebooks_livros_por_idade_grafico()
    
    # Para gerar o gráfico de série temporal mensal de 2024:
    criar_serie_temporal_2024_grafico()


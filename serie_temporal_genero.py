import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import glob
from datetime import datetime

# Configuração do estilo
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (14, 8)
plt.rcParams['font.size'] = 11

def carregar_dados():
    """Carrega todos os arquivos de empréstimos de 2014 a 2024"""
    arquivos = glob.glob('emprestimos_*.xlsx')
    dfs = []
    
    for arquivo in sorted(arquivos):
        try:
            # Extrair ano do nome do arquivo
            ano = arquivo.split('_')[1].split('.')[0]
            ano_int = int(ano)
            
            # Carregar apenas arquivos de 2014 a 2024
            if 2014 <= ano_int <= 2024:
                df = pd.read_excel(arquivo)
                df['ano'] = ano_int
                dfs.append(df)
                print(f"[OK] Carregado: {arquivo} ({len(df)} registros)")
        except Exception as e:
            print(f"[ERRO] Erro ao ler {arquivo}: {e}")
    
    if dfs:
        df_completo = pd.concat(dfs, ignore_index=True)
        print(f"\nTotal de registros carregados: {len(df_completo)}")
        return df_completo
    return None

def identificar_colunas(df):
    """Identifica as colunas importantes"""
    # Normalizar nomes de colunas
    df.columns = df.columns.str.strip()
    
    # Procurar coluna de gênero
    col_genero = None
    possiveis_generos = ['Gênero', 'Genero', 'Género', 'genero', 'gênero', 'género', 
                         'Sexo', 'sexo', 'gender', 'Gender']
    for col in df.columns:
        if col in possiveis_generos or col.strip() in possiveis_generos:
            col_genero = col
            break
    
    # Se não encontrou exato, procurar por substring
    if not col_genero:
        for col in df.columns:
            col_lower = col.lower().strip()
            if 'gênero' in col_lower or 'genero' in col_lower or 'género' in col_lower or 'sexo' in col_lower:
                col_genero = col
                break
    
    return col_genero

def preparar_dados_serie_temporal(df, col_genero):
    """Prepara os dados para a série temporal por gênero"""
    if col_genero is None:
        print("Erro: Coluna de gênero não encontrada!")
        return None
    
    # Normalizar valores de gênero
    df[col_genero] = df[col_genero].astype(str).str.strip()
    
    # Mapear valores para Masculino/Feminino
    # Normalizar diferentes variações
    df['genero_normalizado'] = df[col_genero].str.lower()
    
    # Identificar masculino
    mask_masculino = df['genero_normalizado'].str.contains(
        'masculino|m|male|homem|man', case=False, na=False
    )
    
    # Identificar feminino
    mask_feminino = df['genero_normalizado'].str.contains(
        'feminino|f|female|mulher|woman', case=False, na=False
    )
    
    # Criar coluna categorizada
    df['genero_categoria'] = 'Outros'
    df.loc[mask_masculino, 'genero_categoria'] = 'Masculino'
    df.loc[mask_feminino, 'genero_categoria'] = 'Feminino'
    
    # Filtrar apenas Masculino e Feminino
    df_filtrado = df[df['genero_categoria'].isin(['Masculino', 'Feminino'])].copy()
    
    if df_filtrado.empty:
        print("Erro: Nenhum registro com gênero Masculino ou Feminino encontrado!")
        print(f"Valores únicos na coluna '{col_genero}':")
        print(df[col_genero].value_counts().head(10))
        return None
    
    # Agrupar por ano e gênero
    serie_temporal = df_filtrado.groupby(['ano', 'genero_categoria']).size().reset_index(name='quantidade')
    
    # Garantir que todos os anos de 2014 a 2024 estejam presentes
    todos_anos = pd.DataFrame({'ano': range(2014, 2025)})
    todos_generos = pd.DataFrame({'genero_categoria': ['Masculino', 'Feminino']})
    
    # Criar combinações completas
    combinacoes = todos_anos.merge(todos_generos, how='cross')
    serie_temporal = combinacoes.merge(serie_temporal, on=['ano', 'genero_categoria'], how='left')
    serie_temporal['quantidade'] = serie_temporal['quantidade'].fillna(0)
    
    # Ordenar por ano
    serie_temporal = serie_temporal.sort_values('ano')
    
    return serie_temporal

def criar_grafico_serie_temporal(serie_temporal):
    """Cria o gráfico de série temporal por gênero"""
    if serie_temporal is None or serie_temporal.empty:
        print("Erro: Dados insuficientes para criar o gráfico!")
        return
    
    # Criar figura
    fig, ax = plt.subplots(figsize=(14, 8))
    
    # Separar dados por gênero
    dados_masculino = serie_temporal[serie_temporal['genero_categoria'] == 'Masculino']
    dados_feminino = serie_temporal[serie_temporal['genero_categoria'] == 'Feminino']
    
    # Criar gráfico de linha
    ax.plot(dados_masculino['ano'], dados_masculino['quantidade'], 
            marker='o', linewidth=2.5, markersize=8, label='Masculino', color='#2E86AB')
    ax.plot(dados_feminino['ano'], dados_feminino['quantidade'], 
            marker='s', linewidth=2.5, markersize=8, label='Feminino', color='#A23B72')
    
    # Configurar título e labels
    ax.set_title(
        'Série Temporal de Empréstimos por Gênero (2014-2024)',
        fontsize=16,
        fontweight='bold',
        pad=20
    )
    ax.set_xlabel('Ano', fontsize=13, fontweight='bold')
    ax.set_ylabel('Quantidade de Empréstimos', fontsize=13, fontweight='bold')
    
    # Configurar eixo X com todos os anos
    ax.set_xticks(range(2014, 2025))
    ax.set_xticklabels(range(2014, 2025), rotation=0)
    
    # Adicionar grade
    ax.grid(True, alpha=0.3, linestyle='--')
    
    # Adicionar legenda
    ax.legend(loc='best', fontsize=12, framealpha=0.9)
    
    # Ajustar layout
    plt.tight_layout()
    
    # Salvar figura
    plt.savefig('serie_temporal_genero.png', dpi=300, bbox_inches='tight')
    print("\n[OK] Gráfico salvo como 'serie_temporal_genero.png'")
    
    # Mostrar estatísticas
    print("\nEstatísticas:")
    print(f"Total Masculino: {dados_masculino['quantidade'].sum():.0f}")
    print(f"Total Feminino: {dados_feminino['quantidade'].sum():.0f}")
    
    # Mostrar figura
    plt.show()

def main():
    """Função principal"""
    print("=" * 70)
    print("Série Temporal de Empréstimos por Gênero (2014-2024)")
    print("=" * 70)
    print("\nCarregando dados de 2014 a 2024...")
    
    # Carregar dados
    df = carregar_dados()
    
    if df is None or df.empty:
        print("\n[ERRO] Erro: Não foi possível carregar os dados.")
        return
    
    # Identificar coluna de gênero
    print("\nIdentificando coluna de gênero...")
    col_genero = identificar_colunas(df)
    
    if col_genero is None:
        print("\n[ERRO] Erro: Coluna de gênero não encontrada!")
        print("Colunas disponíveis:")
        for col in df.columns[:20]:
            print(f"  - {col}")
        return
    
    print(f"[OK] Coluna de gênero identificada: '{col_genero}'")
    
    # Verificar valores únicos
    print(f"\nValores únicos na coluna '{col_genero}':")
    print(df[col_genero].value_counts().head(10))
    
    # Preparar dados para série temporal
    print("\nPreparando dados para a série temporal...")
    serie_temporal = preparar_dados_serie_temporal(df, col_genero)
    
    if serie_temporal is None:
        print("\n[ERRO] Erro ao preparar dados!")
        return
    
    print(f"[OK] Dados preparados: {len(serie_temporal)} registros")
    
    # Criar gráfico
    print("\nGerando gráfico...")
    criar_grafico_serie_temporal(serie_temporal)
    
    print("\n" + "=" * 70)
    print("[OK] Processo concluído com sucesso!")
    print("=" * 70)

if __name__ == "__main__":
    main()


import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import glob
from datetime import datetime

# Vamos configurar o visual dos nossos gráficos para ficarem bonitos e consistentes
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (14, 10)
plt.rcParams['font.size'] = 11

def carregar_dados():
    """Busca todos os arquivos de empréstimos e junta tudo em um único lugar"""
    arquivos = glob.glob('emprestimos_*.xlsx')
    dfs = []
    
    # Para cada arquivo encontrado, vamos tentar ler
    for arquivo in sorted(arquivos):
        try:
            # Pegando o ano do nome do arquivo (ex: "emprestimos_2024.xlsx" vira 2024)
            ano = arquivo.split('_')[1].split('.')[0]
            ano_int = int(ano)
            
            # Só vamos trabalhar com arquivos de 2014 a 2024
            if 2014 <= ano_int <= 2024:
                df = pd.read_excel(arquivo)
                df['ano'] = ano_int
                dfs.append(df)
                print(f"[OK] Carregado: {arquivo} ({len(df)} registros)")
        except Exception as e:
            print(f"[ERRO] Erro ao ler {arquivo}: {e}")
    
    # Se conseguimos ler pelo menos um arquivo, juntamos tudo
    if dfs:
        df_completo = pd.concat(dfs, ignore_index=True)
        print(f"\nTotal de registros carregados: {len(df_completo)}")
        return df_completo
    return None

def identificar_coluna_data(df):
    """Procura a coluna que tem a data e hora do empréstimo"""
    # Removendo espaços extras dos nomes das colunas
    df.columns = df.columns.str.strip()
    
    # Lista de nomes que a coluna de data pode ter
    possiveis_datas = [
        'Data de empréstimo',
        'Data empréstimo',
        'Data de emprestimo',
        'Data emprestimo',
        'data_emprestimo',
        'data',
        'date',
        'Data de retirada',
        'Data retirada',
        'data_retirada',
        'datetime',
        'dt'
    ]
    
    # Procurando a coluna de data
    for col in df.columns:
        col_lower = col.lower().strip()
        for possivel in possiveis_datas:
            if possivel.lower() in col_lower or col_lower in possivel.lower():
                # Verificando se a coluna realmente tem dados
                if df[col].notna().sum() > 0:
                    return col
    
    # Se não encontramos pelo nome, vamos olhar o tipo de dado
    # Se for uma data mesmo, vamos usar ela
    for col in df.columns:
        if df[col].dtype == 'datetime64[ns]':
            return col
    
    return None

def preparar_dados_heatmap(df, col_data):
    """Organiza os dados para o heatmap: extraindo a hora e o dia da semana de cada empréstimo"""
    if col_data is None:
        print("Erro: Coluna de data não encontrada!")
        return None
    
    # Convertendo as datas para um formato que o Python entende
    df[col_data] = pd.to_datetime(df[col_data], errors='coerce')
    
    # Removendo registros onde não conseguimos converter a data
    df = df[df[col_data].notna()].copy()
    
    if df.empty:
        print("Erro: Nenhum registro com data válida encontrado!")
        return None
    
    # Extraindo a hora (0 a 23) e o dia da semana de cada data
    df['hora'] = df[col_data].dt.hour
    df['dia_semana'] = df[col_data].dt.day_name()
    
    # Focando só nas horas que fazem sentido (7h da manhã até 22h da noite)
    df = df[(df['hora'] >= 7) & (df['hora'] <= 22)].copy()
    
    # Traduzindo os dias da semana para português
    dias_traducao = {
        'Monday': 'Segunda',
        'Tuesday': 'Terça',
        'Wednesday': 'Quarta',
        'Thursday': 'Quinta',
        'Friday': 'Sexta',
        'Saturday': 'Sábado',
        'Sunday': 'Domingo'
    }
    df['dia_semana'] = df['dia_semana'].map(dias_traducao)
    
    # Filtrar apenas dias úteis (Segunda a Sexta), removendo Sábado e Domingo
    df = df[df['dia_semana'].isin(['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta'])].copy()
    
    # Ordenar dias da semana na ordem correta (apenas dias úteis)
    ordem_dias = ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta']
    df['dia_semana'] = pd.Categorical(df['dia_semana'], categories=ordem_dias, ordered=True)
    
    # Agrupar por hora e dia da semana
    heatmap_data = df.groupby(['hora', 'dia_semana'], observed=True).size().reset_index(name='quantidade')
    
    # Criar pivot table para o heatmap (horas como índice, dias como colunas)
    pivot_table = heatmap_data.pivot(index='hora', columns='dia_semana', values='quantidade').fillna(0)
    
    # Garantir que todas as horas de 7 a 22 estejam presentes
    todas_horas = pd.DataFrame({'hora': range(7, 23)})  # 7 a 22
    pivot_table = todas_horas.merge(pivot_table.reset_index(), on='hora', how='left').set_index('hora').fillna(0)
    
    # Garantir que todos os dias da semana estejam presentes
    for dia in ordem_dias:
        if dia not in pivot_table.columns:
            pivot_table[dia] = 0
    
    # Reordenar colunas
    pivot_table = pivot_table[ordem_dias]
    
    # Transpor: dias no eixo Y (linhas), horas no eixo X (colunas)
    # E inverter a ordem dos dias para ficar Segunda embaixo e Sexta no topo
    pivot_table = pivot_table.T
    pivot_table = pivot_table.iloc[::-1]  # Inverter ordem das linhas
    
    return pivot_table

def criar_heatmap(pivot_table):
    """Cria o heatmap de empréstimos por hora e dia da semana"""
    if pivot_table is None or pivot_table.empty:
        print("Erro: Dados insuficientes para criar o heatmap!")
        return
    
    # Criar figura
    fig, ax = plt.subplots(figsize=(14, 6))
    
    # Criar heatmap com gradiente verde
    sns.heatmap(
        pivot_table,
        annot=True,
        fmt='.0f',
        cmap='Greens',
        cbar_kws={'label': 'Quantidade'},
        linewidths=0.5,
        linecolor='white',
        ax=ax,
        vmin=0,
        annot_kws={'fontsize': 9}
    )
    
    # Configurar título e labels
    ax.set_title(
        'Heatmap de empréstimos (dia x hora)',
        fontsize=16,
        fontweight='bold',
        pad=15
    )
    ax.set_xlabel('Hora', fontsize=12, fontweight='bold')
    ax.set_ylabel('Dia da Semana', fontsize=12, fontweight='bold')
    
    # Configurar ticks do eixo X (horas de 7 a 22)
    horas = range(7, 23)  # 7 a 22
    ax.set_xticks(range(len(horas)))
    ax.set_xticklabels([f'{h:02d}:00' for h in horas], rotation=0)
    
    # Configurar ticks do eixo Y (dias da semana já estão corretos após transposição e inversão)
    ax.set_yticklabels(ax.get_yticklabels(), rotation=0)
    
    # Ajustar layout
    plt.tight_layout()
    
    # Salvar figura
    plt.savefig('heatmap_horas_dias.png', dpi=300, bbox_inches='tight')
    print("\n[OK] Heatmap salvo como 'heatmap_horas_dias.png'")
    
    # Mostrar figura
    plt.show()

def main():
    """Função principal"""
    print("=" * 70)
    print("Heatmap de Empréstimos: Horas do Dia vs Dias da Semana")
    print("=" * 70)
    print("\nCarregando dados de 2014 a 2024...")
    
    # Carregar dados
    df = carregar_dados()
    
    if df is None or df.empty:
        print("\n[ERRO] Erro: Não foi possível carregar os dados.")
        return
    
    # Identificar coluna de data
    print("\nIdentificando coluna de data...")
    col_data = identificar_coluna_data(df)
    
    if col_data is None:
        print("\n[ERRO] Erro: Coluna de data não encontrada!")
        print("Colunas disponíveis:")
        for col in df.columns:
            print(f"  - {col}")
        return
    
    print(f"[OK] Coluna de data identificada: '{col_data}'")
    
    # Preparar dados para heatmap
    print("\nPreparando dados para o heatmap...")
    pivot_table = preparar_dados_heatmap(df, col_data)
    
    if pivot_table is None:
        print("\n[ERRO] Erro ao preparar dados!")
        return
    
    print(f"[OK] Dados preparados: {pivot_table.shape[0]} horas x {pivot_table.shape[1]} dias")
    print(f"[OK] Total de empréstimos: {pivot_table.sum().sum():.0f}")
    
    # Criar heatmap
    print("\nGerando heatmap...")
    criar_heatmap(pivot_table)
    
    print("\n" + "=" * 70)
    print("[OK] Processo concluído com sucesso!")
    print("=" * 70)

if __name__ == "__main__":
    main()


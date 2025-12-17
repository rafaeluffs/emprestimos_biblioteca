import glob
import os
import math

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


sns.set_style("whitegrid")
plt.rcParams["figure.figsize"] = (8, 8)
plt.rcParams["font.size"] = 11


def carregar_dados():
    """Busca todos os arquivos de empréstimos e junta tudo em um único lugar"""
    arquivos = sorted(glob.glob("emprestimos_*.xlsx"))
    dfs = []

    # Para cada arquivo encontrado, vamos tentar ler
    for arquivo in arquivos:
        try:
            # Pegando o ano do nome do arquivo (ex: "emprestimos_2024.xlsx" vira 2024)
            ano = int(os.path.basename(arquivo).split("_")[1].split(".")[0])
            # Só vamos trabalhar com arquivos de 2014 a 2024
            if 2014 <= ano <= 2024:
                df = pd.read_excel(arquivo)
                df["ano"] = ano
                dfs.append(df)
                print(f"[OK] Carregado: {arquivo} ({len(df)} registros)")
        except Exception as e:
            print(f"[ERRO] Não foi possível ler {arquivo}: {e}")

    if not dfs:
        return None

    # Juntando todos os arquivos em um único DataFrame
    df_all = pd.concat(dfs, ignore_index=True)
    print(f"\nTotal de registros carregados: {len(df_all)}")
    return df_all


def identificar_colunas(df: pd.DataFrame):
    """Procura as colunas que têm gênero e as datas de devolução (prevista e efetiva)"""
    # Removendo espaços extras dos nomes das colunas
    df.columns = df.columns.str.strip()
    col_genero = None
    col_prevista = None
    col_efetiva = None

    # Procurando cada coluna que precisamos
    for c in df.columns:
        c_low = c.lower().strip()
        # Procurando a coluna de gênero
        if col_genero is None and ("gênero" in c_low or "genero" in c_low or "sexo" in c_low):
            col_genero = c
        # Procurando a coluna de data de devolução prevista
        if col_prevista is None and ("devolu\u00e7\u00e3o prevista" in c_low or "dev_prevista" in c_low):
            col_prevista = c
        # Procurando a coluna de data de devolução efetiva
        if col_efetiva is None and ("devolu\u00e7\u00e3o efetiva" in c_low or "dev_efetiva" in c_low):
            col_efetiva = c
    return col_genero, col_prevista, col_efetiva


def preparar_dados(df: pd.DataFrame, col_genero: str, col_prevista: str, col_efetiva: str):
    """Organiza os dados para descobrir quantos empréstimos atrasados cada gênero teve"""
    if not all([col_genero, col_prevista, col_efetiva]):
        print(
            f"[ERRO] Colunas não encontradas. "
            f"Gênero: {col_genero}, Prevista: {col_prevista}, Efetiva: {col_efetiva}"
        )
        return None

    # Convertendo as datas para um formato que o Python entende
    df[col_prevista] = pd.to_datetime(df[col_prevista], errors="coerce")
    df[col_efetiva] = pd.to_datetime(df[col_efetiva], errors="coerce")

    # Trabalhando só com registros que têm ambas as datas válidas
    df_valid = df[df[col_prevista].notna() & df[col_efetiva].notna()].copy()
    if df_valid.empty:
        print("[ERRO] Nenhum registro com datas de devolução válidas.")
        return None

    # Um empréstimo está atrasado se a data de devolução efetiva é depois da prevista
    df_valid["atrasado"] = df_valid[col_efetiva] > df_valid[col_prevista]
    df_atraso = df_valid[df_valid["atrasado"]].copy()
    if df_atraso.empty:
        print("[ERRO] Nenhum empréstimo atrasado encontrado.")
        return None

    # Limpando e padronizando os valores de gênero
    df_atraso[col_genero] = df_atraso[col_genero].astype(str).str.strip()
    genero_norm = df_atraso[col_genero].str.lower()

    # Classificando em Masculino ou Feminino baseado na primeira letra
    df_atraso["genero_categoria"] = "Outros"
    df_atraso.loc[genero_norm.str.contains("m", na=False), "genero_categoria"] = "Masculino"
    df_atraso.loc[genero_norm.str.contains("f", na=False), "genero_categoria"] = "Feminino"

    # Focando só em Masculino e Feminino
    df_atraso = df_atraso[df_atraso["genero_categoria"].isin(["Masculino", "Feminino"])]
    if df_atraso.empty:
        print("[ERRO] Nenhum atraso encontrado para gêneros Masculino/Feminino.")
        return None

    # Contando quantos atrasos cada gênero teve
    contagem = df_atraso["genero_categoria"].value_counts().reindex(["Masculino", "Feminino"]).fillna(0)
    return contagem


def plotar_pizza(contagem: pd.Series):
    """Plota gráfico de pizza com o número total de empréstimos atrasados por gênero."""
    if contagem is None or contagem.sum() == 0:
        print("[ERRO] Dados insuficientes para plotar.")
        return

    labels = contagem.index.tolist()
    valores = contagem.values
    total = valores.sum()
    
    # Calcular porcentagens
    porcentagens = [(val / total) * 100 for val in valores]
    
    # Cores mais bonitas e profissionais
    cores = ['#2E86AB', '#A23B72']  # Azul para Masculino, Rosa para Feminino
    
    # Criar figura com fundo branco limpo
    fig, ax = plt.subplots(figsize=(10, 9))
    fig.patch.set_facecolor('white')
    
    # Criar gráfico de pizza
    wedges, texts, autotexts = ax.pie(
        valores,
        labels=None,  # Remover labels das fatias
        autopct='',
        startangle=90,
        colors=cores,
        textprops={"fontsize": 13, "fontweight": "bold"},
        explode=(0.05, 0.05),  # Separar ligeiramente as fatias
        shadow=True,  # Adicionar sombra para profundidade
        wedgeprops={'edgecolor': 'white', 'linewidth': 2}  # Borda branca entre fatias
    )
    
    # Adicionar porcentagens dentro das fatias
    for i, (wedge, pct) in enumerate(zip(wedges, porcentagens)):
        # Calcular posição do texto no centro de cada fatia
        ang = (wedge.theta2 + wedge.theta1) / 2.0
        x = 0.6 * math.cos(math.radians(ang))
        y = 0.6 * math.sin(math.radians(ang))
        
        # Adicionar texto com porcentagem
        ax.text(
            x, y,
            f'{pct:.1f}%',
            ha='center',
            va='center',
            fontsize=16,
            fontweight='bold',
            color='white',
            bbox=dict(boxstyle='round,pad=0.3', facecolor='black', alpha=0.6, edgecolor='none')
        )
    
    # Criar legenda elegante com estilo similar à imagem anexada
    legend_labels = [f'{label}: {int(val)}' for label, val in zip(labels, valores)]
    legend = ax.legend(
        wedges,
        legend_labels,
        loc="center",
        bbox_to_anchor=(0.5, -0.1),
        fontsize=14,
        frameon=True,
        fancybox=True,
        shadow=True,
        framealpha=0.95,
        edgecolor='#E0E0E0',
        facecolor='#F8F8F8',
        ncol=2,
        columnspacing=1.5,
        handlelength=1.5,
        handletextpad=0.5
    )
    
    # Ajustar estilo do texto da legenda
    for text in legend.get_texts():
        text.set_color('#333333')
        text.set_fontweight('normal')
    
    # Título mais elegante
    ax.set_title(
        "Empréstimos atrasados por gênero (2014-2024)",
        fontsize=18,
        fontweight='bold',
        pad=20,
        color='#2C3E50'
    )

    # Garantir formato circular
    ax.axis("equal")

    plt.tight_layout()
    plt.savefig("pizza_atrasos_genero.png", dpi=300, bbox_inches="tight", facecolor='white', pad_inches=0.2)
    print("\n[OK] Gráfico salvo como 'pizza_atrasos_genero.png'")
    plt.show()


def main():
    print("=" * 70)
    print("Gráfico de pizza - Empréstimos atrasados por gênero (2014-2024)")
    print("=" * 70)

    df = carregar_dados()
    if df is None or df.empty:
        print("[ERRO] Não foi possível carregar dados.")
        return

    col_genero, col_prevista, col_efetiva = identificar_colunas(df)
    print(f"[INFO] Coluna gênero: {col_genero}")
    print(f"[INFO] Coluna devolução prevista: {col_prevista}")
    print(f"[INFO] Coluna devolução efetiva: {col_efetiva}")

    contagem = preparar_dados(df, col_genero, col_prevista, col_efetiva)
    if contagem is None:
        return

    print("\nQuantidade de empréstimos atrasados por gênero:")
    print(contagem)

    plotar_pizza(contagem)


if __name__ == "__main__":
    main()



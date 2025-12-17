import glob
import os
from textwrap import fill

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


sns.set_style("whitegrid")
plt.rcParams["figure.figsize"] = (14, 8)
plt.rcParams["font.size"] = 11


def carregar_dados():
    """Carrega todos os arquivos de empréstimos de 2014 a 2024."""
    arquivos = sorted(glob.glob("emprestimos_*.xlsx"))
    dfs = []

    for arquivo in arquivos:
        try:
            ano = int(os.path.basename(arquivo).split("_")[1].split(".")[0])
            if 2014 <= ano <= 2024:
                df = pd.read_excel(arquivo)
                df["ano"] = ano
                dfs.append(df)
                print(f"[OK] Carregado: {arquivo} ({len(df)} registros)")
        except Exception as e:
            print(f"[ERRO] Não foi possível ler {arquivo}: {e}")

    if not dfs:
        return None

    df_all = pd.concat(dfs, ignore_index=True)
    print(f"\nTotal de registros carregados: {len(df_all)}")
    return df_all


def identificar_colunas(df: pd.DataFrame):
    """Identifica colunas de título e tipo de obra (para filtrar livros)."""
    df.columns = df.columns.str.strip()
    col_titulo = None
    col_tipo = None

    poss_titulo = ["título", "titulo", "t\u00edtulo", "title"]

    for c in df.columns:
        c_low = c.lower().strip()
        if col_titulo is None and any(p in c_low for p in poss_titulo):
            col_titulo = c
        if col_tipo is None and "nome tipo obra" in c_low:
            col_tipo = c
        if col_titulo and col_tipo:
            break

    return col_titulo, col_tipo


def preparar_dados(df: pd.DataFrame, col_titulo: str, col_tipo: str):
    """Retorna DataFrame com os 10 livros mais emprestados (2014-2024)."""
    if col_titulo is None or col_tipo is None:
        print(f"[ERRO] Colunas não encontradas. Título: {col_titulo}, Tipo: {col_tipo}")
        return None

    # Filtrar apenas LIVROS
    df[col_tipo] = df[col_tipo].astype(str).str.lower()
    mask_livros = df[col_tipo].str.contains("livro", na=False)
    df = df[mask_livros].copy()

    if df.empty:
        print("[ERRO] Nenhum registro de LIVROS encontrado.")
        return None

    # Normalizar título
    df[col_titulo] = df[col_titulo].astype(str).str.strip()

    # Contar empréstimos por título
    ranking = (
        df.groupby(col_titulo)
        .size()
        .reset_index(name="quantidade")
        .sort_values("quantidade", ascending=False)
        .head(10)
    )

    if ranking.empty:
        print("[ERRO] Ranking vazio.")
        return None

    # Ordenar do maior para o menor também na visualização
    ranking = ranking.sort_values("quantidade", ascending=False)
    return ranking


def plotar_top10(ranking: pd.DataFrame, col_titulo: str):
    """Plota gráfico de barras horizontal com os 10 livros mais emprestados."""
    if ranking is None or ranking.empty:
        print("[ERRO] Dados insuficientes para plotar.")
        return

    # Criar versão 'quebrada' dos títulos para facilitar leitura no gráfico
    # quebra em múltiplas linhas a cada ~35 caracteres
    ranking = ranking.copy()
    ranking["titulo_wrapped"] = ranking[col_titulo].apply(lambda t: fill(str(t), 35))

    fig, ax = plt.subplots(figsize=(14, 8))

    # Garantir ordem do maior para o menor nas barras (topo = maior)
    ranking = ranking.sort_values("quantidade", ascending=True)

    # Gráfico de barras horizontal para facilitar leitura dos títulos
    sns.barplot(
        data=ranking,
        x="quantidade",
        y="titulo_wrapped",
        palette="viridis",
        ax=ax,
    )

    # Rótulos nos valores
    for p in ax.patches:
        width = p.get_width()
        ax.annotate(
            f"{int(width)}",
            (width, p.get_y() + p.get_height() / 2),
            ha="left",
            va="center",
            fontsize=10,
            fontweight="bold",
            xytext=(3, 0),
            textcoords="offset points",
        )

    ax.set_title(
        "Top 10 livros mais emprestados (2014-2024)",
        fontsize=16,
        fontweight="bold",
        pad=15,
    )
    ax.set_xlabel("Quantidade de Empréstimos", fontsize=12, fontweight="bold")
    ax.set_ylabel("Título do Livro", fontsize=12, fontweight="bold")

    plt.tight_layout()
    plt.savefig("top10_livros_emprestados.png", dpi=300, bbox_inches="tight")
    print("\n[OK] Gráfico salvo como 'top10_livros_emprestados.png'")
    plt.show()


def main():
    print("=" * 70)
    print("Top 10 livros mais emprestados (2014-2024)")
    print("=" * 70)

    df = carregar_dados()
    if df is None or df.empty:
        print("[ERRO] Não foi possível carregar dados.")
        return

    col_titulo, col_tipo = identificar_colunas(df)
    print(f"[INFO] Coluna título: {col_titulo}")
    print(f"[INFO] Coluna tipo/obra (para filtrar livros): {col_tipo}")

    ranking = preparar_dados(df, col_titulo, col_tipo)
    if ranking is None:
        return

    print("\nTop 10 livros mais emprestados:")
    print(ranking.sort_values("quantidade", ascending=False))

    plotar_top10(ranking, col_titulo)


if __name__ == "__main__":
    main()



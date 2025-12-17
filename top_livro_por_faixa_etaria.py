import glob
import os
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt


sns.set_style("whitegrid")
plt.rcParams["figure.figsize"] = (12, 7)
plt.rcParams["font.size"] = 11

# Faixas etárias solicitadas
FAIXAS = [
    ("<20", -float("inf"), 19),
    ("20-29", 20, 29),
    ("30-39", 30, 39),
    ("40-49", 40, 49),
    ("50+", 50, float("inf")),
]


def carregar_dados():
    """Carrega todos os arquivos de 2014 a 2024 e adiciona coluna 'ano'."""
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
    print(f"\nTotal de registros: {len(df_all)}")
    return df_all


def identificar_colunas(df):
    """Identifica colunas de idade, título do item e tipo/obra (para filtrar só livros)."""
    df.columns = df.columns.str.strip()
    col_idade = None
    col_titulo = None
    col_tipo = None

    # Possíveis nomes
    poss_idade = ["idade", "age", "anos"]
    poss_titulo = ["título", "titulo", "título ", "titulo ", "tittle", "title", "t\u00edtulo"]

    for c in df.columns:
        c_low = c.lower().strip()
        if col_idade is None and any(p in c_low for p in poss_idade):
            col_idade = c
        if col_titulo is None and any(p in c_low for p in poss_titulo):
            col_titulo = c
        # Procurar especificamente 'Nome tipo obra' para identificar LIVROS / Notebook etc.
        if col_tipo is None and "nome tipo obra" in c_low:
            col_tipo = c
        if col_idade and col_titulo and col_tipo:
            break
    return col_idade, col_titulo, col_tipo


def preparar_dados(df, col_idade, col_titulo, col_tipo):
    """Cria tabela com o livro mais emprestado por faixa etária, considerando apenas LIVROS."""
    if col_idade is None or col_titulo is None:
        print(f"[ERRO] Colunas não encontradas. Idade: {col_idade}, Título: {col_titulo}")
        return None

    # Filtrar apenas LIVROS, se a coluna de tipo estiver disponível
    if col_tipo is not None:
        df[col_tipo] = df[col_tipo].astype(str).str.lower()
        mask_livros = df[col_tipo].str.contains("livro", na=False)
        df = df[mask_livros].copy()
        if df.empty:
            print("[ERRO] Nenhum registro de LIVROS encontrado na coluna de tipo.")
            return None

    # Converter idade para numérico
    df[col_idade] = pd.to_numeric(df[col_idade], errors="coerce")
    df = df[df[col_idade].notna()].copy()
    if df.empty:
        print("[ERRO] Nenhum registro com idade válida.")
        return None

    # Mapear faixa etária
    def faixa(idade):
        for nome, ini, fim in FAIXAS:
            if ini <= idade <= fim:
                return nome
        return None

    df["faixa_etaria"] = df[col_idade].apply(faixa)
    df = df[df["faixa_etaria"].notna()].copy()
    if df.empty:
        print("[ERRO] Nenhum registro dentro das faixas definidas.")
        return None

    # Normalizar título para string
    df[col_titulo] = df[col_titulo].astype(str).str.strip()

    # Contar empréstimos por faixa e título
    grp = (
        df.groupby(["faixa_etaria", col_titulo])
        .size()
        .reset_index(name="quantidade")
    )

    # Para cada faixa, pegar o título com maior quantidade (em caso de empate, menor título ordenado)
    top_rows = []
    for faixa_nome, *_ in FAIXAS:
        subset = grp[grp["faixa_etaria"] == faixa_nome]
        if subset.empty:
            continue
        subset = subset.sort_values(["quantidade", col_titulo], ascending=[False, True])
        top_rows.append(subset.iloc[0])

    if not top_rows:
        print("[ERRO] Nenhum resultado para as faixas.")
        return None

    top_df = pd.DataFrame(top_rows)
    # Garantir ordem das faixas
    ordem = [f[0] for f in FAIXAS]
    top_df["faixa_etaria"] = pd.Categorical(top_df["faixa_etaria"], categories=ordem, ordered=True)
    top_df = top_df.sort_values("faixa_etaria")
    return top_df


def plotar(top_df, col_titulo):
    """Plota gráfico de barras do livro mais emprestado por faixa etária."""
    if top_df is None or top_df.empty:
        print("[ERRO] Dados insuficientes para plotar.")
        return

    fig, ax = plt.subplots(figsize=(12, 6))
    sns.barplot(
        data=top_df,
        x="faixa_etaria",
        y="quantidade",
        hue=col_titulo,
        palette="viridis",
        dodge=False,
        ax=ax,
    )

    # Mostrar rótulos em cima das barras
    for p in ax.patches:
        height = p.get_height()
        if pd.isna(height):
            continue
        ax.annotate(
            f"{int(height)}",
            (p.get_x() + p.get_width() / 2, height),
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
        )

    ax.set_title("Livro mais emprestado por faixa etária (2014-2024)", fontsize=15, fontweight="bold", pad=12)
    ax.set_xlabel("Faixa Etária (anos)", fontsize=12, fontweight="bold")
    ax.set_ylabel("Quantidade de Empréstimos", fontsize=12, fontweight="bold")
    ax.legend(title="Título do Livro", bbox_to_anchor=(1.02, 1), loc="upper left")
    plt.tight_layout()
    plt.savefig("top_livro_por_faixa_etaria.png", dpi=300, bbox_inches="tight")
    print("\n[OK] Gráfico salvo como 'top_livro_por_faixa_etaria.png'")
    plt.show()


def main():
    print("=" * 60)
    print("Livro mais emprestado por faixa etária (2014-2024)")
    print("=" * 60)

    df = carregar_dados()
    if df is None or df.empty:
        print("[ERRO] Não foi possível carregar dados.")
        return

    col_idade, col_titulo, col_tipo = identificar_colunas(df)
    print(f"[INFO] Coluna idade: {col_idade}")
    print(f"[INFO] Coluna título: {col_titulo}")
    print(f"[INFO] Coluna tipo/obra (para filtrar livros): {col_tipo}")

    top_df = preparar_dados(df, col_idade, col_titulo, col_tipo)
    if top_df is None:
        return

    print("\nTop livros por faixa etária:")
    print(top_df)

    plotar(top_df, col_titulo)


if __name__ == "__main__":
    main()


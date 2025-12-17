import glob
import os
import pandas as pd


# Colunas a anonimizar (busca case-insensitive e ignora espaços extras)
COLUNAS_ALVO = [
    "código da pessoa",
    "código pessoa",
    "nome da pessoa",
    "telefone",
    "email",
    "código pessoa empréstimo",
    "nome pessoa empréstimo",
]


def mask_value(value: object) -> object:
    """
    Mantém apenas os 4 primeiros caracteres e substitui o restante por '*'.
    Se o valor for vazio/NaN, retorna como está.
    """
    if pd.isna(value):
        return value

    # Normalizar para string
    text = str(value)

    # Preserva até 4 caracteres; se tiver mais, mascara o restante
    if len(text) <= 4:
        return text

    return text[:4] + ("*" * (len(text) - 4))


def anonimizar_arquivo(caminho: str, destino: str) -> None:
    df = pd.read_excel(caminho)

    # Mapeamento de colunas existentes que batem com a lista alvo
    colunas_normalizadas = {c: c.strip().lower() for c in df.columns}
    cols_para_mask = [
        col_original
        for col_original, col_norm in colunas_normalizadas.items()
        if any(alvo == col_norm for alvo in COLUNAS_ALVO)
    ]

    if not cols_para_mask:
        print(f"[AVISO] Nenhuma coluna alvo encontrada em {os.path.basename(caminho)}")
    else:
        print(f"[INFO] Anonimizando colunas {cols_para_mask} em {os.path.basename(caminho)}")

    for col in cols_para_mask:
        df[col] = df[col].apply(mask_value)

    # Garantir pasta destino
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    df.to_excel(destino, index=False)
    print(f"[OK] Arquivo salvo: {destino}")


def main():
    print("=" * 60)
    print("Anonimização de colunas sensíveis (2014-2024)")
    print("=" * 60)

    arquivos = sorted(glob.glob("emprestimos_*.xlsx"))
    arquivos = [a for a in arquivos if "anon" not in os.path.basename(a)]

    if not arquivos:
        print("Nenhum arquivo 'emprestimos_*.xlsx' encontrado.")
        return

    for caminho in arquivos:
        try:
            nome = os.path.basename(caminho)
            destino = os.path.join("anon", nome.replace(".xlsx", "_anon.xlsx"))
            anonimizar_arquivo(caminho, destino)
        except Exception as e:
            print(f"[ERRO] Falha ao processar {caminho}: {e}")

    print("\nConcluído.")


if __name__ == "__main__":
    main()


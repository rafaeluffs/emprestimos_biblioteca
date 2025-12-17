import pandas as pd
import glob

# Carregar um arquivo para testar
df = pd.read_excel('emprestimos_2014.xlsx')
df.columns = df.columns.str.lower().str.strip().str.replace(' ', '_')

col_tipo = 'nome_tipo_obra'
print(f"Coluna: {col_tipo}")
print(f"Valores únicos: {df[col_tipo].value_counts()}")

# Testar a lógica
df[col_tipo] = df[col_tipo].str.strip()
df['tipo_normalizado'] = df[col_tipo].str.lower()

mask_notebooks = df['tipo_normalizado'].str.contains('notebook|laptop|netbook', case=False, na=False)
mask_livros = df['tipo_normalizado'].str.contains('livro|book', case=False, na=False)

print(f"\nMask notebooks encontrados: {mask_notebooks.sum()}")
print(f"Mask livros encontrados: {mask_livros.sum()}")

df['tipo_categoria'] = 'Outros'
df.loc[mask_notebooks, 'tipo_categoria'] = 'Notebooks'
df.loc[mask_livros, 'tipo_categoria'] = 'Livros'

print(f"\nCategorias finais:")
print(df['tipo_categoria'].value_counts())

df_filtrado = df[df['tipo_categoria'].isin(['Notebooks', 'Livros'])].copy()
print(f"\nRegistros filtrados: {len(df_filtrado)}")
print(df_filtrado['tipo_categoria'].value_counts())


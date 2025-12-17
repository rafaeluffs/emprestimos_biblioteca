# Dashboard de Empréstimos

Dashboard completo para análise de dados de empréstimos com múltiplos tipos de visualizações usando Python e Seaborn.

## Características

O dashboard inclui os seguintes gráficos:

1. **Série Temporal**: Mostra pessoas que pegaram notebooks e livros, somente notebooks, e somente livros ao longo do tempo
2. **Gráfico de Pizza**: Distribuição por tipo de item (porcentagens)
3. **Gráfico de Pizza**: Distribuição de categorias (Notebooks vs Livros)
4. **Heatmap**: Empréstimos por mês e tipo de item
5. **Gráfico de Barras**: Top 10 pessoas que mais emprestaram
6. **Gráfico de Barras**: Empréstimos por ano
7. **Heatmap Temporal**: Empréstimos ao longo do tempo por tipo
8. **Gráfico de Barras Empilhadas**: Notebooks vs Livros por mês

## Requisitos

Instale as dependências necessárias:

```bash
pip install -r requirements.txt
```

## Como Usar

1. Certifique-se de que os arquivos Excel de empréstimos estão no mesmo diretório do script
2. Execute o script:

```bash
python dashboard_emprestimos.py
```

3. O dashboard será salvo como `dashboard_emprestimos.png` e também será exibido na tela

## Estrutura dos Dados

O script procura automaticamente por colunas com os seguintes nomes (case-insensitive):

- **Data**: `data`, `date`, `data_emprestimo`, `data_retirada`, etc.
- **Pessoa**: `pessoa`, `usuario`, `user`, `nome`, `cliente`, etc.
- **Tipo**: `tipo`, `item`, `material`, `categoria`, `produto`, etc.

O script é flexível e tentará identificar automaticamente as colunas corretas mesmo com nomes diferentes.

## Notas

- O script carrega todos os arquivos `emprestimos_*.xlsx` do diretório atual
- A série temporal agrupa os dados por mês
- Os gráficos são gerados usando Seaborn e Matplotlib
- O dashboard é salvo em alta resolução (300 DPI)



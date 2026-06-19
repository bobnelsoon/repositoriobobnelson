# Agente de Controle Financeiro — Telegram Bot

Bot do Telegram com IA (Claude) para controle financeiro pessoal.

## Funcionalidades

- **Linguagem natural**: diga "gastei 50 no mercado" e o bot registra automaticamente
- **Categorização automática**: IA identifica a categoria do gasto
- **Receitas e gastos**: controle completo de entradas e saídas
- **Orçamentos mensais**: defina limites por categoria e receba alertas
- **Relatórios e gráficos**: resumo mensal com gráfico de pizza por categoria
- **Histórico**: consulte e delete transações

## Configuração

### 1. Crie o bot no Telegram
1. Abra o Telegram e fale com [@BotFather](https://t.me/BotFather)
2. Envie `/newbot` e siga as instruções
3. Copie o token gerado

### 2. Obtenha a chave da API Anthropic
Acesse [console.anthropic.com](https://console.anthropic.com) e crie uma chave de API.

### 3. Configure as variáveis de ambiente
```bash
cp .env.example .env
# Edite o .env com seu token e chave
```

### 4. Instale as dependências
```bash
pip install -r requirements.txt
```

### 5. Inicie o bot
```bash
python bot.py
```

## Comandos do bot

| Comando | Descrição |
|---------|-----------|
| `/start` | Boas-vindas e instruções |
| `/resumo [YYYY-MM]` | Resumo financeiro do mês |
| `/grafico [YYYY-MM]` | Gráfico de gastos por categoria |
| `/historico` | Últimas 10 transações |
| `/orcamento` | Ver orçamentos do mês |
| `/orcamento <categoria> <valor>` | Definir orçamento |
| `/deletar <id>` | Remover uma transação |
| `/ajuda` | Lista de comandos |

## Exemplos de mensagens naturais

- "Gastei 45 reais no almoço"
- "Paguei 120 de conta de luz"
- "Recebi meu salário de 4500"
- "Comprei um tênis por 250 reais"
- "Qual é meu saldo esse mês?"
- "Quanto gastei com alimentação?"

## Estrutura do projeto

```
├── bot.py          # Bot do Telegram e handlers
├── ai_agent.py     # Integração com Claude (Anthropic)
├── database.py     # Banco de dados SQLite
├── graficos.py     # Geração de gráficos com matplotlib
├── requirements.txt
└── .env.example
```

import os
import json
import anthropic
from datetime import datetime

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

CATEGORIAS = [
    "Alimentação", "Transporte", "Moradia", "Saúde", "Lazer",
    "Educação", "Vestuário", "Assinaturas", "Investimentos", "Outros"
]

TOOLS = [
    {
        "name": "registrar_gasto",
        "description": "Registra um gasto financeiro do usuário",
        "input_schema": {
            "type": "object",
            "properties": {
                "valor": {"type": "number", "description": "Valor do gasto em reais"},
                "categoria": {"type": "string", "enum": CATEGORIAS, "description": "Categoria do gasto"},
                "descricao": {"type": "string", "description": "Descrição breve do gasto"}
            },
            "required": ["valor", "categoria", "descricao"]
        }
    },
    {
        "name": "registrar_receita",
        "description": "Registra uma receita ou entrada de dinheiro",
        "input_schema": {
            "type": "object",
            "properties": {
                "valor": {"type": "number", "description": "Valor da receita em reais"},
                "categoria": {"type": "string", "description": "Fonte da receita (ex: Salário, Freelance, Aluguel)"},
                "descricao": {"type": "string", "description": "Descrição da receita"}
            },
            "required": ["valor", "categoria", "descricao"]
        }
    },
    {
        "name": "consultar_saldo",
        "description": "Consulta o saldo e resumo financeiro do mês",
        "input_schema": {
            "type": "object",
            "properties": {
                "mes": {"type": "string", "description": "Mês no formato YYYY-MM, padrão é o mês atual"}
            },
            "required": []
        }
    }
]


def processar_mensagem(user_id: int, mensagem: str, historico: list = None) -> dict:
    """
    Processa mensagem do usuário com IA e retorna ação a executar ou resposta.
    Retorna: {"tipo": "acao"|"texto", "acao": ..., "texto": ...}
    """
    mes_atual = datetime.now().strftime("%Y-%m")
    system = f"""Você é um assistente de controle financeiro pessoal brasileiro, simpático e direto.
Hoje é {datetime.now().strftime('%d/%m/%Y')}. Mês atual: {mes_atual}.

Quando o usuário mencionar um gasto ou despesa, use a ferramenta registrar_gasto.
Quando mencionar uma receita, salário ou entrada, use registrar_receita.
Quando pedir saldo, resumo ou situação financeira, use consultar_saldo.
Para outras perguntas, responda diretamente em português brasileiro, de forma concisa.
Categorias disponíveis para gastos: {', '.join(CATEGORIAS)}."""

    messages = historico or []
    messages.append({"role": "user", "content": mensagem})

    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        system=system,
        tools=TOOLS,
        messages=messages
    )

    if response.stop_reason == "tool_use":
        tool_use = next(b for b in response.content if b.type == "tool_use")
        return {
            "tipo": "acao",
            "ferramenta": tool_use.name,
            "parametros": tool_use.input
        }

    texto = next((b.text for b in response.content if hasattr(b, "text")), "")
    return {"tipo": "texto", "texto": texto}


def categorizar_texto(descricao: str) -> str:
    """Usa IA para sugerir categoria para uma descrição de gasto."""
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=50,
        messages=[{
            "role": "user",
            "content": f"Classifique este gasto em uma categoria. Responda APENAS o nome da categoria, sem explicação.\nCategorias: {', '.join(CATEGORIAS)}\nGasto: {descricao}"
        }]
    )
    categoria = response.content[0].text.strip()
    return categoria if categoria in CATEGORIAS else "Outros"

import re

CATEGORIAS = [
    "Alimentação", "Transporte", "Moradia", "Saúde", "Lazer",
    "Educação", "Vestuário", "Assinaturas", "Investimentos", "Outros"
]

# Palavras-chave para categorização automática
KEYWORDS = {
    "Alimentação": ["mercado", "supermercado", "almoço", "jantar", "café", "lanche", "restaurante",
                    "pizza", "hamburguer", "ifood", "rappi", "comida", "padaria", "açougue"],
    "Transporte": ["uber", "99", "taxi", "ônibus", "metrô", "gasolina", "combustível", "estacionamento",
                   "pedágio", "passagem", "moto", "carro"],
    "Moradia": ["aluguel", "luz", "água", "internet", "condomínio", "gás", "iptu", "conta"],
    "Saúde": ["farmácia", "remédio", "médico", "consulta", "exame", "plano de saúde", "academia",
              "dentista", "hospital"],
    "Lazer": ["cinema", "show", "viagem", "hotel", "streaming", "netflix", "spotify", "jogo",
              "bar", "balada", "festa", "passeio"],
    "Educação": ["curso", "livro", "faculdade", "escola", "mensalidade", "material"],
    "Vestuário": ["roupa", "sapato", "tênis", "camiseta", "calça", "vestido", "loja"],
    "Assinaturas": ["assinatura", "plano", "mensalidade", "anuidade"],
    "Investimentos": ["investimento", "poupança", "ação", "fundo", "tesouro", "cripto"],
}


def _extrair_valor(texto: str) -> float | None:
    """Extrai valor monetário de um texto."""
    texto = texto.replace(",", ".")
    # Padrões: "R$ 45", "45 reais", "45,00", "45.50"
    padroes = [
        r"r\$\s*(\d+(?:\.\d{1,2})?)",
        r"(\d+(?:\.\d{1,2})?)\s*reais",
        r"(\d+(?:\.\d{1,2})?)\s*real",
        r"\b(\d+(?:\.\d{1,2})?)\b",
    ]
    for p in padroes:
        m = re.search(p, texto.lower())
        if m:
            return float(m.group(1))
    return None


def _inferir_categoria(texto: str) -> str:
    """Infere categoria com base em palavras-chave."""
    texto_lower = texto.lower()
    for cat, palavras in KEYWORDS.items():
        if any(p in texto_lower for p in palavras):
            return cat
    return "Outros"


def _extrair_descricao(texto: str) -> str:
    """Remove valor do texto e retorna descrição limpa."""
    texto = re.sub(r"r\$\s*\d+(?:[.,]\d{1,2})?", "", texto, flags=re.IGNORECASE)
    texto = re.sub(r"\d+(?:[.,]\d{1,2})?\s*reais?", "", texto, flags=re.IGNORECASE)
    # Remove palavras de ação
    for palavra in ["gastei", "paguei", "comprei", "gasto", "gastar", "pagar", "comprar",
                    "recebi", "ganhei", "entrou", "receber"]:
        texto = re.sub(rf"\b{palavra}\b", "", texto, flags=re.IGNORECASE)
    texto = re.sub(r"\s+", " ", texto).strip(" ,.")
    return texto.capitalize() or "Sem descrição"


# Padrões de intenção
_GASTO = re.compile(
    r"\b(gastei|paguei|comprei|gasto|gastar|pagar|comprar|saiu|desembolsei)\b",
    re.IGNORECASE
)
_RECEITA = re.compile(
    r"\b(recebi|ganhei|entrou|receber|salário|salario|renda|lucro|pagaram)\b",
    re.IGNORECASE
)
_SALDO = re.compile(
    r"\b(saldo|resumo|balanço|balanco|quanto gastei|quanto tenho|situação|situacao|relatório|relatorio)\b",
    re.IGNORECASE
)


def processar_mensagem(user_id: int, mensagem: str, historico: list = None) -> dict:
    """
    Interpreta mensagem e retorna ação ou resposta de texto.
    Retorna: {"tipo": "acao"|"texto", ...}
    """
    texto = mensagem.strip()

    if _SALDO.search(texto):
        return {"tipo": "acao", "ferramenta": "consultar_saldo", "parametros": {}}

    valor = _extrair_valor(texto)

    if _RECEITA.search(texto) and valor:
        descricao = _extrair_descricao(texto)
        categoria = _inferir_categoria(texto) if _inferir_categoria(texto) != "Outros" else "Salário"
        return {
            "tipo": "acao",
            "ferramenta": "registrar_receita",
            "parametros": {"valor": valor, "categoria": categoria, "descricao": descricao}
        }

    if _GASTO.search(texto) and valor:
        descricao = _extrair_descricao(texto)
        categoria = _inferir_categoria(texto)
        return {
            "tipo": "acao",
            "ferramenta": "registrar_gasto",
            "parametros": {"valor": valor, "categoria": categoria, "descricao": descricao}
        }

    # Não entendeu — sugere comandos
    if valor:
        # Tem valor mas sem intenção clara: assume gasto
        descricao = _extrair_descricao(texto)
        categoria = _inferir_categoria(texto)
        return {
            "tipo": "acao",
            "ferramenta": "registrar_gasto",
            "parametros": {"valor": valor, "categoria": categoria, "descricao": descricao or texto}
        }

    return {
        "tipo": "texto",
        "texto": (
            "Não entendi. Tente:\n"
            "• _\"Gastei 50 no mercado\"_\n"
            "• _\"Paguei 120 de aluguel\"_\n"
            "• _\"Recebi 3000 de salário\"_\n"
            "• _\"Qual meu saldo?\"_\n\n"
            "Ou use /ajuda para ver os comandos."
        )
    }


def categorizar_texto(descricao: str) -> str:
    return _inferir_categoria(descricao)

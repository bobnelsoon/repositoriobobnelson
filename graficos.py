import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import io
from datetime import datetime


def grafico_pizza_categorias(dados: list, mes: str) -> bytes:
    """Gera gráfico de pizza com gastos por categoria."""
    gastos = [(d["categoria"], d["total"]) for d in dados if d["tipo"] == "gasto"]
    if not gastos:
        return None

    categorias, valores = zip(*gastos)
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.pie(valores, labels=categorias, autopct="%1.1f%%", startangle=90)
    ax.set_title(f"Gastos por Categoria — {_formatar_mes(mes)}", fontsize=14, fontweight="bold")
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=120)
    plt.close()
    buf.seek(0)
    return buf.read()


def grafico_barras_mensal(dados_meses: list) -> bytes:
    """Gera gráfico de barras comparando receitas e gastos por mês."""
    if not dados_meses:
        return None

    meses = [d["mes"] for d in dados_meses]
    receitas = [d["receitas"] for d in dados_meses]
    gastos = [d["gastos"] for d in dados_meses]
    labels = [_formatar_mes(m) for m in meses]

    x = range(len(meses))
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar([i - 0.2 for i in x], receitas, width=0.4, label="Receitas", color="#2ecc71")
    ax.bar([i + 0.2 for i in x], gastos, width=0.4, label="Gastos", color="#e74c3c")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, rotation=30, ha="right")
    ax.set_ylabel("R$")
    ax.set_title("Receitas vs Gastos por Mês", fontsize=14, fontweight="bold")
    ax.legend()
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=120)
    plt.close()
    buf.seek(0)
    return buf.read()


def _formatar_mes(mes: str) -> str:
    try:
        dt = datetime.strptime(mes, "%Y-%m")
        meses_pt = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun",
                    "Jul", "Ago", "Set", "Out", "Nov", "Dez"]
        return f"{meses_pt[dt.month - 1]}/{dt.year}"
    except Exception:
        return mes

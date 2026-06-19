import os
import logging
from datetime import datetime
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler, CallbackQueryHandler,
    ContextTypes, filters
)

import database as db
from ai_agent import processar_mensagem, CATEGORIAS
from graficos import grafico_pizza_categorias, grafico_barras_mensal

load_dotenv()
logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

MES_ATUAL = lambda: datetime.now().strftime("%Y-%m")


# ── Handlers de comandos ─────────────────────────────────────────────────────

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    nome = update.effective_user.first_name
    texto = (
        f"Olá, {nome}! 👋 Sou seu assistente de controle financeiro.\n\n"
        "Você pode me enviar mensagens naturais como:\n"
        "• _\"Gastei 45 reais no almoço\"_\n"
        "• _\"Recebi meu salário de 3000\"_\n"
        "• _\"Qual é meu saldo do mês?\"_\n\n"
        "Ou use os comandos:\n"
        "/resumo — Resumo financeiro do mês\n"
        "/grafico — Gráfico de gastos por categoria\n"
        "/orcamento — Gerenciar orçamentos\n"
        "/historico — Últimas transações\n"
        "/ajuda — Ver todos os comandos"
    )
    await update.message.reply_text(texto, parse_mode="Markdown")


async def ajuda(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    texto = (
        "*Comandos disponíveis:*\n\n"
        "/resumo `[YYYY-MM]` — Resumo do mês\n"
        "/grafico `[YYYY-MM]` — Gráfico de categorias\n"
        "/historico — Últimas 10 transações\n"
        "/orcamento — Ver e definir orçamentos\n"
        "/deletar `<id>` — Remover uma transação\n"
        "/start — Mensagem de boas-vindas\n\n"
        "*Ou simplesmente me conte seus gastos e receitas em linguagem natural!*"
    )
    await update.message.reply_text(texto, parse_mode="Markdown")


async def resumo(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    mes = ctx.args[0] if ctx.args else MES_ATUAL()

    saldo = db.saldo_mes(user_id, mes)
    categorias = db.resumo_por_categoria(user_id, mes)
    orcamentos = db.verificar_orcamentos(user_id, mes)

    receitas = saldo["receitas"]
    gastos = saldo["gastos"]
    liquido = receitas - gastos
    emoji_saldo = "✅" if liquido >= 0 else "⚠️"

    linhas = [f"*Resumo de {_fmt_mes(mes)}*\n"]
    linhas.append(f"💰 Receitas: R$ {receitas:,.2f}")
    linhas.append(f"💸 Gastos:   R$ {gastos:,.2f}")
    linhas.append(f"{emoji_saldo} Saldo:    R$ {liquido:,.2f}\n")

    gastos_cat = [c for c in categorias if c["tipo"] == "gasto"]
    if gastos_cat:
        linhas.append("*Gastos por categoria:*")
        for c in gastos_cat:
            linhas.append(f"  • {c['categoria']}: R$ {c['total']:,.2f}")

    if orcamentos:
        linhas.append("\n*Orçamentos:*")
        for o in orcamentos:
            pct = (o["gasto_atual"] / o["limite"] * 100) if o["limite"] > 0 else 0
            emoji = "🔴" if pct >= 100 else ("🟡" if pct >= 80 else "🟢")
            linhas.append(f"  {emoji} {o['categoria']}: R$ {o['gasto_atual']:,.2f} / R$ {o['limite']:,.2f} ({pct:.0f}%)")

    await update.message.reply_text("\n".join(linhas), parse_mode="Markdown")


async def grafico(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    mes = ctx.args[0] if ctx.args else MES_ATUAL()
    dados = db.resumo_por_categoria(user_id, mes)
    img = grafico_pizza_categorias(dados, mes)
    if img:
        await update.message.reply_photo(img, caption=f"Gastos por categoria — {_fmt_mes(mes)}")
    else:
        await update.message.reply_text("Nenhum gasto registrado neste mês.")


async def historico(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    transacoes = db.ultimas_transacoes(user_id, 10)
    if not transacoes:
        await update.message.reply_text("Nenhuma transação registrada ainda.")
        return

    linhas = ["*Últimas transações:*\n"]
    for t in transacoes:
        emoji = "💸" if t["tipo"] == "gasto" else "💰"
        linhas.append(f"{emoji} `#{t['id']}` {t['data']} — {t['categoria']}")
        linhas.append(f"    {t['descricao']} — R$ {t['valor']:,.2f}\n")

    await update.message.reply_text("\n".join(linhas), parse_mode="Markdown")


async def deletar(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not ctx.args:
        await update.message.reply_text("Use: /deletar <id>  (veja o id em /historico)")
        return
    try:
        tid = int(ctx.args[0])
    except ValueError:
        await update.message.reply_text("ID inválido.")
        return

    ok = db.deletar_transacao(update.effective_user.id, tid)
    if ok:
        await update.message.reply_text(f"Transação #{tid} removida.")
    else:
        await update.message.reply_text("Transação não encontrada.")


async def orcamento(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    mes = MES_ATUAL()

    if ctx.args and len(ctx.args) >= 2:
        # /orcamento <categoria> <valor>
        categoria = ctx.args[0].capitalize()
        try:
            limite = float(ctx.args[1].replace(",", "."))
        except ValueError:
            await update.message.reply_text("Valor inválido. Ex: /orcamento Alimentação 500")
            return
        db.definir_orcamento(user_id, categoria, limite, mes)
        await update.message.reply_text(f"Orçamento de R$ {limite:,.2f} definido para {categoria}.")
        return

    orcamentos = db.verificar_orcamentos(user_id, mes)
    if not orcamentos:
        texto = (
            "Nenhum orçamento definido para este mês.\n"
            "Use: /orcamento <categoria> <valor>\n"
            f"Categorias: {', '.join(CATEGORIAS)}"
        )
    else:
        linhas = [f"*Orçamentos de {_fmt_mes(mes)}:*\n"]
        for o in orcamentos:
            pct = (o["gasto_atual"] / o["limite"] * 100) if o["limite"] > 0 else 0
            emoji = "🔴" if pct >= 100 else ("🟡" if pct >= 80 else "🟢")
            linhas.append(
                f"{emoji} *{o['categoria']}*\n"
                f"   Gasto: R$ {o['gasto_atual']:,.2f} / Limite: R$ {o['limite']:,.2f} ({pct:.0f}%)"
            )
        texto = "\n".join(linhas)

    await update.message.reply_text(texto, parse_mode="Markdown")


# ── Handler de mensagens livres (IA) ─────────────────────────────────────────

async def mensagem_livre(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    texto_usuario = update.message.text

    await update.message.reply_chat_action("typing")
    resultado = processar_mensagem(user_id, texto_usuario)

    if resultado["tipo"] == "acao":
        await _executar_acao(update, resultado)
    else:
        await update.message.reply_text(resultado["texto"])


async def _executar_acao(update: Update, resultado: dict):
    user_id = update.effective_user.id
    ferramenta = resultado["ferramenta"]
    params = resultado["parametros"]
    mes = MES_ATUAL()

    if ferramenta == "registrar_gasto":
        db.adicionar_transacao(user_id, "gasto", params["valor"], params["categoria"], params["descricao"])
        msg = f"✅ Gasto registrado!\n💸 R$ {params['valor']:,.2f} — {params['categoria']}\n_{params['descricao']}_"

        # Verifica orçamento
        orcamentos = db.verificar_orcamentos(user_id, mes)
        for o in orcamentos:
            if o["categoria"] == params["categoria"]:
                pct = o["gasto_atual"] / o["limite"] * 100
                if pct >= 100:
                    msg += f"\n\n🔴 *Alerta:* Orçamento de {params['categoria']} estourado! ({pct:.0f}%)"
                elif pct >= 80:
                    msg += f"\n\n🟡 *Atenção:* {pct:.0f}% do orçamento de {params['categoria']} utilizado."

    elif ferramenta == "registrar_receita":
        db.adicionar_transacao(user_id, "receita", params["valor"], params["categoria"], params["descricao"])
        msg = f"✅ Receita registrada!\n💰 R$ {params['valor']:,.2f} — {params['categoria']}\n_{params['descricao']}_"

    elif ferramenta == "consultar_saldo":
        saldo = db.saldo_mes(user_id, mes)
        liquido = saldo["receitas"] - saldo["gastos"]
        emoji = "✅" if liquido >= 0 else "⚠️"
        msg = (
            f"*Saldo de {_fmt_mes(mes)}*\n"
            f"💰 Receitas: R$ {saldo['receitas']:,.2f}\n"
            f"💸 Gastos: R$ {saldo['gastos']:,.2f}\n"
            f"{emoji} Saldo: R$ {liquido:,.2f}"
        )
    else:
        msg = "Ação não reconhecida."

    await update.message.reply_text(msg, parse_mode="Markdown")


# ── Utilitários ───────────────────────────────────────────────────────────────

def _fmt_mes(mes: str) -> str:
    try:
        dt = datetime.strptime(mes, "%Y-%m")
        meses = ["Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
                 "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro"]
        return f"{meses[dt.month - 1]}/{dt.year}"
    except Exception:
        return mes


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    db.init_db()
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN não definido no .env")

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("ajuda", ajuda))
    app.add_handler(CommandHandler("resumo", resumo))
    app.add_handler(CommandHandler("grafico", grafico))
    app.add_handler(CommandHandler("historico", historico))
    app.add_handler(CommandHandler("deletar", deletar))
    app.add_handler(CommandHandler("orcamento", orcamento))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, mensagem_livre))

    logger.info("Bot iniciado.")
    app.run_polling()


if __name__ == "__main__":
    main()

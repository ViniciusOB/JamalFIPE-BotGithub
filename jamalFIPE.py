import os
import requests
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    ConversationHandler,
)

load_dotenv()
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
API_BASE = "https://parallelum.com.br/fipe/api/v1/carros"

MARCA, MODELO, ANO = range(3)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🔎 Buscando lista de marcas, aguarde...")
    r = requests.get(f"{API_BASE}/marcas")
    marcas = r.json()
    context.user_data["marcas"] = marcas
    context.user_data["pagina_marca"] = 0
    await mostrar_marcas(update, marcas, 0)
    return MARCA

async def mostrar_marcas(update_or_query, marcas, pagina):
    itens = 10
    inicio = pagina * itens
    fim = inicio + itens
    lista = marcas[inicio:fim]

    keyboard = []
    linha = []

    for marca in lista:
        linha.append(InlineKeyboardButton(marca["nome"], callback_data=f"marca_{marca['codigo']}|{marca['nome']}"))
        if len(linha) == 2:
            keyboard.append(linha)
            linha = []

    if linha:
        keyboard.append(linha)

    paginacao = []
    if pagina > 0:
        paginacao.append(InlineKeyboardButton("⬅️ Voltar", callback_data=f"pagm_{pagina-1}"))
    if fim < len(marcas):
        paginacao.append(InlineKeyboardButton("➡️ Avançar", callback_data=f"pagm_{pagina+1}"))

    if paginacao:
        keyboard.append(paginacao)

    texto = f"🏭 *Escolha a marca*\n\n📄 Página {pagina+1} de {((len(marcas)-1)//itens)+1}"
    markup = InlineKeyboardMarkup(keyboard)

    if isinstance(update_or_query, Update):
        await update_or_query.message.reply_text(texto, reply_markup=markup, parse_mode="Markdown")
    else:
        await update_or_query.edit_message_text(texto, reply_markup=markup, parse_mode="Markdown")

async def escolher_marca(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data.startswith("pagm_"):
        pagina = int(query.data.split("_")[1])
        await mostrar_marcas(query, context.user_data["marcas"], pagina)
        context.user_data["pagina_marca"] = pagina
        return MARCA

    codigo, nome = query.data.split("|")
    codigo = codigo.replace("marca_", "")
    context.user_data["marca_codigo"] = codigo
    context.user_data["marca_nome"] = nome

    await query.edit_message_text(f"🏭 *Marca escolhida:* {nome}", parse_mode="Markdown")

    r = requests.get(f"{API_BASE}/marcas/{codigo}/modelos")
    modelos = r.json()["modelos"]
    context.user_data["modelos"] = modelos
    context.user_data["pagina_modelo"] = 0

    await mostrar_modelos(query, modelos, 0)
    return MODELO

async def mostrar_modelos(query, modelos, pagina):
    itens = 10
    inicio = pagina * itens
    fim = inicio + itens
    lista = modelos[inicio:fim]

    keyboard = []
    for m in lista:
        keyboard.append([InlineKeyboardButton(m["nome"], callback_data=f"modelo_{m['codigo']}|{m['nome']}")])

    nav = []
    if pagina > 0:
        nav.append(InlineKeyboardButton("⬅️ Voltar", callback_data=f"pagmo_{pagina-1}"))
    if fim < len(modelos):
        nav.append(InlineKeyboardButton("➡️ Avançar", callback_data=f"pagmo_{pagina+1}"))

    if nav:
        keyboard.append(nav)

    texto = f"🚘 *Escolha o modelo:* (Página {pagina+1})"
    await query.message.reply_text(texto, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def escolher_modelo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data.startswith("pagmo_"):
        pagina = int(query.data.split("_")[1])
        await mostrar_modelos(query, context.user_data["modelos"], pagina)
        context.user_data["pagina_modelo"] = pagina
        return MODELO

    codigo, nome = query.data.split("|")
    codigo = codigo.replace("modelo_", "")
    context.user_data["modelo_codigo"] = codigo
    context.user_data["modelo_nome"] = nome

    await query.edit_message_text(f"🚘 *Modelo escolhido:* {nome}", parse_mode="Markdown")

    marca = context.user_data["marca_codigo"]
    r = requests.get(f"{API_BASE}/marcas/{marca}/modelos/{codigo}/anos")
    anos = r.json()

    context.user_data["anos"] = anos
    context.user_data["pagina_ano"] = 0

    await mostrar_anos(query, anos, 0)
    return ANO

async def mostrar_anos(query, anos, pagina):
    itens = 10
    inicio = pagina * itens
    fim = inicio + itens

    lista = anos[inicio:fim]
    keyboard = []

    for a in lista:
        keyboard.append([InlineKeyboardButton(a["nome"], callback_data=f"ano_{a['codigo']}|{a['nome']}")])

    nav = []
    if pagina > 0:
        nav.append(InlineKeyboardButton("⬅️ Voltar", callback_data=f"paga_{pagina-1}"))
    if fim < len(anos):
        nav.append(InlineKeyboardButton("➡️ Avançar", callback_data=f"paga_{pagina+1}"))

    if nav:
        keyboard.append(nav)

    texto = f"📅 *Escolha o ano* (Página {pagina+1})"
    await query.message.reply_text(texto, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown")

async def escolher_ano(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data.startswith("paga_"):
        pagina = int(query.data.split("_")[1])
        await mostrar_anos(query, context.user_data["anos"], pagina)
        context.user_data["pagina_ano"] = pagina
        return ANO

    codigo, nome = query.data.split("|")
    codigo = codigo.replace("ano_", "")
    context.user_data["ano_codigo"] = codigo
    context.user_data["ano_nome"] = nome

    await query.edit_message_text(f"📅 *Ano escolhido:* {nome}", parse_mode="Markdown")

    marca = context.user_data["marca_codigo"]
    modelo = context.user_data["modelo_codigo"]

    await query.message.reply_text("🔎 Consultando preço na FIPE...")

    r = requests.get(f"{API_BASE}/marcas/{marca}/modelos/{modelo}/anos/{codigo}")
    dados = r.json()

    msg = (
        "💰 *Resultado FIPE*\n\n"
        f"🚗 {dados['Modelo']}\n"
        f"🏷 Marca: {dados['Marca']}\n"
        f"📅 Ano: {dados['AnoModelo']}\n"
        f"💸 Valor: {dados['Valor']}\n"
        f"⛽ Combustível: {dados['Combustivel']}\n"
        f"📆 Mês referência: {dados['MesReferencia']}"
    )

    keyboard = [[InlineKeyboardButton("🔄 Nova consulta", callback_data="restart")]]
    await query.message.reply_text(msg, parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(keyboard))

    return ConversationHandler.END

async def restart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await start(query, context)
    return MARCA

async def cancelar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ Consulta cancelada.")
    return ConversationHandler.END

def main():
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()

    conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            MARCA: [CallbackQueryHandler(escolher_marca, pattern="^(marca_|pagm_)")],
            MODELO: [CallbackQueryHandler(escolher_modelo, pattern="^(modelo_|pagmo_)")],
            ANO: [CallbackQueryHandler(escolher_ano, pattern="^(ano_|paga_)")],
        },
        fallbacks=[CommandHandler("cancelar", cancelar)],
    )

    app.add_handler(conv)
    app.add_handler(CallbackQueryHandler(restart, pattern="restart"))

    print("✅ FIPE Bot atualizado com botão de nova consulta.")
    app.run_polling()

if __name__ == "__main__":
    main()

import asyncio
import logging
import aiohttp
from aiogram import Bot, Dispatcher, html, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart

# 🚨 KO'RGAZMA SOZLAMALARI:
BOT_TOKEN = "8734804595:AAFSWVjhpJhVy1mhnengojRjU_KICfPTvC0"

# ⚠️ KO'RGAZMA UCHUN TEST REJIMIDAGI MANZILLAR (Bularni o'zingiznikiga o'zgartirishingiz mumkin):
# Hozircha namuna sifatida TON fondi va mashhur kolleksiya manzillari qo'yildi
NFT_COLLECTION_ADDRESS = "EQAG2v_b65g9VnCHZtyw_p7mG6M3_U7X3m38F7Y3b3A3A3A3" # O'zingizning NFT kolleksiya manzilingiz
TRACK_WALLET = "EQCD39VS5JCxInmEM4H_9HB9O79Ii-GJg78odQsWwGwiO-mY"          # Proyekt hamyoni (pul tushadigan joy)
ADMIN_CHAT_ID = 5382093847  # Sizning shaxsiy Telegram ID'ngiz (Botfatherni ochgan profilingiz IDsi)

# Loglarni sozlash
logging.basicConfig(level=logging.INFO)

# Bot va Dispetcher (aiogram v3)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

last_lt = 0

# ------------------------------------------------------------------
# 1-QISM: BLOCKCHAIN TRACKER (Real vaqtda TON/USDT tushishini kuzatish)
# ------------------------------------------------------------------
async def track_wallet_transactions():
    global last_lt
    url = f"https://toncenter.com/api/v2/getTransactions?address={TRACK_WALLET}&limit=5"
    
    async with aiohttp.ClientSession() as session:
        while True:
            try:
                async with session.get(url) as response:
                    if response.status == 200:
                        data = await response.json()
                        if data.get("ok") and "result" in data:
                            txs = data["result"]
                            
                            if not txs:
                                continue
                                
                            if last_lt == 0:
                                last_lt = int(txs[0]["transaction_id"]["lt"])
                                logging.info(f"Tracker muvaffaqiyatli ishga tushdi. LT: {last_lt}")
                                await asyncio.sleep(10)
                                continue
                            
                            for tx in reversed(txs):
                                current_lt = int(tx["transaction_id"]["lt"])
                                
                                if current_lt > last_lt:
                                    in_msg = tx.get("in_msg", {})
                                    value = int(in_msg.get("value", 0)) / 10**9 # Nanoton -> TON
                                    sender = in_msg.get("source", "Noma'lum")
                                    
                                    if value > 0:
                                        # 💰 Loyihaga pul tushganda srazi adminga xabar boradi
                                        alert_text = (
                                            f"💰 <b>YANGI TO'LOV ANIQLANDI!</b>\n\n"
                                            f"👤 <b>Yuboruvchi:</b> <code>{sender[:6]}...{sender[-6:]}</code>\n"
                                            f"💵 <b>Miqdori:</b> <code>{value:.4f} TON</code>\n"
                                            f"⛓ <b>Tranzaksiya (LT):</b> <code>{current_lt}</code>\n\n"
                                            f"🔥 Hamyonga mablag' kelib tushdi! Skript ishlamoqda."
                                        )
                                        try:
                                            await bot.send_message(chat_id=ADMIN_CHAT_ID, text=alert_text, parse_mode="HTML")
                                        except Exception as msg_error:
                                            logging.error(f"Adminga xabar yuborishda xatolik (Admin botga /start bosgan bo'lishi kerak): {msg_error}")
                                    
                                    last_lt = current_lt
                                    
            except Exception as e:
                logging.error(f"Blockchain trekerida xatolik: {e}")
                
            await asyncio.sleep(15) # Har 15 sekundda tekshirish

# ------------------------------------------------------------------
# 2-QISM: NFT-KEY AKSESS NAZORATI (Foydalanuvchi qismi)
# ------------------------------------------------------------------
async def check_nft_ownership(wallet: str) -> bool:
    url = f"https://toncenter.com/api/v2/getNftItemsByOwner?ownerAddress={wallet}"
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    if data.get("ok") and "result" in data:
                        for item in data["result"]:
                            if item.get("collection_address") == NFT_COLLECTION_ADDRESS:
                                return True
        except Exception as e:
            logging.error(f"NFT tekshirishda xatolik: {e}")
    return False

# Start komandasi
@dp.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "👋 <b>Xush kelibsiz!</b>\n\n"
        "Maxsus yopiq panel va multifunctional Marketplace'ga kirish uchun TON hamyon manzilingizni (Wallet Address) yuboring:"
    )

# Hamyon manzilini qabul qilish va tekshirish
@dp.message(F.text)
async def process_wallet_address(message: Message):
    wallet_address = message.text.strip()
    
    # TON hamyon validatsiyasi (EQ yoki UQ)
    if not (wallet_address.startswith("EQ") or wallet_address.startswith("UQ")) or len(wallet_address) < 40:
        await message.answer("❌ Noto'g'ri TON hamyon manzili. Iltimos, qaytadan tekshirib to'g'ri manzil yuboring.")
        return

    await message.answer("🔍 Blockchain track qilinmoqda, hamyoningiz tekshirilmoqda...")
    
    # NFT borligini tekshiramiz
    has_key = await check_nft_ownership(wallet_address)
    
    if has_key:
        # Ruxsat berilgan yopiq multifunctional panel
        kb = [
            [KeyboardButton(text="🛒 Marketplace"), KeyboardButton(text="📊 Profil / Balans")],
            [KeyboardButton(text="⚙️ Maxsus Panel Funksiyalari")]
        ]
        keyboard = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)
        
        await message.answer(
            "✅ <b>Ruxsat berildi!</b>\n\nHamyoningizda NFT-Key aniqlandi. Maxsus ko'p funksiyali panel ochildi:",
            reply_markup=keyboard
        )
    else:
        # NFT yo'q bo'lsa rad etish va sotib olish havolasi
        inline_kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="NFT Key sotib olish (0.02 TON)", url="https://getgems.io")]
        ])
        
        await message.answer(
            "❌ <b>Ruxsat rad etildi!</b>\n\nBu panelga kirish uchun sizda maxsus NFT kalit (Key) bo'lishi shart. Uni quyidagi havola orqali xarid qilishingiz mumkin.",
            reply_markup=inline_kb
        )

# ------------------------------------------------------------------
# Loyihani ishga tushirish
# ------------------------------------------------------------------
async def main():
    # Tracker funksiyasini orqa fonda parallel ishlatamiz
    asyncio.create_task(track_wallet_transactions())
    # Botni ishga tushiramiz
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

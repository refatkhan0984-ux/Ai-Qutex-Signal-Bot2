# Ai-Qutex-Signal-Bot2import requests
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import time
import math
import threading
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from datetime import datetime

# ==================== ১. কনফিগারেশন ====================
TELEGRAM_TOKEN = "8838605421:AAHPKwsSkYL-s6X4LyXOiawtl3YteBIS9FU"
CHAT_ID = "7094045595"
SYMBOL = "EURUSDT"  
YOUR_TELEGRAM_USERNAME = "REFAT976"  

bot = telebot.TeleBot(TELEGRAM_TOKEN)

# ==================== ২. বাটন মেনু তৈরির ফাংশন ====================
def main_menu_keyboard():
    markup = InlineKeyboardMarkup()
    markup.row_width = 1
    
    btn_signal = InlineKeyboardButton("📊 এখনই Signal পান", callback_data="get_signal")
    btn_currency = InlineKeyboardButton("📋 Currency List", callback_data="currency_list")
    btn_help = InlineKeyboardButton("ℹ️ Help", callback_data="help_info")
    
    markup.add(btn_signal, btn_currency, btn_help)
    return markup

# ==================== ৩. কমান্ড হ্যান্ডেলার্স ====================
@bot.message_handler(commands=['start'])
def send_welcome(message):
    welcome_text = (
        "✨ **আপনাকে স্বাগতম Trader Rifat এর পক্ষ থেকে** ✨\n\n"
        f"🤖 আমি আপনার প্রফেশনাল বাইনারি অপশনস সিগন্যাল বট।\n"
        f"📈 ব্যাকগ্রাউন্ডে {SYMBOL} মার্কেট ২৪ ঘণ্টা স্ক্যান করা হচ্ছে।"
    )
    bot.send_message(message.chat.id, welcome_text, parse_mode="Markdown", reply_markup=main_menu_keyboard())

# ==================== ৪. বাটনের ক্লিকের রেসপন্স (Callback) ====================
@bot.callback_query_handler(func=lambda call: True)
def callback_listener(call):
    if call.data == "get_signal":
        bot.answer_callback_query(call.id, "মার্কেট চেক করা হচ্ছে...")
        closes, highs, lows = get_klines(SYMBOL)
        if closes:
            rsi = calculate_rsi(closes)
            price = closes[-1]
            status_msg = f"📊 **বর্তমান মার্কেট স্ট্যাটাস:**\n\n🔹 Asset: {SYMBOL}\n💵 দাম: {price}\n📉 RSI: {rsi:.2f}\n\n*বট ব্যাকগ্রাউন্ডে কড়া সিগন্যাল খুঁজছে, পারফেক্ট এন্ট্রি পয়েন্ট পেলে অটোমেটিক ইনবক্সে মেইন সিগন্যাল চলে আসবে।*"
            bot.send_message(call.message.chat.id, status_msg, parse_mode="Markdown")
        else:
            bot.send_message(call.message.chat.id, "❌ ডাটা কানেকশনে সমস্যা হচ্ছে, একটু পর চেষ্টা করুন।")
            
    elif call.data == "currency_list":
        bot.answer_callback_query(call.id)
        list_msg = f"📋 **সচল কারেন্সি তালিকা:**\n\n✅ {SYMBOL} (১ মিনিটের ক্যান্ডেল এনালাইসিস)"
        bot.send_message(call.message.chat.id, list_msg, parse_mode="Markdown")
        
    elif call.data == "help_info":
        bot.answer_callback_query(call.id)
        help_markup = InlineKeyboardMarkup()
        btn_contact = InlineKeyboardButton("💬 Trader Rifat কে মেসেজ দিন", url=f"https://t.me/{YOUR_TELEGRAM_USERNAME}")
        help_markup.add(btn_contact)
        
        help_msg = "ℹ️ **সহায়তা কেন্দ্র:**\n\nবটের যেকোনো সমস্যায় বা ভিআইপি অ্যাক্সেসের জন্য সরাসরি নিচে বাটনে চাপ দিয়ে এডমিনের সাথে যোগাযোগ করুন।"
        bot.send_message(call.message.chat.id, help_msg, parse_mode="Markdown", reply_markup=help_markup)

# ==================== ৫. সিগন্যাল ক্যালকুলেশন লজিক ====================
def get_klines(symbol, interval='1m', limit=100):
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval={interval}&limit={limit}"
    try:
        response = requests.get(url).json()
        closes = [float(candle[4]) for candle in response]
        highs = [float(candle[2]) for candle in response]
        lows = [float(candle[3]) for candle in response]
        return closes, highs, lows
    except:
        return None, None, None

def calculate_rsi(closes, period=14):
    gains, losses = [], []
    for i in range(1, len(closes)):
        diff = closes[i] - closes[i-1]
        gains.append(max(diff, 0))
        losses.append(max(-diff, 0))
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for i in range(period, len(gains)):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
    if avg_loss == 0: return 100
    return 100 - (100 / (1 + (avg_gain / avg_loss)))

def calculate_bollinger_bands(closes, period=20, num_std=2):
    sma = sum(closes[-period:]) / period
    variance = sum((x - sma) ** 2 for x in closes[-period:]) / period
    return sma + (num_std * math.sqrt(variance)), sma - (num_std * math.sqrt(variance))

def calculate_stochastic(closes, highs, lows, k_period=14, d_period=3):
    k_values = []
    for i in range(len(closes) - k_period + 1):
        highest_high = max(highs[i:i+k_period])
        lowest_low = min(lows[i:i+k_period])
        current_close = closes[i+k_period-1]
        k = 50 if (highest_high - lowest_low) == 0 else ((current_close - lowest_low) / (highest_high - lowest_low)) * 100
        k_values.append(k)
    return k_values[-1], sum(k_values[-d_period:]) / d_period

# ==================== ৬. ব্যাকগ্রাউন্ড সিগন্যাল লুপ ====================
def signal_loop():
    print("ব্যাকগ্রাউন্ড সিগন্যাল স্ক্যানার রানিং...")
    while True:
        try:
            closes, highs, lows = get_klines(SYMBOL)
            if closes:
                rsi = calculate_rsi(closes)
                bb_upper, bb_lower = calculate_bollinger_bands(closes)
                stoch_k, stoch_d = calculate_stochastic(closes, highs, lows)
                price = closes[-1]
                
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Price: {price} | RSI: {rsi:.2f}")

                if price <= bb_lower and rsi <= 30 and stoch_k < 20 and stoch_k > stoch_d:
                    msg = (
                        f"🟢 **STRONG CALL (UP) SIGNAL** 🟢\n\n"
                        f"📊 Asset: {SYMBOL} (Quotex/QX)\n"
                        f"⏰ Expiry: 1 Min\n"
                        f"💵 Entry Price: {price}\n\n"
                        f"🎯 **Technical Confirmations:**\n"
                        f"▫️ RSI: {rsi:.2f} (Oversold)\n"
                        f"▫️ Stochastic: {stoch_k:.2f}\n"
                        f"▫️ Bollinger Band: Broken Lower Band"
                    )
                    bot.send_message(CHAT_ID, msg, parse_mode="Markdown")
                    time.sleep(60)
                    
                elif price >= bb_upper and rsi >= 70 and stoch_k > 80 and stoch_k < stoch_d:
                    msg = (
                        f"🔴 **STRONG PUT (DOWN) SIGNAL** 🔴\n\n"
                        f"📊 Asset: {SYMBOL} (Quotex/QX)\n"
                        f"⏰ Expiry: 1 Min\n"
                        f"💵 Entry Price: {price}\n\n"
                        f"🎯 **Technical Confirmations:**\n"
                        f"▫️ RSI: {rsi:.2f} (Overbought)\n"
                        f"▫️ Stochastic: {stoch_k:.2f}\n"
                        f"▫️ Bollinger Band: Broken Upper Band"
                    )
                    bot.send_message(CHAT_ID, msg, parse_mode="Markdown")
                    time.sleep(60)
        except Exception as e:
            print(f"লুপে ত্রুটি: {e}")
        time.sleep(10)

# ==================== ৭. রেন্ডার হোস্টিংয়ের জন্য ফেক ওয়েব সার্ভার ====================
class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(b"Bot is Running Perfectly!")

def run_web_server():
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(('0.0.0.0', port), HealthCheckHandler)
    print(f"ওয়েব সার্ভার চালু হয়েছে পোর্ট: {port}")
    server.serve_forever()

# ==================== ৮. রান করা ====================
if __name__ == "__main__":
    # সিগন্যাল লুপ আলাদা থ্রেডে চালু
    t1 = threading.Thread(target=signal_loop)
    t1.daemon = True
    t1.start()
    
    # ফেক ওয়েব সার্ভার আলাদা থ্রেডে চালু (Render-এর পোর্ট এরর দূর করার জন্য)
    t2 = threading.Thread(target=run_web_server)
    t2.daemon = True
    t2.start()
    
    print("টেলিগ্রাম মেনু লিসেনার চালু হয়েছে...")
    bot.infinity_polling()

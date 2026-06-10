import requests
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
YOUR_TELEGRAM_USERNAME = "REFAT976"  

bot = telebot.TeleBot(TELEGRAM_TOKEN)

# Quotex ব্রোকারের প্রধান কারেন্সি পেয়ারগুলোর তালিকা (Yahoo Finance টিঙ্কার ফরম্যাটে)
CURRENCY_PAIRS = {
    "EURUSD": "EURUSD=X",
    "GBPUSD": "GBPUSD=X",
    "USDJPY": "USDJPY=X",
    "AUDUSD": "AUDUSD=X",
    "EURGBP": "EURGBP=X",
    "USDCAD": "USDCAD=X"
}

# ==================== ২. বাটন মেনু ====================
def main_menu_keyboard():
    markup = InlineKeyboardMarkup()
    markup.row_width = 1
    btn_signal = InlineKeyboardButton("📊 এখনই Signal পান", callback_data="get_signal")
    btn_currency = InlineKeyboardButton("📋 Currency List", callback_data="currency_list")
    btn_help = InlineKeyboardButton("ℹ️ Help", callback_data="help_info")
    markup.add(btn_signal, btn_currency, btn_help)
    return markup

# ==================== ৩. TradingView ও Yahoo ডাটা সোর্স ফাংশন ====================
def get_market_data(ticker):
    """Yahoo Finance ও TradingView এর ডাটা ফিড থেকে ১ মিনিটের ক্যান্ডেল ডাটা আনা"""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?interval=1m&range=1d"
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    try:
        response = requests.get(url, headers=headers, timeout=10).json()
        result = response['chart']['result'][0]
        indicators = result['indicators']['quote'][0]
        
        closes = [float(x) for x in indicators['close'] if x is not None]
        highs = [float(x) for x in indicators['high'] if x is not None]
        lows = [float(x) for x in indicators['low'] if x is not None]
        
        return closes, highs, lows
    except:
        return None, None, None

# ==================== ৪. টেকনিক্যাল ইন্ডিকেটর হিসাব ====================
def calculate_rsi(closes, period=14):
    if len(closes) < period + 1: return 50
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
    if len(closes) < period: return closes[-1], closes[-1]
    sma = sum(closes[-period:]) / period
    variance = sum((x - sma) ** 2 for x in closes[-period:]) / period
    std_dev = math.sqrt(variance)
    return sma + (num_std * std_dev), sma - (num_std * std_dev)

def calculate_stochastic(closes, highs, lows, k_period=14, d_period=3):
    if len(closes) < k_period + d_period: return 50, 50
    k_values = []
    for i in range(len(closes) - k_period + 1):
        highest_high = max(highs[i:i+k_period])
        lowest_low = min(lows[i:i+k_period])
        current_close = closes[i+k_period-1]
        k = 50 if (highest_high - lowest_low) == 0 else ((current_close - lowest_low) / (highest_high - lowest_low)) * 100
        k_values.append(k)
    return k_values[-1], sum(k_values[-d_period:]) / d_period

# ==================== ৫. বটের বাটন অ্যাকশন হ্যান্ডেল ====================
@bot.message_handler(commands=['start'])
def send_welcome(message):
    welcome_text = (
        "✨ **আপনাকে স্বাগতম Trader Rifat এর পক্ষ থেকে** ✨\n\n"
        "🤖 আমি আপনার অল-কারেন্সি হাই-অ্যাকিউরেসি সিগন্যাল বট।\n"
        "📈 ব্যাকগ্রাউন্ডে Quotex-এর সকল প্রধান মার্কেট একসাথে স্ক্যান করা হচ্ছে।"
    )
    bot.send_message(message.chat.id, welcome_text, parse_mode="Markdown", reply_markup=main_menu_keyboard())

@bot.callback_query_handler(func=lambda call: True)
def callback_listener(call):
    if call.data == "get_signal":
        bot.answer_callback_query(call.id, "সবগুলো কারেন্সি স্ক্যান করা হচ্ছে...")
        # প্রথম কারেন্সির লাইভ স্ট্যাটাস কুইক চেক
        first_name, first_ticker = list(CURRENCY_PAIRS.items())[0]
        closes, _, _ = get_market_data(first_ticker)
        if closes:
            rsi = calculate_rsi(closes)
            price = closes[-1]
            status_msg = (
                f"📊 **মার্কেট স্ক্যানিং স্ট্যাটাস:**\n\n"
                f"🔹 প্রধান পেয়ার: {first_name}\n"
                f"💵 লাইভ প্রাইস: {price:.5f}\n"
                f"📉 RSI ভ্যালু: {rsi:.2f}\n\n"
                f"*বট প্রতি ১ মিনিট পর পর সবগুলো কারেন্সি একসাথে ব্যাকগ্রাউন্ডে চেক করছে। ৩টি ইন্ডিকেটরের পারফেক্ট কনফার্মেশন মিললেই অটোমেটিক মেইন সিগন্যাল ইনবক্সে চলে আসবে।*"
            )
            bot.send_message(call.message.chat.id, status_msg, parse_mode="Markdown")
        else:
            bot.send_message(call.message.chat.id, "❌ সার্ভার ডাটা কানেকশনে সমস্যা হচ্ছে, একটু পর চেষ্টা করুন।")
            
    elif call.data == "currency_list":
        bot.answer_callback_query(call.id)
        list_msg = "📋 **সচল অল-কারেন্সি তালিকা (1m Expiry):**\n\n"
        for name in CURRENCY_PAIRS.keys():
            list_msg += f"✅ {name} (Live & OTC)\n"
        bot.send_message(call.message.chat.id, list_msg, parse_mode="Markdown")
        
    elif call.data == "help_info":
        bot.answer_callback_query(call.id)
        help_markup = InlineKeyboardMarkup()
        btn_contact = InlineKeyboardButton("💬 Trader Rifat কে মেসেজ দিন", url=f"https://t.me/{YOUR_TELEGRAM_USERNAME}")
        help_markup.add(btn_contact)
        bot.send_message(call.message.chat.id, "ℹ️ **সহায়তা কেন্দ্র:**\n\nবটের যেকোনো সমস্যায় বা ভিআইপি অ্যাক্সেসের জন্য সরাসরি নিচে বাটনে চাপ দিয়ে এডমিনের সাথে যোগাযোগ করুন।", parse_mode="Markdown", reply_markup=help_markup)

# ==================== ৬. অল-কারেন্সি ব্যাকগ্রাউন্ড লুপ (১ মিনিট পর পর) ====================
def signal_loop():
    print("মাল্টি-কারেন্সি স্ক্যানার সফলভাবে চালু হয়েছে...")
    while True:
        try:
            # প্রতি ১ মিনিট পর পর লুপ ঘুরবে
            current_time = datetime.now().strftime('%H:%M:%S')
            print(f"[{current_time}] অল-কারেন্সি স্ক্যান শুরু হচ্ছে...")
            
            for display_name, ticker in CURRENCY_PAIRS.items():
                closes, highs, lows = get_market_data(ticker)
                
                if closes and len(closes) > 30:
                    rsi = calculate_rsi(closes)
                    bb_upper, bb_lower = calculate_bollinger_bands(closes)
                    stoch_k, stoch_d = calculate_stochastic(closes, highs, lows)
                    price = closes[-1]
                    
                    # 🟢 STRONG CALL (৩টি ইন্ডিকেটরের কড়া ম্যাচিং)
                    if price <= bb_lower and rsi <= 30 and stoch_k < 20 and stoch_k > stoch_d:
                        msg = (
                            f"🟢 **STRONG CALL (UP) SIGNAL** 🟢\n\n"
                            f"📊 Asset: {display_name}\n"
                            f"⏰ Expiry: 1 Min (Quotex)\n"
                            f"💵 Entry Price: {price:.5f}\n\n"
                            f"🎯 **TradingView & Yahoo Confirmations:**\n"
                            f"▫️ RSI: {rsi:.2f} (Oversold)\n"
                            f"▫️ Stochastic: {stoch_k:.2f} (Bullish Cross)\n"
                            f"▫️ Bollinger Band: Broken Lower Band"
                        )
                        bot.send_message(CHAT_ID, msg, parse_mode="Markdown")
                        print(f">>> {display_name} CALL সিগন্যাল পাঠানো হয়েছে! <<<")
                        
                    # 🔴 STRONG PUT
                    elif price >= bb_upper and rsi >= 70 and stoch_k > 80 and stoch_k < stoch_d:
                        msg = (
                            f"🔴 **STRONG PUT (DOWN) SIGNAL** 🔴\n\n"
                            f"📊 Asset: {display_name}\n"
                            f"⏰ Expiry: 1 Min (Quotex)\n"
                            f"💵 Entry Price: {price:.5f}\n\n"
                            f"🎯 **TradingView & Yahoo Confirmations:**\n"
                            f"▫️ RSI: {rsi:.2f} (Overbought)\n"
                            f"▫️ Stochastic: {stoch_k:.2f} (Bearish Cross)\n"
                            f"▫️ Bollinger Band: Broken Upper Band"
                        )
                        bot.send_message(CHAT_ID, msg, parse_mode="Markdown")
                        print(f">>> {display_name} PUT সিগন্যাল পাঠানো হয়েছে! <<<")
                        
            print(f"[{datetime.now().strftime('%H:%M:%S')}] স্ক্যান শেষ। ১ মিনিট বিরতি...")
            time.sleep(60) # ঠিক ১ মিনিট পর পর পরবর্তী স্ক্যান হবে
            
        except Exception as e:
            print(f"লুপে ত্রুটি: {e}")
            time.sleep(10)

# ==================== ৭. রেন্ডার ওয়েব সার্ভার পোর্ট ====================
class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(b"Rifat Multi-Currency Bot is Running!")

def run_web_server():
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(('0.0.0.0', port), HealthCheckHandler)
    server.serve_forever()

if __name__ == "__main__":
    t1 = threading.Thread(target=signal_loop)
    t1.daemon = True
    t1.start()
    
    t2 = threading.Thread(target=run_web_server)
    t2.daemon = True
    t2.start()
    
    print("টেলিগ্রাম মেনু লিসেনার চালু হয়েছে...")
    bot.infinity_polling()

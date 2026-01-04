"""
Configuration file for Quanta Particle Telegram Bot
Loads environment variables from .env file
"""
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Telegram Bot Token (get from BotFather)
TELEGRAM_BOT_TOKEN = os.getenv('Bot_Token') or os.getenv('BOT_TOKEN') or os.getenv('TELEGRAM_BOT_TOKEN')

if not TELEGRAM_BOT_TOKEN:
    raise ValueError(
        "Telegram Bot Token not found! "
        "Please create a .env file with: Bot_Token=your_token_here"
    )

# Admin Telegram IDs (comma-separated list)
ADMIN_IDS = [
    int(admin_id.strip()) 
    for admin_id in os.getenv('ADMIN_IDS', '').split(',') 
    if admin_id.strip().isdigit()
]

# Company Wallet Address (for deposits and withdrawals)
COMPANY_WALLET_ADDRESS = os.getenv('COMPANY_WALLET_ADDRESS', '0xCompanyWalletAddress')

# Company Wallet Private Key (for processing withdrawals)
# IMPORTANT: Keep this secure! Never commit to public repositories
COMPANY_WALLET_PRIVATE_KEY = os.getenv('COMPANY_WALLET_PRIVATE_KEY', '')

# Minimum withdrawal amount
MIN_WITHDRAWAL_AMOUNT = float(os.getenv('MIN_WITHDRAWAL_AMOUNT', '10.0'))

# Entry fee amount
ENTRY_FEE_AMOUNT = float(os.getenv('ENTRY_FEE_AMOUNT', '100.0'))

# Special Company Referral Code (users with this code don't need to pay entry fee)
COMPANY_REFERRAL_CODE = os.getenv('COMPANY_REFERRAL_CODE', 'CY3OSHGC')


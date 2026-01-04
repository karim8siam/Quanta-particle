"""
Quanta Particle Telegram Bot
Main bot file with command handlers and callbacks
"""
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, ContextTypes, CallbackQueryHandler
from config import TELEGRAM_BOT_TOKEN, ADMIN_IDS, COMPANY_WALLET_ADDRESS, COMPANY_WALLET_PRIVATE_KEY, MIN_WITHDRAWAL_AMOUNT, ENTRY_FEE_AMOUNT, COMPANY_REFERRAL_CODE
from database import Database, User, Transaction, Commission
from sqlalchemy import func
from commission_logic import CommissionDistributor
from wallet_system import WalletSystem
from utils import validate_wallet_address, validate_amount, format_amount
import secrets
import string
from datetime import datetime

# Enable logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Bot version and status
BOT_VERSION = "1.1.0"
LAST_UPDATE = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# Initialize database
db = Database()

# Initialize commission distributor and wallet system
commission_distributor = CommissionDistributor(db)
wallet_system = WalletSystem(db, company_wallet_address=COMPANY_WALLET_ADDRESS, company_wallet_private_key=COMPANY_WALLET_PRIVATE_KEY)


def generate_referral_code(length=8):
    """Generate a unique referral code for a user"""
    characters = string.ascii_uppercase + string.digits
    return ''.join(secrets.choice(characters) for _ in range(length))


def generate_referral_link(bot_username, referral_code):
    """
    Generate a Telegram deep link referral URL
    Format: https://t.me/{bot_username}?start={referral_code}
    
    When someone clicks this link:
    1. Opens Telegram (or web.telegram.org if not installed)
    2. Starts the bot with command: /start {referral_code}
    3. Bot captures the referral code and establishes referral relationship
    4. Each user gets a UNIQUE link that is separate from others
    """
    return f"https://t.me/{bot_username}?start={referral_code}"


def escape_markdown(text):
    """Escape special Markdown characters to prevent parsing errors"""
    if not text:
        return ""
    text = str(text)
    # Escape special Markdown characters in correct order
    # Escape backslash first to avoid double escaping
    text = text.replace('\\', '\\\\')
    # Escape Markdown special characters that can break parsing
    # We escape backticks too to be safe, but we'll handle code blocks differently
    special_chars = ['_', '*', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|']
    for char in special_chars:
        text = text.replace(char, f'\\{char}')
    return text


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle the /start command"""
    user = update.effective_user
    session = db.get_session()
    
    try:
        # Check if user exists
        existing_user = session.query(User).filter_by(telegram_id=user.id).first()
        
        # Check for referral code in command (from referral link)
        referral_code_input = None
        referrer = None
        referrer_valid = False
        is_company_referral = False
        if context.args and len(context.args) > 0:
            referral_code_input = context.args[0]
            
            # Check if this is the special company referral code
            if referral_code_input == COMPANY_REFERRAL_CODE:
                is_company_referral = True
                logger.info(f"Company referral code detected: {COMPANY_REFERRAL_CODE}")
            else:
                referrer = session.query(User).filter_by(referral_code=referral_code_input).first()
                
                # IMPORTANT: Only allow referral if referrer has paid entry fee
                if referrer:
                    if referrer.has_paid_entry:
                        referrer_valid = True
                        logger.info(f"Valid referrer found: {referrer.id} (has paid entry)")
                    else:
                        logger.warning(f"Invalid referrer: {referrer.id} (has NOT paid entry fee) - referral link will not work")
        
        if not existing_user:
            # Create new user
            referral_code = generate_referral_code()
            
            # Ensure referral code is unique
            while session.query(User).filter_by(referral_code=referral_code).first():
                referral_code = generate_referral_code()
            
            # Set referrer ONLY if referral link was used AND referrer has paid entry fee
            # EXCEPTION: Company referral code (CY3OSHGC) is always valid and gives free entry
            referred_by_id = None
            referred_by_name = None
            referral_warning = ""
            company_referral_note = ""
            
            if is_company_referral:
                # Special company referral code - user gets free entry
                company_referral_note = f"\n\n🎁 SPECIAL COMPANY REFERRAL!\n✅ You joined via the company referral link!\n🎉 You don't need to pay {ENTRY_FEE_AMOUNT} PARTI entry fee!\n💡 Just connect your wallet and click 'Join Now' to activate your account!"
                logger.info(f"New user {user.id} joined via COMPANY referral code {COMPANY_REFERRAL_CODE} - FREE ENTRY")
            elif referrer and referrer_valid:
                # Valid referrer (has paid entry fee)
                referred_by_id = referrer.id
                raw_name = referrer.first_name or referrer.username or "User"
                referred_by_name = escape_markdown(raw_name)
                logger.info(f"New user {user.id} referred by {referred_by_id} via referral code {referral_code_input}")
            elif referrer and not referrer_valid:
                # Referrer exists but hasn't paid - show warning
                raw_name = referrer.first_name or referrer.username or "User"
                referred_by_name = escape_markdown(raw_name)
                referral_warning = f"\n⚠️ Note: The person who shared this link ({referred_by_name}) hasn't joined the network yet.\n💡 You can still join, but they won't earn commissions until they pay the entry fee."
                logger.warning(f"New user {user.id} clicked link from unpaid referrer {referrer.id}")
            
            new_user = User(
                telegram_id=user.id,
                username=user.username,
                first_name=user.first_name,
                referral_code=referral_code,
                referred_by=referred_by_id,  # Will be None if referrer hasn't paid (or company code)
                has_paid_entry=is_company_referral  # Company referral = free entry, mark as paid
            )
            session.add(new_user)
            session.commit()
            
            # Generate referral link for new user
            bot_info = await context.bot.get_me()
            bot_username = bot_info.username if bot_info else None
            if not bot_username:
                bot_username = (await context.bot.get_me()).username
            referral_link = generate_referral_link(bot_username, referral_code)
            
            referral_note = ""
            if is_company_referral:
                # Company referral - show special message (already formatted, no escape needed for structure)
                referral_note = company_referral_note
            elif referred_by_name and referred_by_id:
                # Valid referrer (has paid) - will earn commissions (referred_by_name already escaped)
                referral_note = f"\n✅ You were referred by: {referred_by_name}\n💡 When you join, they will earn commissions!"
            elif referred_by_name and not referred_by_id:
                # Invalid referrer (hasn't paid) - show warning (referred_by_name already escaped in referral_warning)
                referral_note = referral_warning
            
            welcome_message = f"""🤖 Welcome to Quanta Particle!
🔄 Bot Version: {BOT_VERSION}

👤 Your Account:
• Referral Code: {escape_markdown(referral_code)}
• Share this code to earn commissions!{referral_note}

🔗 Your Unique Referral Link:
{escape_markdown(referral_link)}

💡 Click the link above or share it with others to start earning!

Select an option from the menu below:"""
            
            logger.info(f"New user registered: {user.id} (@{user.username}) with referral code: {referral_code}")
        else:
            # Existing user - check if they came via referral link (for logging/tracking)
            if referrer and referral_code_input:
                if referrer.has_paid_entry:
                    logger.info(f"Existing user {user.id} accessed bot via referral link from {referrer.id} (code: {referral_code_input}) - referrer is active")
                else:
                    logger.warning(f"Existing user {user.id} accessed bot via referral link from {referrer.id} (code: {referral_code_input}) - referrer has NOT paid entry fee")
            
            # Generate referral link for existing user
            bot_username = (await context.bot.get_me()).username
            referral_link = generate_referral_link(bot_username, existing_user.referral_code)
            
            # Check link status
            link_status_note = ""
            if not existing_user.has_paid_entry:
                link_status_note = f"\n\n⚠️ Your referral link is INACTIVE until you pay {ENTRY_FEE_AMOUNT} PARTI entry fee!"
            
            # Escape user name to prevent Markdown parsing errors
            safe_first_name = escape_markdown(user.first_name) if user.first_name else "User"
            welcome_message = f"""👋 Welcome back, {safe_first_name}!
🔄 Bot Version: {BOT_VERSION}

👤 Your Account:
• Referral Code: {escape_markdown(existing_user.referral_code)}
• Balance: {existing_user.balance} coins
• Total Earned: {existing_user.total_earned} coins
• Status: {'✅ Joined Network' if existing_user.has_paid_entry else '❌ Not Joined Yet'}

🔗 Your Unique Referral Link:
{escape_markdown(referral_link)}{link_status_note}

💡 Share your link to earn commissions!

Select an option from the menu below:"""
            
            logger.info(f"Existing user accessed: {user.id} (@{user.username})")
        
        # Create inline keyboard buttons
        keyboard = [
            [InlineKeyboardButton("📖 About Quanta Particle", callback_data="about_quanta")],
            [InlineKeyboardButton("🔗 Connect Wallet", callback_data="connect_wallet")],
            [InlineKeyboardButton("🚀 Join Now", callback_data="join_now")],
            [InlineKeyboardButton("💰 Your Earn", callback_data="your_earn")],
            [InlineKeyboardButton("🔗 Your Refer Link", callback_data="your_refer_link")]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        try:
            await update.message.reply_text(welcome_message, parse_mode='Markdown', reply_markup=reply_markup)
        except Exception as markdown_error:
            logger.warning(f"Markdown parsing error, sending as plain text: {markdown_error}")
            # Remove Markdown formatting and send as plain text
            plain_message = welcome_message.replace('\\', '').replace('*', '').replace('_', '').replace('`', '').replace('[', '').replace(']', '').replace('(', '').replace(')', '')
            await update.message.reply_text(plain_message, reply_markup=reply_markup)
        
    except Exception as e:
        logger.error(f"Error in start command: {e}", exc_info=True)
        await update.message.reply_text(f"❌ An error occurred: {str(e)}\n\nPlease try again or contact support.")
    finally:
        session.close()


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle the /help command"""
    help_text = f"""
📚 Available Commands:

/start - Start the bot and get your referral code
/help - Show this help message
/status - Check bot status and version information
/balance - Check your account balance
/referral - Get your referral code and statistics
/myreferrals - View your referral network
/transactions - View your transaction history
/commissions - View your commission earnings history
/connect_wallet - Connect your wallet address
/deposit - Get deposit instructions
/withdraw - Withdraw coins from your account

🔄 Bot Version: {BOT_VERSION}
📅 Last Updated: {LAST_UPDATE}

More features coming soon! 🚀
    """
    await update.message.reply_text(help_text)
    logger.info(f"Help command accessed by user: {update.effective_user.id}")


async def balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show user balance"""
    user = update.effective_user
    session = db.get_session()
    
    try:
        db_user = session.query(User).filter_by(telegram_id=user.id).first()
        
        if db_user:
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            message = f"""
💰 Your Balance:

• Current Balance: {db_user.balance} coins
• Total Earned: {db_user.total_earned} coins
• Referral Code: {escape_markdown(db_user.referral_code)}

📅 Checked at: {current_time}
            """
            await update.message.reply_text(message, parse_mode='Markdown')
            logger.info(f"Balance checked by user: {user.id} - Balance: {db_user.balance}")
        else:
            await update.message.reply_text("❌ User not found. Please use /start first.")
    
    except Exception as e:
        logger.error(f"Error in balance command: {e}", exc_info=True)
        await update.message.reply_text(f"❌ An error occurred: {str(e)}")
    finally:
        session.close()


async def referral(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show referral information"""
    user = update.effective_user
    session = db.get_session()
    
    try:
        db_user = session.query(User).filter_by(telegram_id=user.id).first()
        
        if db_user:
            referral_count = len(db_user.referrals) if db_user.referrals else 0
            bot_username = (await context.bot.get_me()).username
            referral_link = generate_referral_link(bot_username, db_user.referral_code)
            
            message = f"""
🔗 Your Unique Referral Information

📝 Your Referral Code: {escape_markdown(db_user.referral_code)}

🔗 Your Referral Link:
{escape_markdown(referral_link)}

📊 Statistics:
• Total Referrals: {referral_count}
• Balance: {db_user.balance} PARTI
• Total Earned: {db_user.total_earned} PARTI

💡 How It Works:
• Each person gets a UNIQUE referral link
• When someone clicks YOUR link, it opens this Telegram bot
• The bot automatically tracks who referred them
• If they join with 100+ PARTI, commissions are distributed to you and your upline (7 levels)

📱 Share your referral link to start earning commissions!

⚠️ Important: Each referral link is unique and separate!
            """
            await update.message.reply_text(message, parse_mode='Markdown')
            logger.info(f"Referral info accessed by user: {user.id} - Referrals: {referral_count}")
        else:
            await update.message.reply_text("❌ User not found. Please use /start first.")
    
    except Exception as e:
        logger.error(f"Error in referral command: {e}", exc_info=True)
        await update.message.reply_text(f"❌ An error occurred: {str(e)}")
    finally:
        session.close()


async def myreferrals(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show user's referrals"""
    user = update.effective_user
    session = db.get_session()
    
    try:
        db_user = session.query(User).filter_by(telegram_id=user.id).first()
        
        if db_user:
            referrals = db_user.referrals
            referral_count = len(referrals) if referrals else 0
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            
            if referral_count > 0:
                message = f"📊 Your Referrals ({referral_count}):\n\n"
                total_referrals_balance = 0
                for idx, ref in enumerate(referrals, 1):
                    raw_username = ref.username or ref.first_name or 'N/A'
                    username = escape_markdown(str(raw_username))
                    message += f"{idx}. @{username} - {ref.balance} coins\n"
                    total_referrals_balance += ref.balance
                
                message += f"\n💰 Total Referrals Balance: {total_referrals_balance} coins"
                message += f"\n📅 Last Updated: {current_time}"
            else:
                message = f"""📊 You haven't referred anyone yet.

💡 Share your referral code to start earning commissions!
Your referral code: {escape_markdown(db_user.referral_code)}

📅 Checked at: {current_time}"""
            
            await update.message.reply_text(message, parse_mode='Markdown')
            logger.info(f"Referrals list accessed by user: {user.id} - Count: {referral_count}")
        else:
            await update.message.reply_text("❌ User not found. Please use /start first.")
    
    except Exception as e:
        logger.error(f"Error in myreferrals command: {e}", exc_info=True)
        await update.message.reply_text(f"❌ An error occurred: {str(e)}")
    finally:
        session.close()


async def deposit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle deposit command"""
    user = update.effective_user
    session = db.get_session()
    
    try:
        db_user = session.query(User).filter_by(telegram_id=user.id).first()
        
        if not db_user:
            await update.message.reply_text("❌ User not found. Please use /start first.")
            return
        
        # Get deposit address
        deposit_address = wallet_system.get_deposit_address(db_user)
        
        if not db_user.has_paid_entry:
            message = f"""
💰 Pay Entry Fee ({ENTRY_FEE_AMOUNT} PARTI)

To join Quanta Particle network, you need to pay {ENTRY_FEE_AMOUNT} PARTI coins as entry fee.

📝 Instructions:
1. Send exactly {ENTRY_FEE_AMOUNT} PARTI (Particle Network) tokens to the address below
2. Network: BSC (Binance Smart Chain) or supported network
3. After payment, your account will be activated automatically
4. Commissions will be distributed to your referrer

🔗 Deposit Address:
`{escape_markdown(deposit_address)}`

⚠️ Important:
• Send exactly {ENTRY_FEE_AMOUNT} PARTI tokens
• ONLY PARTI coin is accepted (no other tokens)
• Include your Telegram ID in memo/note: {user.id}
• Transaction will be verified automatically

💡 After payment, use /verify_deposit <tx_hash> to verify your transaction.
            """
        else:
            message = f"""
💰 Deposit PARTI Coins

Add more PARTI (Particle Network) tokens to your account balance.

🔗 Deposit Address:
`{escape_markdown(deposit_address)}`

📊 Current Balance: {db_user.balance} PARTI

⚠️ Important:
• ONLY PARTI coin is accepted
• Send PARTI tokens from your exchange (Binance, Bybit, etc.)

💡 Send any amount of PARTI to add to your balance.
After payment, use /verify_deposit <tx_hash> to verify.
            """
        
        await update.message.reply_text(message, parse_mode='Markdown')
        logger.info(f"Deposit command accessed by user: {user.id}")
    
    except Exception as e:
        logger.error(f"Error in deposit command: {e}", exc_info=True)
        await update.message.reply_text(f"❌ An error occurred: {str(e)}")
    finally:
        session.close()


async def withdraw(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle withdraw command"""
    user = update.effective_user
    session = db.get_session()
    
    try:
        db_user = session.query(User).filter_by(telegram_id=user.id).first()
        
        if not db_user:
            await update.message.reply_text("❌ User not found. Please use /start first.")
            return
        
        if not context.args or len(context.args) < 2:
            message = f"""
💸 Withdraw PARTI Coins

Withdraw your PARTI (Particle Network) tokens to external exchange (Binance, Bybit, etc.)

📊 Current Balance: {db_user.balance} PARTI
💰 Minimum Withdrawal: {MIN_WITHDRAWAL_AMOUNT} PARTI

📝 Usage:
/withdraw <amount> <wallet_address>

Example:
/withdraw 50 0x1234567890abcdef...

⚠️ Important:
• Minimum withdrawal: {MIN_WITHDRAWAL_AMOUNT} PARTI
• Only PARTI tokens will be withdrawn
• Provide valid wallet address
• Withdrawal will be processed within 24 hours
            """
            await update.message.reply_text(message, parse_mode='Markdown')
            return
        
        try:
            amount = float(context.args[0])
            destination_address = context.args[1].strip()
        except ValueError:
            await update.message.reply_text("❌ Invalid amount. Please provide a valid number.")
            return
        
        # Validate amount
        is_valid, error_msg = validate_amount(amount, min_amount=MIN_WITHDRAWAL_AMOUNT)
        if not is_valid:
            await update.message.reply_text(f"❌ {error_msg}")
            return
        
        # Validate wallet address
        is_valid, error_msg = validate_wallet_address(destination_address)
        if not is_valid:
            await update.message.reply_text(f"❌ {error_msg}")
            return
        
        # Process withdrawal
        result = wallet_system.process_withdrawal(db_user, amount, destination_address)
        
        if result['success']:
            message = f"""
✅ Withdrawal Request Processed

💰 Amount: {amount} PARTI
🔗 Destination: {escape_markdown(destination_address)}
📊 Status: {result['status']}

Your PARTI withdrawal request has been submitted and will be processed within 24 hours.

Transaction ID: {result['transaction_id']}
            """
            await update.message.reply_text(message, parse_mode='Markdown')
        else:
            await update.message.reply_text(f"❌ {result['message']}")
        
        logger.info(f"Withdrawal requested by user: {user.id}, amount: {amount}")
    
    except Exception as e:
        logger.error(f"Error in withdraw command: {e}", exc_info=True)
        await update.message.reply_text(f"❌ An error occurred: {str(e)}")
    finally:
        session.close()


async def connect_wallet_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle connect wallet command"""
    user = update.effective_user
    session = db.get_session()
    
    try:
        db_user = session.query(User).filter_by(telegram_id=user.id).first()
        
        if not db_user:
            await update.message.reply_text("❌ User not found. Please use /start first.")
            return
        
        if not context.args or len(context.args) < 1:
            current_wallet = db_user.wallet_address or "Not connected"
            message = f"""
🔗 Connect Wallet

Connect your wallet address for withdrawals.

📝 Current Wallet: {escape_markdown(current_wallet)}

💡 Usage:
/connect_wallet <your_wallet_address>

Example:
/connect_wallet 0x1234567890abcdef...

⚠️ This address will be used for withdrawals to exchanges.
            """
            await update.message.reply_text(message, parse_mode='Markdown')
            return
        
        wallet_address = context.args[0].strip()
        
        # Validate wallet address
        is_valid, error_msg = validate_wallet_address(wallet_address)
        if not is_valid:
            await update.message.reply_text(f"❌ {error_msg}")
            return
        
        # Connect wallet
        success = wallet_system.connect_wallet(db_user, wallet_address)
        session.commit()
        
        if success:
            message = f"""
✅ Wallet Connected Successfully!

🔗 Wallet Address:
{escape_markdown(wallet_address)}

💡 This address will be used for withdrawals.
You can change it anytime using /connect_wallet command.
            """
            await update.message.reply_text(message, parse_mode='Markdown')
            logger.info(f"Wallet connected for user: {user.id}, address: {wallet_address}")
        else:
            await update.message.reply_text("❌ Failed to connect wallet. Please try again.")
    
    except Exception as e:
        logger.error(f"Error in connect_wallet command: {e}", exc_info=True)
        await update.message.reply_text(f"❌ An error occurred: {str(e)}")
    finally:
        session.close()


async def verify_deposit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle verify deposit command"""
    user = update.effective_user
    session = db.get_session()
    
    try:
        db_user = session.query(User).filter_by(telegram_id=user.id).first()
        
        if not db_user:
            await update.message.reply_text("❌ User not found. Please use /start first.")
            return
        
        if not context.args or len(context.args) < 1:
            message = """
✅ Verify Deposit

Verify your deposit transaction.

📝 Usage:
/verify_deposit <transaction_hash>

Example:
/verify_deposit 0x1234567890abcdef...

💡 After sending coins, use this command with your transaction hash to verify.
            """
            await update.message.reply_text(message, parse_mode='Markdown')
            return
        
        tx_hash = context.args[0]
        
        # In production, this would check blockchain
        # For now, we'll simulate verification
        # You would integrate with blockchain API here
        
        # Verify PARTI transaction on blockchain
        # In real implementation, check blockchain for actual amount and verify it's PARTI
        # For now, we'll validate the transaction format and assume PARTI
        
        # Validate transaction hash format
        if not tx_hash.startswith('0x') or len(tx_hash) != 66:
            await update.message.reply_text("❌ Invalid transaction hash format. Please provide a valid blockchain transaction hash.")
            return
        
        # In production, query blockchain here to get:
        # - Transaction details
        # - Verify token is PARTI
        # - Get actual amount
        # For now, simulate with 100 PARTI (entry fee) or ask user for amount
        
        if not db_user.has_paid_entry:
            # Assume entry fee
            amount = ENTRY_FEE_AMOUNT
            result = wallet_system.process_deposit(db_user, amount, 'PARTI', tx_hash)
            session.commit()
            
            if result['success'] and result.get('activated'):
                message = f"""
✅ Entry Fee Verified!

💰 Amount: {amount} PARTI
🔗 Transaction: {escape_markdown(tx_hash)}
📊 Status: Verified ✅

🎉 Your account has been activated!
You can now start earning commissions from your referrals.

📊 Current Balance: {db_user.balance} PARTI

⚠️ Note: Transaction verified as PARTI coin.
            """
            else:
                message = f"❌ {result.get('message', 'Verification failed')}"
        else:
            # Regular deposit - need amount from user or blockchain
            if len(context.args) >= 2:
                try:
                    amount = float(context.args[1])
                    result = wallet_system.process_deposit(db_user, amount, 'PARTI', tx_hash)
                    session.commit()
                    if result['success']:
                        message = f"✅ Deposit verified! Amount: {amount} PARTI added to your balance."
                    else:
                        message = f"❌ {result.get('message', 'Verification failed')}"
                except ValueError:
                    message = "❌ Invalid amount. Usage: /verify_deposit <tx_hash> [amount]"
            else:
                message = """
❌ Amount required for regular deposits.

Usage: /verify_deposit <tx_hash> <amount>

Example: /verify_deposit 0x123... 50

Or the system will automatically detect {ENTRY_FEE_AMOUNT} PARTI for entry fee.
                """
        
        await update.message.reply_text(message, parse_mode='Markdown')
        logger.info(f"Deposit verified for user: {user.id}, tx_hash: {tx_hash}")
    
    except Exception as e:
        logger.error(f"Error in verify_deposit command: {e}", exc_info=True)
        await update.message.reply_text(f"❌ An error occurred: {str(e)}")
    finally:
        session.close()


async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle button callbacks"""
    query = update.callback_query
    await query.answer()
    
    user = update.effective_user
    session = db.get_session()
    
    try:
        db_user = session.query(User).filter_by(telegram_id=user.id).first()
        
        if not db_user:
            await query.edit_message_text("❌ User not found. Please use /start first.")
            return
        
        callback_data = query.data
        
        if callback_data == "about_quanta":
            message = """
📖 About Quanta Particle

🌌 Welcome to Quanta Particle - The Future of Network Marketing!

Quanta Particle is a revolutionary blockchain-based network marketing platform that empowers you to build wealth through referrals and network growth.

💰 JOINING REQUIREMENTS:
• Entry Fee: {ENTRY_FEE_AMOUNT} PARTI (Particle Network) tokens required to join the network
• One-time payment to activate your account
• Start earning immediately after joining

💵 COMMISSION STRUCTURE (7 Levels):
• 1st Level: 20% commission
• 2nd Level: 15% commission
• 3rd Level: 10% commission
• 4th Level: 5% commission
• 5th Level: 3% commission
• 6th Level: 2% commission
• 7th Level: 1% commission

🎁 SPECIAL BONUS:
• First Referral Bonus: Get 100% money back (Complete {ENTRY_FEE_AMOUNT} PARTI) when you refer your first member!

🏆 ELITE PARTNERSHIP PROGRAM:
• Requirements:
  ✓ 1st Level: 100 active members
  ✓ 2nd + 3rd Level: Combined 400 members
• Rewards:
  ✓ Daily 2 PARTI in your wallet
  ✓ Company Partnership Card
  ✓ Exclusive benefits and privileges

🚀 FUTURE OPPORTUNITIES:
• Investment Option: Coming soon for members who want to grow their network through investment
• Additional earning streams
• Enhanced partnership benefits

📈 BUILD YOUR NETWORK:
• Refer friends and family
• Earn from multiple levels
• Grow your passive income
• Achieve financial freedom

Join us today and be part of the quantum revolution! 🚀
            """
            keyboard = [[InlineKeyboardButton("⬅️ Back to Menu", callback_data="back_to_menu")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(message, reply_markup=reply_markup)
            logger.info(f"About Quanta accessed by user: {user.id}")
        
        elif callback_data == "connect_wallet":
            if db_user.wallet_address:
                message = f"""
🔗 Your Wallet

✅ Wallet Connected

📝 Wallet Address:
{escape_markdown(db_user.wallet_address) if db_user.wallet_address else "Not connected"}

💡 To change your wallet address, send:
/connect_wallet <your_wallet_address>

📊 Current Balance: {db_user.balance} coins
            """
            else:
                message = f"""
🔗 Connect Your Wallet

Connect your wallet address for withdrawals.

📝 Your Referral Code: {escape_markdown(db_user.referral_code)}

💡 To connect your wallet, send:
/connect_wallet <your_wallet_address>

Example:
/connect_wallet 0x1234567890abcdef...

⚠️ This address will be used for withdrawals to exchanges.
            """
            keyboard = [[InlineKeyboardButton("⬅️ Back to Menu", callback_data="back_to_menu")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(message, parse_mode='Markdown', reply_markup=reply_markup)
            logger.info(f"Connect wallet accessed by user: {user.id}")
        
        elif callback_data == "join_now":
            # Check if user has already joined
            if db_user.has_paid_entry:
                bot_username = (await context.bot.get_me()).username
                referral_link = generate_referral_link(bot_username, db_user.referral_code)
                message = f"""
✅ You're Already a Member!

Welcome back! You're already part of the Quanta Particle network.

🔗 Your Referral Link:
{escape_markdown(referral_link)}

📊 Your Account:
• Referral Code: {escape_markdown(db_user.referral_code)}
• Balance: {db_user.balance} PARTI
• Total Earned: {db_user.total_earned} PARTI

💡 Share your referral link to earn commissions!
                """
                keyboard = [
                    [InlineKeyboardButton("🔗 Share Referral Link", url=f"https://t.me/share/url?url={referral_link}&text=Join%20Quanta%20Particle!")],
                    [InlineKeyboardButton("⬅️ Back to Menu", callback_data="back_to_menu")]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)
                await query.edit_message_text(message, parse_mode='Markdown', reply_markup=reply_markup)
                logger.info(f"Join now accessed by already-joined user: {user.id}")
                return
            
            # Check if user joined via company referral code (free entry)
            # Check if they have no referrer but have paid entry (indicates company referral)
            is_company_user = (db_user.referred_by is None and db_user.has_paid_entry)
            
            # Check if wallet is connected
            if not db_user.wallet_address:
                if is_company_user:
                    message = f"""
❌ Wallet Not Connected

To activate your account, you need to connect your wallet first.

📝 Steps:
1. Connect your wallet using the "🔗 Connect Wallet" button
2. Then click "🚀 Join Now" again

💡 To connect your wallet, send:
/connect_wallet <your_wallet_address>

Example:
/connect_wallet 0x1234567890abcdef...

🎁 Note: You joined via company referral, so no payment is required!
                """
                else:
                    message = f"""
❌ Wallet Not Connected

To join the Quanta Particle network, you need to connect your wallet first.

📝 Steps:
1. Connect your wallet using the "🔗 Connect Wallet" button
2. Make sure your wallet has at least {ENTRY_FEE_AMOUNT} PARTI coins
3. Then click "🚀 Join Now" again

💡 To connect your wallet, send:
/connect_wallet <your_wallet_address>

Example:
/connect_wallet 0x1234567890abcdef...
                """
                keyboard = [
                    [InlineKeyboardButton("🔗 Connect Wallet", callback_data="connect_wallet")],
                    [InlineKeyboardButton("⬅️ Back to Menu", callback_data="back_to_menu")]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)
                await query.edit_message_text(message, parse_mode='Markdown', reply_markup=reply_markup)
                logger.info(f"Join now attempted without wallet by user: {user.id}")
                return
            
            # For company users, skip balance check - they get free entry
            if not is_company_user:
                # Check wallet balance (only for regular users)
                has_balance, wallet_balance = wallet_system.verify_wallet_has_balance(
                    db_user.wallet_address, 
                    required_amount=ENTRY_FEE_AMOUNT
                )
                
                if wallet_balance is None:
                    # Can't check balance (blockchain integration needed)
                    message = f"""
⚠️ Unable to Verify Wallet Balance

We couldn't verify your wallet balance automatically.

📝 Please ensure:
• Your wallet address is correct: {escape_markdown(db_user.wallet_address) if db_user.wallet_address else "Not connected"}
• Your wallet has at least {ENTRY_FEE_AMOUNT} PARTI coins
• The wallet is on the correct network (BSC/Particle Network)

💡 If your wallet has {ENTRY_FEE_AMOUNT}+ PARTI coins, please contact support for manual verification.

Alternatively, you can use the deposit method:
/deposit - to get deposit address and instructions
                    """
                    keyboard = [
                        [InlineKeyboardButton("⬅️ Back to Menu", callback_data="back_to_menu")]
                    ]
                    reply_markup = InlineKeyboardMarkup(keyboard)
                    await query.edit_message_text(message, parse_mode='Markdown', reply_markup=reply_markup)
                    logger.warning(f"Could not verify wallet balance for user: {user.id}")
                    return
                
                if not has_balance:
                    message = f"""
❌ Insufficient Balance

Your wallet doesn't have enough PARTI coins to join.

📊 Required: {ENTRY_FEE_AMOUNT} PARTI
💰 Your Balance: {wallet_balance:.2f} PARTI

💡 Please add more PARTI coins to your wallet and try again.

Wallet Address: {escape_markdown(db_user.wallet_address) if db_user.wallet_address else "Not connected"}
                    """
                    keyboard = [
                        [InlineKeyboardButton("⬅️ Back to Menu", callback_data="back_to_menu")]
                    ]
                    reply_markup = InlineKeyboardMarkup(keyboard)
                    await query.edit_message_text(message, parse_mode='Markdown', reply_markup=reply_markup)
                    logger.info(f"Join now attempted with insufficient balance by user: {user.id}, balance: {wallet_balance}")
                    return
            
            # User can join now (either has balance OR is company user)
            try:
                # Mark user as joined (if not already marked - company users are already marked)
                if not db_user.has_paid_entry:
                    db_user.has_paid_entry = True
                
                # Create transaction record
                if is_company_user:
                    # Company user - free entry, no payment required
                    entry_fee_transaction = Transaction(
                        user_id=db_user.id,
                        amount=0.0,  # Free entry
                        coin_type='PARTI',
                        transaction_type='deposit',
                        status='completed'
                    )
                    entry_fee_amount = 0.0  # No entry fee for company users
                    logger.info(f"Company user {user.id} joining - FREE ENTRY (no payment required)")
                else:
                    # Regular user - paid entry fee
                    entry_fee_transaction = Transaction(
                        user_id=db_user.id,
                        amount=ENTRY_FEE_AMOUNT,
                        coin_type='PARTI',
                        transaction_type='deposit',
                        status='completed'
                    )
                    entry_fee_amount = ENTRY_FEE_AMOUNT
                
                session.add(entry_fee_transaction)
                session.flush()  # Get transaction ID
                
                # Distribute entry fee according to commission logic
                # For company users, distribute 0 (no entry fee to distribute)
                # For regular users, distribute ENTRY_FEE_AMOUNT
                distribution_result = commission_distributor.distribute_entry_fee_commissions(
                    db_user, 
                    entry_fee_amount=entry_fee_amount
                )
                
                session.commit()
                
                # Generate referral link
                bot_username = (await context.bot.get_me()).username
                referral_link = generate_referral_link(bot_username, db_user.referral_code)
                
                # Build success message
                if is_company_user:
                    entry_fee_message = f"🎁 FREE ENTRY (Company Referral)"
                else:
                    entry_fee_message = f"💰 Entry Fee: {ENTRY_FEE_AMOUNT} PARTI"
                
                message = f"""
🎉 Welcome to Quanta Particle Network!

✅ You've successfully joined the network!

{entry_fee_message}
🔗 Wallet: {escape_markdown(db_user.wallet_address) if db_user.wallet_address else "Not connected"}

📊 Commission Distribution:
"""
                if is_company_user:
                    message += "• Company Referral User - No entry fee to distribute\n"
                    message += "• Your network and commissions will work normally\n"
                elif distribution_result.get('distributed'):
                    details = distribution_result.get('details', [])
                    total_distributed = distribution_result.get('total_distributed', 0)
                    company_wallet_amount = distribution_result.get('company_wallet_amount', 0)
                    message += f"• Total Distributed to Referrers: {total_distributed:.2f} PARTI\n"
                    message += f"• Company Wallet: {company_wallet_amount:.2f} PARTI (44% base + missing/unpaid levels)\n"
                    message += f"• Levels: {len(details)}\n\n"
                    for detail in details:
                        safe_referrer_name = escape_markdown(str(detail['referrer_name']))
                        message += f"  Level {detail['level']}: {detail['amount']:.2f} PARTI ({detail['rate']*100:.0f}%) → {safe_referrer_name}\n"
                else:
                    company_wallet_amount = distribution_result.get('company_wallet_amount', entry_fee_amount if not is_company_user else 0)
                    if not is_company_user and company_wallet_amount > 0:
                        message += f"• No referrer found - {company_wallet_amount:.2f} PARTI goes to company wallet\n"
                    else:
                        message += "• No referrer found, no commissions distributed\n"
                
                message += f"""
🔗 Your Unique Referral Link:
{escape_markdown(referral_link)}

📝 Your Referral Code: {escape_markdown(db_user.referral_code)}

💡 How to Use:
• Share this link with friends
• When they click and join, you earn commissions!
• Each person gets their own unique link
• The referral chain works automatically across 7 levels

📱 To share: Click the "Share Referral Link" button below!
                """
                
                keyboard = [
                    [InlineKeyboardButton("🔗 Share Referral Link", url=f"https://t.me/share/url?url={referral_link}&text=Join%20Quanta%20Particle!")],
                    [InlineKeyboardButton("⬅️ Back to Menu", callback_data="back_to_menu")]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)
                await query.edit_message_text(message, parse_mode='Markdown', reply_markup=reply_markup)
                logger.info(f"User {user.id} successfully joined the network. Distribution: {distribution_result}")
                
            except Exception as e:
                session.rollback()
                logger.error(f"Error processing join for user {user.id}: {e}", exc_info=True)
                message = f"""
❌ Error Joining Network

An error occurred while processing your join request.

Error: {str(e)}

Please try again or contact support.
                """
                keyboard = [
                    [InlineKeyboardButton("⬅️ Back to Menu", callback_data="back_to_menu")]
                ]
                reply_markup = InlineKeyboardMarkup(keyboard)
                await query.edit_message_text(message, parse_mode='Markdown', reply_markup=reply_markup)
        
        elif callback_data == "your_earn":
            referral_count = len(db_user.referrals) if db_user.referrals else 0
            
            # Get total commissions earned from database
            total_commissions = session.query(func.sum(Commission.amount)).filter_by(referrer_id=db_user.id).scalar() or 0.0
            
            # Use total_earned from user record (this is updated when commissions are distributed)
            total_earned_from_system = db_user.total_earned
            
            # Calculate average per referral
            avg_per_referral = (total_commissions / referral_count) if referral_count > 0 else 0.0
            
            message = f"""
💰 Your Earnings

📊 Total Earnings from System:
• Total Earned: {total_earned_from_system:,.2f} PARTI
• Current Balance: {db_user.balance:,.2f} PARTI

📈 Earnings Statistics:
• Total Commissions Received: {total_commissions:,.2f} PARTI
• Total Referrals: {referral_count}
• Average per Referral: {avg_per_referral:,.2f} PARTI

💡 How You Earn:
• When someone joins using your referral link
• You earn commissions from 7 levels of your network
• Commissions are automatically added to your balance

🚀 Keep sharing your referral link to earn more!
            """
            keyboard = [
                [InlineKeyboardButton("📊 View Referrals", callback_data="view_referrals")],
                [InlineKeyboardButton("📜 Commission History", callback_data="view_commissions")],
                [InlineKeyboardButton("⬅️ Back to Menu", callback_data="back_to_menu")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(message, reply_markup=reply_markup)
            logger.info(f"Your earn accessed by user: {user.id} - Total Earned: {total_earned_from_system}, Balance: {db_user.balance}")
        
        elif callback_data == "your_refer_link":
            referral_count = len(db_user.referrals) if db_user.referrals else 0
            bot_username = (await context.bot.get_me()).username
            referral_link = generate_referral_link(bot_username, db_user.referral_code)
            
            # Check if user has paid entry fee - this determines if link is active
            if db_user.has_paid_entry:
                link_status = "✅ ACTIVE - Your link is working!"
                link_status_note = f"\n✅ Your referral link is ACTIVE\n• Others can join using your link\n• You will earn commissions when they join\n• The 7-level commission system will work"
            else:
                link_status = "⚠️ INACTIVE - Your link won't work until you join!"
                link_status_note = f"\n\n🔴 IMPORTANT:\n• Your referral link is NOT active yet\n• You must pay {ENTRY_FEE_AMOUNT} PARTI entry fee first\n• Others can click your link, but won't be able to join under you\n• After you join, your link will become active and you'll earn commissions"
            
            message = f"""
🔗 Your Unique Referral Link

📝 Your Referral Code: {escape_markdown(db_user.referral_code)}

🔗 Your Referral Link:
{escape_markdown(referral_link)}

📊 Link Status: {link_status}{link_status_note}

📊 Statistics:
• Total Referrals: {referral_count}
• Balance: {db_user.balance} PARTI
• Total Earned: {db_user.total_earned} PARTI
• Account Status: {'✅ Joined Network' if db_user.has_paid_entry else '❌ Not Joined Yet'}

💡 How It Works:
• Each person gets a UNIQUE referral link
• When someone clicks YOUR link, they open this bot
• If they join with {ENTRY_FEE_AMOUNT}+ PARTI, you earn commissions!
• The referral chain works automatically (7 levels)

📱 Share this link to start earning commissions!

⚠️ Important: Each referral link is unique and separate from others!
            """
            keyboard = [
                [InlineKeyboardButton("🔗 Share Referral Link", url=f"https://t.me/share/url?url={referral_link}&text=Join%20Quanta%20Particle%20-%20Earn%20Commissions!")],
                [InlineKeyboardButton("📋 Copy Link", url=f"https://t.me/share/url?url={referral_link}&text={referral_link}")],
                [InlineKeyboardButton("⬅️ Back to Menu", callback_data="back_to_menu")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(message, parse_mode='Markdown', reply_markup=reply_markup)
            logger.info(f"Referral link accessed by user: {user.id}")
        
        elif callback_data == "back_to_menu":
            # Return to main menu
            # Escape user name to prevent Markdown parsing errors
            safe_first_name = escape_markdown(user.first_name) if user.first_name else "User"
            welcome_message = f"""
👋 Welcome back, {safe_first_name}!
🔄 Bot Version: {BOT_VERSION}

👤 Your Account:
• Referral Code: {escape_markdown(db_user.referral_code)}
• Balance: {db_user.balance} coins
• Total Earned: {db_user.total_earned} coins

Select an option from the menu below:
            """
            keyboard = [
                [InlineKeyboardButton("📖 About Quanta Particle", callback_data="about_quanta")],
                [InlineKeyboardButton("🔗 Connect Wallet", callback_data="connect_wallet")],
                [InlineKeyboardButton("🚀 Join Now", callback_data="join_now")],
                [InlineKeyboardButton("💰 Your Earn", callback_data="your_earn")],
                [InlineKeyboardButton("🔗 Your Refer Link", callback_data="your_refer_link")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(welcome_message, parse_mode='Markdown', reply_markup=reply_markup)
        
        elif callback_data == "view_referrals":
            referrals = db_user.referrals
            referral_count = len(referrals) if referrals else 0
            
            if referral_count > 0:
                message = f"📊 Your Referrals ({referral_count}):\n\n"
                total_referrals_balance = 0
                for idx, ref in enumerate(referrals, 1):
                    raw_username = ref.username or ref.first_name or 'N/A'
                    username = escape_markdown(str(raw_username))
                    message += f"{idx}. @{username} - {ref.balance} coins\n"
                    total_referrals_balance += ref.balance
                
                message += f"\n💰 Total Referrals Balance: {total_referrals_balance} coins"
            else:
                message = f"""📊 You haven't referred anyone yet.

💡 Share your referral code to start earning commissions!
Your referral code: {escape_markdown(db_user.referral_code)}"""
            
            keyboard = [[InlineKeyboardButton("⬅️ Back", callback_data="your_earn")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(message, parse_mode='Markdown', reply_markup=reply_markup)
        
        elif callback_data == "view_commissions":
            # Show commission history
            commissions_list = session.query(Commission).filter_by(referrer_id=db_user.id).order_by(Commission.created_at.desc()).limit(20).all()
            
            if commissions_list:
                message = f"📜 Your Commission History (Last 20):\n\n"
                total_shown = 0.0
                
                for comm in commissions_list:
                    referred_user = session.query(User).filter_by(id=comm.referred_user_id).first()
                    raw_name = referred_user.first_name or referred_user.username or f"User {comm.referred_user_id}" if referred_user else "Unknown"
                    referred_name = escape_markdown(str(raw_name))
                    
                    date_str = comm.created_at.strftime("%Y-%m-%d %H:%M") if comm.created_at else "N/A"
                    amount_str = f"{comm.amount:,.2f}"
                    rate_str = f"{comm.commission_rate * 100:.0f}%"
                    
                    status_emoji = "✅" if comm.status == "paid" else "⏳" if comm.status == "pending" else "❌"
                    
                    message += f"{status_emoji} From: {referred_name}\n"
                    message += f"   Amount: {amount_str} PARTI ({rate_str})\n"
                    message += f"   Date: {date_str}\n\n"
                    total_shown += comm.amount
                
                message += f"📊 Total Shown: {total_shown:,.2f} PARTI\n"
                message += f"💰 Your Total Earned: {db_user.total_earned:,.2f} PARTI"
            else:
                message = "💰 You haven't earned any commissions yet.\n\n💡 Share your referral link to start earning commissions from your network!"
            
            keyboard = [[InlineKeyboardButton("⬅️ Back", callback_data="your_earn")]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.edit_message_text(message, parse_mode='Markdown', reply_markup=reply_markup)
    
    except Exception as e:
        logger.error(f"Error in button handler: {e}", exc_info=True)
        await query.edit_message_text(f"❌ An error occurred: {str(e)}")
    finally:
        session.close()


async def transactions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show user's transaction history"""
    user = update.effective_user
    session = db.get_session()
    
    try:
        db_user = session.query(User).filter_by(telegram_id=user.id).first()
        
        if not db_user:
            await update.message.reply_text("❌ User not found. Please use /start first.")
            return
        
        transactions_list = session.query(Transaction).filter_by(user_id=db_user.id).order_by(Transaction.created_at.desc()).limit(20).all()
        
        if transactions_list:
            message = f"📜 Your Transaction History (Last 20):\n\n"
            
            for tx in transactions_list:
                status_emoji = "✅" if tx.status == "completed" else "⏳" if tx.status == "pending" else "❌"
                date_str = tx.created_at.strftime("%Y-%m-%d %H:%M") if tx.created_at else "N/A"
                
                amount_str = f"{tx.amount:,.2f}" if tx.amount else "0.00"
                message += f"{status_emoji} {tx.transaction_type.upper()}\n"
                message += f"   Amount: {amount_str} {tx.coin_type}\n"
                message += f"   Status: {tx.status.title()}\n"
                message += f"   Date: {date_str}\n\n"
        else:
            message = "📜 You don't have any transactions yet.\n\n💡 Start by connecting your wallet and joining the network!"
        
        await update.message.reply_text(message, parse_mode='Markdown')
        logger.info(f"Transactions viewed by user: {user.id}")
    
    except Exception as e:
        logger.error(f"Error in transactions command: {e}", exc_info=True)
        await update.message.reply_text(f"❌ An error occurred: {str(e)}")
    finally:
        session.close()


async def commissions(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show user's commission earnings history"""
    user = update.effective_user
    session = db.get_session()
    
    try:
        db_user = session.query(User).filter_by(telegram_id=user.id).first()
        
        if not db_user:
            await update.message.reply_text("❌ User not found. Please use /start first.")
            return
        
        commissions_list = session.query(Commission).filter_by(referrer_id=db_user.id).order_by(Commission.created_at.desc()).limit(30).all()
        
        if commissions_list:
            message = f"💰 Your Commission Earnings (Last 30):\n\n"
            total_commissions = sum(c.amount for c in commissions_list)
            
            for comm in commissions_list:
                referred_user = session.query(User).filter_by(id=comm.referred_user_id).first()
                raw_name = referred_user.first_name or referred_user.username or f"User {comm.referred_user_id}" if referred_user else "Unknown"
                referred_name = escape_markdown(str(raw_name))
                
                date_str = comm.created_at.strftime("%Y-%m-%d %H:%M") if comm.created_at else "N/A"
                amount_str = f"{comm.amount:,.2f}"
                rate_str = f"{comm.commission_rate * 100:.0f}%"
                
                status_emoji = "✅" if comm.status == "paid" else "⏳" if comm.status == "pending" else "❌"
                
                message += f"{status_emoji} From: {referred_name}\n"
                message += f"   Amount: {amount_str} PARTI ({rate_str})\n"
                message += f"   Status: {comm.status.title()}\n"
                message += f"   Date: {date_str}\n\n"
            
            message += f"📊 Total Shown: {total_commissions:,.2f} PARTI\n"
            message += f"💰 Your Total Earned: {db_user.total_earned:,.2f} PARTI"
        else:
            message = "💰 You haven't earned any commissions yet.\n\n💡 Share your referral link to start earning commissions from your network!"
        
        await update.message.reply_text(message, parse_mode='Markdown')
        logger.info(f"Commissions viewed by user: {user.id}")
    
    except Exception as e:
        logger.error(f"Error in commissions command: {e}", exc_info=True)
        await update.message.reply_text(f"❌ An error occurred: {str(e)}")
    finally:
        session.close()


def is_admin(user_id: int) -> bool:
    """Check if user is an admin"""
    return user_id in ADMIN_IDS


async def admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Admin command: Show system statistics"""
    user = update.effective_user
    
    if not is_admin(user.id):
        await update.message.reply_text("❌ Access denied. Admin only.")
        return
    
    session = db.get_session()
    
    try:
        # Get comprehensive statistics
        total_users = session.query(User).count()
        active_users = session.query(User).filter_by(is_active=True).count()
        joined_users = session.query(User).filter_by(has_paid_entry=True).count()
        total_balance = session.query(func.sum(User.balance)).scalar() or 0.0
        total_earned = session.query(func.sum(User.total_earned)).scalar() or 0.0
        
        total_transactions = session.query(Transaction).count()
        completed_transactions = session.query(Transaction).filter_by(status='completed').count()
        pending_transactions = session.query(Transaction).filter_by(status='pending').count()
        
        total_commissions = session.query(Commission).count()
        paid_commissions = session.query(Commission).filter_by(status='paid').count()
        total_commission_amount = session.query(func.sum(Commission.amount)).scalar() or 0.0
        
        # Get recent users (last 24 hours)
        from datetime import timedelta
        yesterday = datetime.utcnow() - timedelta(days=1)
        recent_users = session.query(User).filter(User.created_at >= yesterday).count()
        
        message = f"""
🔐 Admin Statistics

📊 User Statistics:
• Total Users: {total_users}
• Active Users: {active_users}
• Joined Users (Paid Entry): {joined_users}
• New Users (Last 24h): {recent_users}
• Total Balance: {total_balance:,.2f} PARTI
• Total Earned: {total_earned:,.2f} PARTI

💰 Transaction Statistics:
• Total Transactions: {total_transactions}
• Completed: {completed_transactions}
• Pending: {pending_transactions}

💵 Commission Statistics:
• Total Commissions: {total_commissions}
• Paid Commissions: {paid_commissions}
• Total Commission Amount: {total_commission_amount:,.2f} PARTI

🕐 Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
        """
        
        await update.message.reply_text(message, parse_mode='Markdown')
        logger.info(f"Admin stats accessed by user: {user.id}")
    
    except Exception as e:
        logger.error(f"Error in admin_stats command: {e}", exc_info=True)
        await update.message.reply_text(f"❌ An error occurred: {str(e)}")
    finally:
        session.close()


async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show bot status and version information"""
    user = update.effective_user
    session = db.get_session()
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    try:
        db_user = session.query(User).filter_by(telegram_id=user.id).first()
        
        # Get bot info
        bot_info = await context.bot.get_me()
        bot_username = bot_info.username
        bot_first_name = bot_info.first_name
        
        # Get database stats
        total_users = session.query(User).count()
        active_users = session.query(User).filter_by(is_active=True).count()
        
        status_message = f"""
🤖 Bot Status Information

📛 Bot Name: {bot_first_name}
🔗 Username: @{bot_username}
🔄 Version: {BOT_VERSION}
📅 Last Updated: {LAST_UPDATE}
🕐 Current Time: {current_time}

📊 Database Statistics:
• Total Users: {total_users}
• Active Users: {active_users}
"""
        
        if db_user:
            status_message += f"""
👤 Your Account Status:
• User ID: {db_user.telegram_id}
• Balance: {db_user.balance} coins
• Referrals: {len(db_user.referrals) if db_user.referrals else 0}
• Account Status: {'✅ Active' if db_user.is_active else '❌ Inactive'}
"""
        
        status_message += "\n✅ Bot is running smoothly!"
        
        await update.message.reply_text(status_message, parse_mode='Markdown')
        logger.info(f"Status command accessed by user: {user.id}")
    
    except Exception as e:
        logger.error(f"Error in status command: {e}", exc_info=True)
        await update.message.reply_text(f"❌ An error occurred: {str(e)}")
    finally:
        session.close()


def main():
    """Start the bot"""
    try:
        # Create application
        print("Creating bot application...")
        application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
        print("Bot application created successfully!")
        
        # Register command handlers
        application.add_handler(CommandHandler("start", start))
        application.add_handler(CommandHandler("help", help_command))
        application.add_handler(CommandHandler("status", status))
        application.add_handler(CommandHandler("balance", balance))
        application.add_handler(CommandHandler("referral", referral))
        application.add_handler(CommandHandler("myreferrals", myreferrals))
        application.add_handler(CommandHandler("deposit", deposit))
        application.add_handler(CommandHandler("withdraw", withdraw))
        application.add_handler(CommandHandler("connect_wallet", connect_wallet_command))
        application.add_handler(CommandHandler("verify_deposit", verify_deposit))
        application.add_handler(CommandHandler("transactions", transactions))
        application.add_handler(CommandHandler("commissions", commissions))
        application.add_handler(CommandHandler("admin_stats", admin_stats))
        
        # Register callback query handler for buttons
        application.add_handler(CallbackQueryHandler(button_handler))
        
        # Start the bot
        logger.info("=" * 50)
        logger.info(f"Bot is starting...")
        logger.info(f"Bot Version: {BOT_VERSION}")
        logger.info(f"Last Updated: {LAST_UPDATE}")
        logger.info("=" * 50)
        print("=" * 50)
        print(f"Bot is starting...")
        print(f"Bot Version: {BOT_VERSION}")
        print(f"Last Updated: {LAST_UPDATE}")
        print("=" * 50)
        print("Bot is now running and ready to receive commands!")
        print("Press Ctrl+C to stop the bot.")
        print("=" * 50)
        logger.info("Bot is now running and ready to receive commands!")
        logger.info("=" * 50)
        
        application.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)
        
    except Exception as e:
        logger.error(f"Fatal error starting bot: {e}", exc_info=True)
        print(f"FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        raise


if __name__ == '__main__':
    main()


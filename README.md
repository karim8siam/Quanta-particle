# Quanta Particle Telegram Bot

A comprehensive Telegram bot for the Quanta Particle network with referral system, commission tracking, wallet integration, and multi-level commission distribution.

## Features

- 🤖 **Telegram Bot Integration** - Full Telegram bot functionality with interactive buttons
- 🔗 **Referral System** - Unique referral links for each user with automatic tracking
- 💰 **Wallet Integration** - Connect wallet addresses and verify balances (blockchain integration ready)
- 📊 **Commission Tracking** - 7-level commission distribution (20%, 15%, 10%, 5%, 3%, 2%, 1%)
- 💵 **Transaction Management** - Complete transaction history and commission earnings tracking
- 📈 **Statistics & Analytics** - View referrals, earnings, and transaction history
- 🔐 **Admin Panel** - Admin commands for system management and statistics
- ✅ **Input Validation** - Wallet address and amount validation
- 💾 **Database** - SQLite database for user management, transactions, and commissions

## Installation

1. **Clone the repository:**
```bash
git clone https://github.com/karim8siam/Quanta-particle.git
cd Quanta-particle
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Create a `.env` file in the root directory:**
```env
Bot_Token=your_telegram_bot_token_here
ADMIN_IDS=123456789,987654321
COMPANY_WALLET_ADDRESS=0xYourCompanyWalletAddress
MIN_WITHDRAWAL_AMOUNT=10.0
ENTRY_FEE_AMOUNT=100.0
```

   To get your bot token:
   - Open Telegram and search for [@BotFather](https://t.me/botfather)
   - Send `/newbot` and follow the instructions
   - Copy the token and paste it in your `.env` file

4. **Run the bot:**
```bash
python bot.py
```

## Project Structure

```
├── bot.py                  # Main bot file with all handlers
├── config.py               # Configuration and environment variables
├── database.py             # Database models and setup
├── commission_logic.py     # Commission distribution logic (7 levels)
├── wallet_system.py        # Wallet operations and balance checking
├── utils.py                # Utility functions (validation, formatting)
├── requirements.txt        # Python dependencies
├── README.md               # This file
└── .env                    # Environment variables (create this)
```

## Bot Commands

### User Commands

- `/start` - Start the bot and get your referral code (with interactive buttons)
- `/help` - Show available commands
- `/status` - Check bot status and version information
- `/balance` - Check your account balance
- `/referral` - Get your referral code and statistics
- `/myreferrals` - View your referral network
- `/transactions` - View your transaction history (last 20)
- `/commissions` - View your commission earnings history (last 30)
- `/connect_wallet <address>` - Connect your wallet address
- `/deposit` - Get deposit instructions and address
- `/withdraw <amount> <address>` - Withdraw PARTI coins to external wallet

### Admin Commands

- `/admin_stats` - View comprehensive system statistics (admin only)

## Interactive Buttons

When users click `/start`, they get access to:
- 📖 About Quanta Particle
- 🔗 Connect Wallet
- 🚀 Join Now
- 💰 Your Earn
- 🔗 Your Refer Link

## Referral System

### How It Works

1. Each user gets a **unique referral code** (8 characters)
2. Each user gets a **unique referral link**: `https://t.me/{bot_username}?start={referral_code}`
3. When someone clicks your referral link:
   - It opens the Telegram bot
   - The bot automatically tracks who referred them
   - If they join with 100+ PARTI, commissions are distributed across 7 levels

### Commission Structure (7 Levels)

- **Level 1 (Direct Referrer)**: 20% commission
- **Level 2**: 15% commission
- **Level 3**: 10% commission
- **Level 4**: 5% commission
- **Level 5**: 3% commission
- **Level 6**: 2% commission
- **Level 7**: 1% commission

**Example**: When a new user joins with 100 PARTI:
- Level 1 receives: 20 PARTI (20%)
- Level 2 receives: 15 PARTI (15%)
- Level 3 receives: 10 PARTI (10%)
- And so on...

## Join Process

1. User connects their wallet using `/connect_wallet <address>`
2. User clicks "🚀 Join Now" button
3. System checks if wallet has 100+ PARTI coins
4. If sufficient:
   - User is marked as joined
   - 100 PARTI is distributed across referral chain (7 levels)
   - User receives their unique referral link
5. User can start sharing their referral link to earn commissions

## Database Schema

### Users
- `id` - Primary key
- `telegram_id` - Unique Telegram user ID
- `username` - Telegram username
- `first_name` - User's first name
- `referral_code` - Unique 8-character referral code
- `referred_by` - ID of user who referred them
- `balance` - Current PARTI balance
- `total_earned` - Total commissions earned
- `wallet_address` - Connected wallet address
- `has_paid_entry` - Whether user has joined the network
- `is_active` - Account status
- `created_at` - Account creation timestamp

### Transactions
- `id` - Primary key
- `user_id` - User who made the transaction
- `amount` - Transaction amount
- `coin_type` - Type of coin (PARTI)
- `transaction_type` - Type: deposit, withdrawal, commission
- `status` - Status: pending, completed, failed
- `created_at` - Transaction timestamp

### Commissions
- `id` - Primary key
- `referrer_id` - User who earned the commission
- `referred_user_id` - User who triggered the commission
- `transaction_id` - Related transaction
- `amount` - Commission amount
- `commission_rate` - Commission rate (percentage)
- `status` - Status: pending, paid, failed
- `created_at` - Commission timestamp

## Configuration

Edit `.env` file to configure:

- `Bot_Token` - Telegram bot token (required)
- `ADMIN_IDS` - Comma-separated list of Telegram user IDs for admin access
- `COMPANY_WALLET_ADDRESS` - Company wallet address for deposits
- `MIN_WITHDRAWAL_AMOUNT` - Minimum withdrawal amount (default: 10.0)
- `ENTRY_FEE_AMOUNT` - Entry fee to join network (default: 100.0)

## Requirements

- Python 3.7+
- python-telegram-bot==20.7
- python-dotenv==1.0.0
- sqlalchemy==2.0.23

## Blockchain Integration

The wallet balance checking functionality (`wallet_system.py`) currently uses placeholder functions. To enable actual blockchain integration, implement the `check_wallet_balance()` function in `wallet_system.py` using:

- Web3.py with BSC RPC endpoint
- Particle Network API
- BSCScan API
- Other blockchain explorer APIs

Example implementation structure is included in the code comments.

## Security Features

- Input validation for wallet addresses (Ethereum/BSC format)
- Amount validation (minimums, maximums, precision)
- Admin-only commands protection
- Transaction status tracking
- Error handling and logging

## Logging

The bot logs all important events to:
- Console output
- Error logs (if configured)

Log levels: INFO, WARNING, ERROR

## Support

If you encounter any issues, please check:

1. Your `.env` file has the correct bot token
2. All dependencies are installed (`pip install -r requirements.txt`)
3. Python version is 3.7 or higher
4. Database file has write permissions
5. Internet connection is available

For more help, contact the development team.

## License

This project is part of the Quanta Particle network.

## Contributing

Feel free to submit issues and enhancement requests!

## Version History

- **v1.1.0** - Complete referral system, wallet integration, commission distribution, transaction history, admin commands

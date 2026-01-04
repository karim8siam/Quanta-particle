"""
Database Testing Script
Check database contents and verify records
"""
import sys
import io
from database import Database, User, Transaction, Commission
from sqlalchemy import func
from datetime import datetime

# Fix encoding for Windows console
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

def test_database():
    """Test database connection and display contents"""
    db = Database()
    session = db.get_session()
    
    try:
        print("=" * 60)
        print("DATABASE TEST - Quanta Particle Bot")
        print("=" * 60)
        print()
        
        # Count users
        user_count = session.query(User).count()
        print(f"📊 Total Users: {user_count}")
        print()
        
        # List all users
        users = session.query(User).order_by(User.id).all()
        if users:
            print("👥 USERS:")
            print("-" * 60)
            for user in users:
                print(f"ID: {user.id}")
                print(f"  Telegram ID: {user.telegram_id}")
                print(f"  Username: {user.username or 'N/A'}")
                print(f"  Name: {user.first_name or 'N/A'}")
                print(f"  Referral Code: {user.referral_code}")
                print(f"  Referred By: {user.referred_by or 'None'}")
                print(f"  Balance: {user.balance} PARTI")
                print(f"  Total Earned: {user.total_earned} PARTI")
                print(f"  Has Paid Entry: {user.has_paid_entry}")
                print(f"  Wallet: {user.wallet_address or 'Not connected'}")
                print(f"  Created: {user.created_at}")
                print()
        else:
            print("No users found in database.")
        print()
        
        # Count transactions
        transaction_count = session.query(Transaction).count()
        print(f"📊 Total Transactions: {transaction_count}")
        print()
        
        # List recent transactions
        transactions = session.query(Transaction).order_by(Transaction.created_at.desc()).limit(10).all()
        if transactions:
            print("💰 RECENT TRANSACTIONS:")
            print("-" * 60)
            for tx in transactions:
                user = session.query(User).filter_by(id=tx.user_id).first()
                user_info = f"{user.first_name or user.username or 'User'}" if user else f"User ID {tx.user_id}"
                print(f"ID: {tx.id}")
                print(f"  User: {user_info} (ID: {tx.user_id})")
                print(f"  Amount: {tx.amount} {tx.coin_type}")
                print(f"  Type: {tx.transaction_type}")
                print(f"  Status: {tx.status}")
                print(f"  Created: {tx.created_at}")
                print()
        else:
            print("No transactions found in database.")
        print()
        
        # Count commissions
        commission_count = session.query(Commission).count()
        print(f"📊 Total Commissions: {commission_count}")
        print()
        
        # Calculate total commissions distributed
        total_commissions = session.query(func.sum(Commission.amount)).scalar() or 0.0
        print(f"💰 Total Commissions Distributed: {total_commissions:.2f} PARTI")
        print()
        
        # List recent commissions
        commissions = session.query(Commission).order_by(Commission.created_at.desc()).limit(10).all()
        if commissions:
            print("💸 RECENT COMMISSIONS:")
            print("-" * 60)
            for comm in commissions:
                referrer = session.query(User).filter_by(id=comm.referrer_id).first()
                referred = session.query(User).filter_by(id=comm.referred_user_id).first()
                referrer_name = referrer.first_name or referrer.username or f"User {comm.referrer_id}" if referrer else f"User {comm.referrer_id}"
                referred_name = referred.first_name or referred.username or f"User {comm.referred_user_id}" if referred else f"User {comm.referred_user_id}"
                print(f"ID: {comm.id}")
                print(f"  Referrer: {referrer_name} (ID: {comm.referrer_id})")
                print(f"  Referred: {referred_name} (ID: {comm.referred_user_id})")
                print(f"  Amount: {comm.amount:.2f} PARTI ({comm.commission_rate*100:.0f}%)")
                print(f"  Status: {comm.status}")
                print(f"  Created: {comm.created_at}")
                print()
        else:
            print("No commissions found in database.")
        print()
        
        # Check referral chains
        print("🔗 REFERRAL CHAINS:")
        print("-" * 60)
        users_with_referrals = session.query(User).filter(User.referred_by.isnot(None)).all()
        if users_with_referrals:
            for user in users_with_referrals:
                referrer = session.query(User).filter_by(id=user.referred_by).first()
                referrer_name = referrer.first_name or referrer.username or f"User {user.referred_by}" if referrer else f"User {user.referred_by}"
                user_name = user.first_name or user.username or f"User {user.id}"
                print(f"{user_name} (ID: {user.id}) ← referred by ← {referrer_name} (ID: {user.referred_by})")
        else:
            print("No referral chains found.")
        print()
        
        # Summary statistics
        print("=" * 60)
        print("SUMMARY STATISTICS:")
        print("-" * 60)
        total_balance = session.query(func.sum(User.balance)).scalar() or 0.0
        total_earned = session.query(func.sum(User.total_earned)).scalar() or 0.0
        paid_users = session.query(User).filter_by(has_paid_entry=True).count()
        unpaid_users = session.query(User).filter_by(has_paid_entry=False).count()
        
        print(f"Total Users: {user_count}")
        print(f"  - Paid Entry: {paid_users}")
        print(f"  - Unpaid Entry: {unpaid_users}")
        print(f"Total Balance in System: {total_balance:.2f} PARTI")
        print(f"Total Earned in System: {total_earned:.2f} PARTI")
        print(f"Total Commissions Distributed: {total_commissions:.2f} PARTI")
        print(f"Total Transactions: {transaction_count}")
        print()
        
        print("=" * 60)
        print("✅ Database test completed!")
        print("=" * 60)
        
    except Exception as e:
        print(f"❌ Error testing database: {e}")
        import traceback
        traceback.print_exc()
    finally:
        session.close()

if __name__ == "__main__":
    test_database()


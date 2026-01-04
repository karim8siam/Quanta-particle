"""
Commission distribution logic for Quanta Particle network
Implements 7-level commission structure
"""
import logging
from database import User, Transaction, Commission

logger = logging.getLogger(__name__)


class CommissionDistributor:
    """Handle commission distribution across referral network"""
    
    # Commission rates for 7 levels
    COMMISSION_RATES = [
        0.20,  # Level 1: 20%
        0.15,  # Level 2: 15%
        0.10,  # Level 3: 10%
        0.05,  # Level 4: 5%
        0.03,  # Level 5: 3%
        0.02,  # Level 6: 2%
        0.01,  # Level 7: 1%
    ]
    
    def __init__(self, db):
        self.db = db
    
    def get_referral_chain(self, user, max_levels=7):
        """
        Get the referral chain (upline) for a user
        Returns list of users from direct referrer to 7th level
        """
        chain = []
        current_user = user
        session = self.db.get_session()
        
        for level in range(max_levels):
            if current_user.referred_by is None:
                break
            
            referrer = session.query(User).filter_by(id=current_user.referred_by).first()
            if referrer is None:
                break
            
            chain.append(referrer)
            current_user = referrer
        
        return chain
    
    def distribute_entry_fee_commissions(self, new_user, entry_fee_amount=100.0):
        """
        Distribute entry fee commissions among the referral chain
        entry_fee_amount: Amount to distribute (default 100.0 PARTI)
        Returns dict with distribution details
        """
        try:
            session = self.db.get_session()
            
            # Get referral chain
            referral_chain = self.get_referral_chain(new_user, max_levels=7)
            
            if not referral_chain:
                logger.info(f"No referral chain for user {new_user.id}, no commissions to distribute")
                return {
                    'success': True,
                    'distributed': False,
                    'message': 'No referrer found, no commissions distributed'
                }
            
            # Get the transaction for this entry fee (should be created before calling this)
            # For now, we'll create it here if needed
            transaction = session.query(Transaction).filter_by(
                user_id=new_user.id,
                transaction_type='deposit',
                amount=entry_fee_amount
            ).order_by(Transaction.created_at.desc()).first()
            
            if not transaction:
                # Create transaction record for entry fee
                transaction = Transaction(
                    user_id=new_user.id,
                    amount=entry_fee_amount,
                    coin_type='PARTI',
                    transaction_type='deposit',
                    status='completed'
                )
                session.add(transaction)
                session.flush()  # Get transaction ID
            
            total_distributed = 0.0
            distribution_details = []
            
            # Distribute commissions to each level
            # IMPORTANT: Only distribute to referrers who have paid entry fee
            for level, referrer in enumerate(referral_chain, start=1):
                if level > len(self.COMMISSION_RATES):
                    break
                
                # Skip referrers who haven't paid entry fee
                if not referrer.has_paid_entry:
                    logger.warning(f"Skipping commission for level {level} referrer {referrer.id} - they haven't paid entry fee")
                    continue
                
                commission_rate = self.COMMISSION_RATES[level - 1]
                commission_amount = entry_fee_amount * commission_rate
                
                # Create commission record
                commission = Commission(
                    referrer_id=referrer.id,
                    referred_user_id=new_user.id,
                    transaction_id=transaction.id,
                    amount=commission_amount,
                    commission_rate=commission_rate,
                    status='paid'
                )
                session.add(commission)
                
                # Add to referrer's balance and total earned
                referrer.balance += commission_amount
                referrer.total_earned += commission_amount
                
                total_distributed += commission_amount
                # Escape special characters in referrer name for safe display
                raw_name = referrer.first_name or referrer.username or f"User {referrer.id}"
                # Simple escape for common special chars (will be escaped in bot.py if needed)
                referrer_name = raw_name.replace('_', '\\_').replace('*', '\\*').replace('[', '\\[').replace(']', '\\]')
                
                distribution_details.append({
                    'level': level,
                    'referrer_id': referrer.id,
                    'referrer_name': referrer_name,
                    'amount': commission_amount,
                    'rate': commission_rate
                })
                
                logger.info(f"Distributed {commission_amount} PARTI to level {level} referrer {referrer.id}")
            
            # Calculate remaining amount (44% + missing levels) that goes to company wallet
            # Total possible distribution: 56% (if all 7 levels exist and are paid)
            total_possible_distribution = entry_fee_amount * sum(self.COMMISSION_RATES)
            company_wallet_amount = entry_fee_amount - total_distributed
            
            if company_wallet_amount > 0:
                logger.info(f"Remaining {company_wallet_amount:.2f} PARTI ({company_wallet_amount/entry_fee_amount*100:.1f}%) goes to company wallet (44% base + missing/unpaid levels)")
            
            session.commit()
            
            return {
                'success': True,
                'distributed': True,
                'total_distributed': total_distributed,
                'company_wallet_amount': company_wallet_amount,
                'details': distribution_details,
                'message': f'Successfully distributed {total_distributed} PARTI across {len(distribution_details)} levels. Company wallet: {company_wallet_amount:.2f} PARTI'
            }
            
        except Exception as e:
            logger.error(f"Error distributing commissions: {e}", exc_info=True)
            session.rollback()
            return {
                'success': False,
                'distributed': False,
                'message': f'Failed to distribute commissions: {str(e)}'
            }
    
    def distribute_commission(self, user, amount, transaction_id):
        """
        General commission distribution function
        Can be used for any transaction type
        """
        return self.distribute_entry_fee_commissions(user, amount)


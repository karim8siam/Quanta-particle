"""
Database models and configuration for Quanta Particle Telegram Bot
Updated for SQLAlchemy 2.0 compatibility
"""
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import DeclarativeBase, sessionmaker, relationship
from datetime import datetime

# Use SQLAlchemy 2.0 style Base class
class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(Integer, unique=True, nullable=False)
    username = Column(String, nullable=True)
    first_name = Column(String, nullable=True)
    referral_code = Column(String, unique=True, nullable=False)
    referred_by = Column(Integer, ForeignKey('users.id'), nullable=True)
    balance = Column(Float, default=0.0)
    total_earned = Column(Float, default=0.0)
    wallet_address = Column(String, nullable=True)
    has_paid_entry = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    referrals = relationship("User", backref="referrer", remote_side=[id])
    transactions = relationship("Transaction", back_populates="user")


class Transaction(Base):
    __tablename__ = 'transactions'
    
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    amount = Column(Float, nullable=False)
    coin_type = Column(String, nullable=False)
    transaction_type = Column(String, nullable=False)  # 'deposit', 'withdrawal', 'commission'
    status = Column(String, default='pending')  # 'pending', 'completed', 'failed'
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    user = relationship("User", back_populates="transactions")


class Commission(Base):
    __tablename__ = 'commissions'
    
    id = Column(Integer, primary_key=True)
    referrer_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    referred_user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    transaction_id = Column(Integer, ForeignKey('transactions.id'), nullable=False)
    amount = Column(Float, nullable=False)
    commission_rate = Column(Float, nullable=False)
    status = Column(String, default='pending')  # 'pending', 'paid', 'failed'
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships - specify foreign_keys to avoid ambiguity
    referrer = relationship("User", back_populates="commissions", foreign_keys=[referrer_id])


# Configure the User.commissions relationship after Commission is defined
# This is necessary because Commission has two foreign keys to users.id
User.commissions = relationship(
    "Commission", 
    back_populates="referrer", 
    foreign_keys=[Commission.referrer_id]
)


class Database:
    """Database connection and session management"""
    
    def __init__(self, db_path='bot_database.db'):
        # Use SQLAlchemy 2.0 style engine with better connection handling
        self.engine = create_engine(
            f'sqlite:///{db_path}',
            echo=False,
            pool_pre_ping=True,  # Verify connections before using
            connect_args={'check_same_thread': False}  # Allow multi-threaded access
        )
        # Create all tables
        Base.metadata.create_all(self.engine)
        # Use new SQLAlchemy 2.0 style sessionmaker
        self.Session = sessionmaker(bind=self.engine, expire_on_commit=False)
    
    def get_session(self):
        """Get a new database session (better for thread safety)"""
        return self.Session()
    
    def close(self):
        """Close method for compatibility (sessions are closed individually)"""
        pass

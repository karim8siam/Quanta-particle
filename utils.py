"""
Utility functions for validation and formatting
"""
import re
from typing import Optional, Tuple


def validate_wallet_address(address: str) -> Tuple[bool, Optional[str]]:
    """
    Validate wallet address format
    Returns: (is_valid, error_message)
    """
    if not address:
        return False, "Wallet address cannot be empty"
    
    # Basic Ethereum/BSC address validation (0x followed by 40 hex characters)
    if not re.match(r'^0x[a-fA-F0-9]{40}$', address):
        return False, "Invalid wallet address format. Must be a valid Ethereum/BSC address (0x followed by 40 hex characters)"
    
    return True, None


def validate_amount(amount: float, min_amount: float = 0.0, max_amount: Optional[float] = None) -> Tuple[bool, Optional[str]]:
    """
    Validate amount
    Returns: (is_valid, error_message)
    """
    if amount <= 0:
        return False, "Amount must be greater than 0"
    
    if amount < min_amount:
        return False, f"Amount must be at least {min_amount}"
    
    if max_amount and amount > max_amount:
        return False, f"Amount cannot exceed {max_amount}"
    
    # Check for reasonable precision (max 8 decimal places)
    if len(str(amount).split('.')[-1]) > 8:
        return False, "Amount cannot have more than 8 decimal places"
    
    return True, None


def format_amount(amount: float, decimals: int = 2) -> str:
    """Format amount with specified decimal places"""
    return f"{amount:,.{decimals}f}"


def format_referral_code(code: str) -> str:
    """Format referral code for display"""
    return f"`{code}`"


def truncate_text(text: str, max_length: int = 50) -> str:
    """Truncate text to max length with ellipsis"""
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."





"""
Database migration script to add missing columns
Run this once to update your existing database
"""
import sqlite3
import os
from database import Database, Base, User

def migrate_database():
    """Add missing columns to the database"""
    db_path = 'bot_database.db'
    
    if not os.path.exists(db_path):
        print("Database file not found. Creating new database...")
        db = Database()
        print("✅ New database created with all columns!")
        return
    
    print("Migrating existing database...")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Check existing columns
        cursor.execute("PRAGMA table_info(users)")
        existing_columns = [row[1] for row in cursor.fetchall()]
        print(f"Existing columns: {existing_columns}")
        
        # Add wallet_address if missing
        if 'wallet_address' not in existing_columns:
            print("Adding wallet_address column...")
            cursor.execute("ALTER TABLE users ADD COLUMN wallet_address TEXT")
            print("[OK] Added wallet_address column")
        else:
            print("[OK] wallet_address column already exists")
        
        # Add has_paid_entry if missing
        if 'has_paid_entry' not in existing_columns:
            print("Adding has_paid_entry column...")
            cursor.execute("ALTER TABLE users ADD COLUMN has_paid_entry BOOLEAN DEFAULT 0")
            print("[OK] Added has_paid_entry column")
        else:
            print("[OK] has_paid_entry column already exists")
        
        # Remove referral_count if it exists (it's not in our model)
        if 'referral_count' in existing_columns:
            print("[WARNING] Found referral_count column (not in model). This will be ignored.")
            # We can't easily drop columns in SQLite, but it won't cause issues if we ignore it
        
        conn.commit()
        print("\n[SUCCESS] Database migration completed successfully!")
        
    except Exception as e:
        conn.rollback()
        print(f"[ERROR] Error during migration: {e}")
        raise
    finally:
        conn.close()

if __name__ == '__main__':
    print("=" * 50)
    print("Database Migration Script")
    print("=" * 50)
    migrate_database()
    print("=" * 50)


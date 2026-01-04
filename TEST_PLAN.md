# Test Plan - Quanta Particle Bot

## Test Environment Setup

### Prerequisites
1. ✅ Bot is running (`python bot.py`)
2. ✅ .env file configured with:
   - Bot_Token
   - COMPANY_WALLET_ADDRESS
   - COMPANY_WALLET_PRIVATE_KEY (optional for testing)
   - ENTRY_FEE_AMOUNT=100.0
   - COMPANY_REFERRAL_CODE=CY3OSHGC

### Test Accounts Needed
- Test Account 1: New user (no referral)
- Test Account 2: User via company referral link
- Test Account 3: User via regular referral link
- Test Account 4: Referrer (to test commission chain)

---

## Test Cases

### 1. Basic Start Command (No Referral)
**Steps:**
1. Send `/start` from a new Telegram account
2. Check response includes:
   - Welcome message
   - Unique referral code (8 characters)
   - Referral link
   - Menu buttons

**Expected Result:**
- ✅ User created in database
- ✅ Unique referral code generated
- ✅ `has_paid_entry = False` initially
- ✅ No referrer linked

---

### 2. Company Referral Link (CY3OSHGC) - FREE ENTRY
**Steps:**
1. Use link: `https://t.me/YOUR_BOT_USERNAME?start=CY3OSHGC`
2. Or send: `/start CY3OSHGC`
3. Check welcome message
4. Connect wallet using `/connect_wallet 0x1234567890abcdef1234567890abcdef12345678`
5. Click "🚀 Join Now" button

**Expected Result:**
- ✅ User created
- ✅ Special message: "🎁 SPECIAL COMPANY REFERRAL!"
- ✅ Message says "You don't need to pay 100 PARTI entry fee!"
- ✅ `has_paid_entry = True` immediately (after clicking link)
- ✅ Can join without wallet balance check
- ✅ No commission distribution (0 PARTI entry fee)
- ✅ User gets their own referral link
- ✅ Network works normally

---

### 3. Regular Referral Link (Paid Entry)
**Steps:**
1. Get referral code from Test Account 1
2. Use link: `https://t.me/YOUR_BOT_USERNAME?start=REFERRAL_CODE`
3. Check welcome message
4. Connect wallet using `/connect_wallet 0x1234567890abcdef1234567890abcdef12345678`
5. Try to click "🚀 Join Now" (should require balance)

**Expected Result:**
- ✅ User created
- ✅ Message shows referrer name
- ✅ `has_paid_entry = False` initially
- ✅ Requires wallet balance check
- ✅ Commission distribution when they join (100 PARTI distributed)

---

### 4. Wallet Connection
**Steps:**
1. Send `/connect_wallet 0x1234567890abcdef1234567890abcdef12345678`
2. Or use "🔗 Connect Wallet" button
3. Check response

**Expected Result:**
- ✅ Wallet address saved
- ✅ Confirmation message
- ✅ Wallet address displayed correctly

---

### 5. Join Now - Regular User (with balance check)
**Steps:**
1. User with referral link (not company)
2. Connected wallet
3. Click "🚀 Join Now"
4. Check response (balance check happens)

**Expected Result:**
- ✅ If balance insufficient: Error message
- ✅ If balance sufficient: Join success
- ✅ Commission distribution to referrers
- ✅ Transaction created (100 PARTI)
- ✅ Company wallet amount tracked (44% + missing levels)

---

### 6. Commission Distribution (7 Levels)
**Steps:**
1. Create chain: User A → User B → User C → ... → User H (7 levels)
2. User H joins with 100 PARTI
3. Check commission distribution

**Expected Result:**
- ✅ Level 1 (User A): 20 PARTI (20%)
- ✅ Level 2 (User B): 15 PARTI (15%)
- ✅ Level 3 (User C): 10 PARTI (10%)
- ✅ Level 4 (User D): 5 PARTI (5%)
- ✅ Level 5 (User E): 3 PARTI (3%)
- ✅ Level 6 (User F): 2 PARTI (2%)
- ✅ Level 7 (User G): 1 PARTI (1%)
- ✅ Total distributed: 56 PARTI
- ✅ Company wallet: 44 PARTI (44%)
- ✅ All balances updated correctly

---

### 7. Unpaid Referrer Link (Should Not Work)
**Steps:**
1. User A joins (gets referral code)
2. User A has NOT paid entry fee (`has_paid_entry = False`)
3. User B clicks User A's referral link
4. Check response

**Expected Result:**
- ✅ Warning message: "The person who shared this link hasn't joined the network yet"
- ✅ User B created but NOT linked to User A (`referred_by = None`)
- ✅ User B can still join (not blocked)
- ✅ When User B joins, commissions don't go to User A
- ✅ Commissions skip to next valid referrer (if any)

---

### 8. Your Refer Link Button
**Steps:**
1. User with referral code
2. Click "🔗 Your Refer Link" button
3. Check response

**Expected Result:**
- ✅ Shows unique referral link
- ✅ Shows referral code
- ✅ Shows statistics (if any)
- ✅ Link format: `https://t.me/BOT_USERNAME?start=CODE`
- ✅ Share button available

---

### 9. Your Earn Button
**Steps:**
1. User who has earned commissions
2. Click "💰 Your Earn" button
3. Check response

**Expected Result:**
- ✅ Shows total earnings
- ✅ Shows current balance
- ✅ Shows total commissions received
- ✅ Shows total referrals count
- ✅ Shows average per referral
- ✅ Links to "View Referrals" and "Commission History"

---

### 10. Withdrawal Request
**Steps:**
1. User with balance (e.g., 50 PARTI)
2. Send `/withdraw 50 0x9876543210fedcba9876543210fedcba98765432`
3. Check response

**Expected Result:**
- ✅ Withdrawal request created
- ✅ Balance deducted
- ✅ Transaction record created (status: pending)
- ✅ Confirmation message
- ✅ Transaction ID displayed
- ✅ Note: Actual blockchain transaction requires Web3 integration

---

### 11. Company Wallet Amount Tracking
**Steps:**
1. User joins with 100 PARTI
2. Only 3 levels in referral chain
3. Check commission distribution

**Expected Result:**
- ✅ Level 1: 20 PARTI (20%)
- ✅ Level 2: 15 PARTI (15%)
- ✅ Level 3: 10 PARTI (10%)
- ✅ Total distributed: 45 PARTI
- ✅ Company wallet: 55 PARTI (44% base + 21% from missing levels 4-7)
- ✅ Logged correctly

---

### 12. Multiple Joins - Commission Chain
**Steps:**
1. User A joins (first user, no referrer)
2. User B joins via User A's link
3. User C joins via User B's link
4. Check commission distribution for each

**Expected Result:**
- ✅ User B joins → User A gets 20 PARTI, company gets 80 PARTI
- ✅ User C joins → User B gets 20 PARTI, User A gets 15 PARTI, company gets 65 PARTI
- ✅ Balances update correctly
- ✅ Commission records created

---

## Database Verification

### Check User Table
```sql
SELECT id, telegram_id, referral_code, referred_by, balance, total_earned, has_paid_entry 
FROM users 
ORDER BY id;
```

### Check Commission Table
```sql
SELECT id, referrer_id, referred_user_id, amount, commission_rate, level 
FROM commissions 
ORDER BY created_at DESC;
```

### Check Transaction Table
```sql
SELECT id, user_id, amount, transaction_type, status 
FROM transactions 
ORDER BY created_at DESC;
```

---

## Common Issues to Check

1. ❌ Markdown parsing errors (special characters in usernames)
2. ❌ Referral code collisions (should be unique)
3. ❌ Commission calculation errors
4. ❌ Balance update errors
5. ❌ Database session errors
6. ❌ Button callback errors

---

## Test Results Template

```
Test Case | Status | Notes
----------|--------|------
1. Basic Start | ⬜ | 
2. Company Link | ⬜ | 
3. Regular Link | ⬜ | 
4. Wallet Connect | ⬜ | 
5. Join Now | ⬜ | 
6. Commission 7 Levels | ⬜ | 
7. Unpaid Referrer | ⬜ | 
8. Your Refer Link | ⬜ | 
9. Your Earn | ⬜ | 
10. Withdrawal | ⬜ | 
11. Company Wallet Tracking | ⬜ | 
12. Multiple Joins | ⬜ | 
```

---

## Quick Test Script

Run these commands in order:

1. **Test Basic Start:**
   `/start`

2. **Test Company Referral:**
   `/start CY3OSHGC`

3. **Test Wallet Connection:**
   `/connect_wallet 0x1234567890abcdef1234567890abcdef12345678`

4. **Test Withdrawal:**
   `/withdraw 50 0x9876543210fedcba9876543210fedcba98765432`

---

## Post-Test Verification

After testing, verify:
- ✅ All database records created correctly
- ✅ All balances correct
- ✅ All commission distributions correct
- ✅ No errors in bot_error.log
- ✅ No errors in console output
- ✅ All buttons work correctly
- ✅ All messages display correctly

---

**Test Date:** _______________
**Tester:** _______________
**Bot Version:** 1.1.0
**Status:** ⬜ Pass ⬜ Fail ⬜ Needs Fix


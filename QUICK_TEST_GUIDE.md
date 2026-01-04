# Quick Test Guide - Quanta Particle Bot

## 🚀 Quick Start Testing

### Step 1: Verify Bot is Running
1. Check if bot process is running: `Get-Process python`
2. Check bot logs for any errors
3. Try sending `/start` to the bot in Telegram

---

## ✅ Essential Tests (Do These First)

### Test 1: Basic Start Command
**Action:** Send `/start` to bot  
**Expected:**
- ✅ Welcome message received
- ✅ Unique referral code shown (8 characters)
- ✅ Referral link displayed
- ✅ Menu buttons appear

**Check:** User created in database (run `python test_database.py`)

---

### Test 2: Company Referral Link (FREE ENTRY)
**Action:** Send `/start CY3OSHGC` to bot  
**Expected:**
- ✅ Special message: "🎁 SPECIAL COMPANY REFERRAL!"
- ✅ Message: "You don't need to pay 100 PARTI entry fee!"
- ✅ User marked as paid (`has_paid_entry = True`)

**Check:** 
- Run `python test_database.py` to verify `has_paid_entry = True`
- User should be able to join without payment

---

### Test 3: Wallet Connection
**Action:** Send `/connect_wallet 0x1234567890abcdef1234567890abcdef12345678`  
**Expected:**
- ✅ Wallet address saved
- ✅ Confirmation message
- ✅ Wallet address displayed correctly

**Check:** Database shows wallet address for user

---

### Test 4: Join Now (Company User)
**Action:** 
1. User from Test 2 (company referral)
2. Connected wallet (Test 3)
3. Click "🚀 Join Now" button

**Expected:**
- ✅ Success message: "🎁 FREE ENTRY (Company Referral)"
- ✅ Message: "Company Referral User - No entry fee to distribute"
- ✅ User gets referral link
- ✅ No balance check required

---

### Test 5: Regular Referral Link
**Action:**
1. Get referral code from Test 1 user
2. Send `/start REFERRAL_CODE` (replace with actual code)
3. Connect wallet
4. Try "🚀 Join Now"

**Expected:**
- ✅ User created with referrer linked
- ✅ Warning about balance (balance check)
- ✅ Requires 100 PARTI to join

---

## 📊 Database Verification

After each test, run:
```bash
python test_database.py
```

Check:
- ✅ Users created correctly
- ✅ Referral codes unique
- ✅ Referral chains correct
- ✅ Balances correct
- ✅ Commissions recorded

---

## 🧪 Advanced Tests (After Basic Tests Pass)

### Test 6: Commission Distribution
1. Create referral chain:
   - User A joins (no referrer)
   - User B joins via User A's link
   - User C joins via User B's link
   - Continue...

2. User H (7th level) joins with 100 PARTI

**Check:**
- ✅ User A gets 20 PARTI (20%)
- ✅ User B gets 15 PARTI (15%)
- ✅ ... (all 7 levels)
- ✅ Company wallet gets 44 PARTI (44%)

### Test 7: Unpaid Referrer
1. User A joins but doesn't pay
2. User B clicks User A's referral link

**Expected:**
- ✅ Warning message shown
- ✅ User B NOT linked to User A
- ✅ When User B joins, User A doesn't get commission

---

## 🐛 Common Issues to Check

1. **Markdown Errors**: Check if special characters in usernames cause errors
2. **Referral Code Collision**: Verify codes are unique
3. **Balance Updates**: Verify balances update correctly
4. **Commission Calculation**: Verify amounts are correct
5. **Database Errors**: Check for session/transaction errors

---

## 📝 Test Results Checklist

```
[ ] Test 1: Basic Start - PASS/FAIL
[ ] Test 2: Company Link - PASS/FAIL
[ ] Test 3: Wallet Connect - PASS/FAIL
[ ] Test 4: Join Now (Company) - PASS/FAIL
[ ] Test 5: Regular Link - PASS/FAIL
[ ] Test 6: Commission Distribution - PASS/FAIL
[ ] Test 7: Unpaid Referrer - PASS/FAIL

Database Verification:
[ ] All users created correctly
[ ] All referral codes unique
[ ] All balances correct
[ ] All commissions recorded
```

---

## 🚨 If Tests Fail

1. Check bot logs: `bot_error.log`
2. Check console output for errors
3. Run `python test_database.py` to see database state
4. Check `.env` file configuration
5. Verify bot is running: `Get-Process python`

---

**Ready to test?** Start with Test 1 and work through them in order!


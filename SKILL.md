---
name: wallet-risk-check
description: "Instant blockchain wallet risk check — drop any EVM address, get a RED/YELLOW/GREEN safety rating in seconds. Use this skill whenever someone asks: 'is this wallet safe?', 'check this address', 'should I send to this wallet?', 'wallet check', 'address risk', 'is this legit?', 'scam check', 'rug check address', 'counterparty check'. Works on Ethereum, Polygon, Base, Arbitrum, Optimism, and 50+ EVM chains via Blockscout."
---

# Wallet Risk Check

> Drop an address. Get a color. RED = stay away. YELLOW = proceed with caution. GREEN = looks clean.

## How It Works

One address in → 3 quick checks → one verdict out. Takes under 30 seconds.

### Step 1: Pull Address Profile
Call `get_address_info` with the address on chain ID 1 (Ethereum) unless user specifies another chain.

Extract:
- **Age:** days since first transaction
- **Is contract:** yes/no, verified/unverified
- **Balance:** native token amount
- **Tags:** any Blockscout-applied tags (SANCTIONS, EXPLOIT, etc.)
- **ENS name:** if any

### Step 2: Check Holdings
Call `get_tokens_by_address` for the address.

Look for:
- Privacy tokens (wrapped XMR, TORN governance)
- Tokens with zero market cap (potential scam/dust)
- Abnormally large single-token concentration

### Step 3: Recent Activity Scan
Call `get_transactions_by_address` with `age_from` = 7 days ago, check last 50 transactions.

Look for:
- Interaction with known mixers (Tornado Cash contracts)
- Rapid-fire transactions (>20 in 1 hour = bot behavior)
- All transactions to/from a single counterparty (potential sybil)

### Step 4: Verdict

**🔴 RED — Do Not Interact**
Any of these = automatic RED:
- Blockscout tag contains "SANCTIONED", "EXPLOIT", "HACK", "SCAM", "PHISHING"
- Address is a known mixer contract
- Address age < 1 day AND high transaction count (disposable wallet pattern)

**🟡 YELLOW — Proceed With Caution**
- Address age < 30 days
- Unverified contract with significant balance
- Holds privacy tokens >20% of portfolio
- High concentration of dust/zero-market-cap tokens
- No ENS, new address, moderate activity

**🟢 GREEN — Looks Clean**
- None of the above flags triggered
- Address has history >90 days
- Normal transaction patterns
- No sanctions/exploit tags

### Output Format

```
## Wallet Risk Check: [address_short]
**Chain:** [chain name]
**Verdict:** 🟢 GREEN / 🟡 YELLOW / 🔴 RED

**Quick Stats:**
- Age: [X days]
- Balance: [X ETH]
- Transactions (7d): [X]
- Tags: [none / list]

**Flags:** [none / list of triggered flags]

⚠️ This is a quick automated check, not a compliance audit. For thorough investigation, use the full AML Compliance Scanner.
```

### Important
- Default chain is Ethereum (1). Ask user if they mean a different chain.
- This is a QUICK check — 3 API calls max. For deep analysis, recommend the full AML Compliance Scanner.
- Never say an address is "safe" — say "no red flags detected." Nothing is guaranteed.
- Include disclaimer: "Automated risk signal, not financial or legal advice."

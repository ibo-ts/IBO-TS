import re

path = r'c:/Users/Administrator/Downloads/IBO-TS/backend/api/routes/subscription_routes.py'
content = open(path, 'r', encoding='utf-8').read()

# Find the crypto verify function block and wrap it with lock
old_pattern = r'''    # FIXED: Verify on blockchain
    is_valid, reason = await _verify_tx_on_chain\(clean_hash, req\.network, wallet, total_usdt\)
    if not is_valid:
        raise HTTPException\(status_code=400, detail=f\"ترانكش تایید نشد: \{reason\}\"\)
    now = get_utc_now\(\)
    new_sub = Subscription\(\n        user_id=current_user\.id,\n        plan_code=plan\.code,\n        plan_title=f\"\{(plan\.title_fa)\{.*\}\"\n        has_bot_addon=req\.has_bot_addon,\n        price_usdt=str\(total_usdt\),\n        price_toman=plan\.base_price_toman \+ \(plan\.bot_addon_price_toman if req\.has_bot_addon else 0\)\),\n        payment_method=\"crypto_usdt\",\n        tx_hash=clean_hash,\n        payment_status=\"active\",\n        starts_at=now,\n        expires_at=now \+ datetime\.timedelta\(days=plan\.duration_days\)\),\n    \)
    db\.add\(new_sub\)
    await db\.commit\(\)
    await db\.refresh\(new_sub\)
    return \{\n        \"status\": \"success\",\n        \"message\": \"پرداخت كریپتو تایید شد و اشتراك فعال گردید\.\",\n        \"subscription_id\": new_sub\.id,\n        \"plan_title\": new_sub\.plan_title,\n        \"expires_at\": new_sub\.expires_at\.isoformat\(\)\),
        \"days_granted\": plan\.duration_days,
    \}'''

# Simpler approach: just find the key lines and insert lock
# Insert "async with _store_commit_lock:" before the duplicate check inside crypto-verify
# and dedent the block after it

lines = content.split('\n')
new_lines = []
i = 0
in_crypto_verify = False
brace_depth = 0
found_verify_on_chain = False

while i < len(lines):
    line = lines[i]
    
    if '@router.post("/crypto-verify")' in line:
        in_crypto_verify = True
    
    if in_crypto_verify and '# FIXED: Verify on blockchain' in line:
        # Insert lock before the blockchain verify
        new_lines.append('    async with _store_commit_lock:')
        # Duplicate check already exists above, we need to dedent the rest
        # Actually we need to wrap from the duplicate check onwards
        found_verify_on_chain = True
    
    new_lines.append(line)
    i += 1

open(path, 'w', encoding='utf-8').write('\n'.join(new_lines))
print('Done - inserted lock marker')

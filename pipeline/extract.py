"""Extract data-room metrics from the 'LULUBIT - DASHBOARD - DATAROOM INTERNO' sheet (exported as xlsx).
Usage: python3 extract.py dash.xlsx data.json
Rows are located by their label in column A, so the sheet can grow new months to the right."""
import sys, json, datetime as dt
from openpyxl import load_workbook

SRC, OUT = sys.argv[1], sys.argv[2]
COMPANIES = int(sys.argv[sys.argv.index("--companies")+1]) if "--companies" in sys.argv else None
BQ = json.load(open(sys.argv[sys.argv.index("--bq")+1])) if "--bq" in sys.argv else None
# --bq bq.json: BigQuery results for the CURRENT (partial) month, same queries as the "Lulubit Expenses" artifact, REVENUE tab:
#   rev        = rows of REV_SQL          [mes, segmento, fuente, tipo, cargos, monto_usd]
#   vol_retail = rows of REV_VOL_SQL      [mes, tipo, ops, usd]
#   vol_biz    = rows of REV_VOL_BIZ_SQL  [mes, tipo, ops, usd]
#   charge_order = {mes: usd}  monthly business_operation.charge_order revenue (all months since Jul 2026) -> source "Business platform"
#   b2b_active = {mes: n} active business accounts in the month (COUNT DISTINCT account_id in business_ledger.ledger_movement + COUNT DISTINCT type-B customer_id in revenue.charge); fills the sheet's "users" row when empty
#   card_paycaddy = {mes: usd} card provider revenue, sheet 19kNhoIcx-KsVHe0Muc0c8f_jGE7zkZWJHB2OLfMpSHg tab LULUBIT col BP
# BigQuery is the source of truth for revenue, volume, fee, business (volume, revenue, active accounts), revenue by source and the
# country split of revenue/volume for every month >= BQ_FROM that bq.json covers; the DASHBOARD sheet keeps: registered users, MAU,
# marketing spend, CAC, LTV, payback, ARPPU (unit economics 6M averages), country users/MAU/CAC/LTV/ARPPU, and months before BQ_FROM.
#   rev_mkt / vol_mkt / bvol_mkt = {mes: {market_code: usd}} per-country revenue (revenue.charge by customer market_code), retail volume
#   (ledger_transaction.market_code) and business volume (business_account.account.country); unknown markets stay in the totals only.
#   b2b_active = {mes: n} distinct business accounts with any business_ledger movement + type-B customers charged a fee in the month
#   paying = {mes: n} distinct retail customers charged a fee in the month (available for a BigQuery ARPPU; not used yet).
BQ_FROM = "2025-06"   # first month where the BigQuery ledger matches the sheet (the ledger dataset starts Jun 2025)
#   users_mkt = {mes: {market_code: n}} registered users at month end: COUNT(*) of customers.customer with registration_date <= month end,
#   by market_code (all statuses). customers.customer is a live table, so accounts deleted since are missing from older months
#   (the sheet's monthly snapshots run ~1-4% higher before 2026); from USERS_FROM both agree within 0.4%, so BigQuery takes over there.
USERS_FROM = "2026-06"
#   products = {mes: {product: {usd, ops, users}}} per-product monthly metrics from PRODUCTS_SQL (Lulucard, xStocks, yield, US account, payouts, on-chain)
#   mau_mkt = {mes: {market_code: n}} MAU (TX + Holders): distinct customers with status 'A' that had any ledger_transaction in the month
#   OR held >= $1 (sum of usd_amount) in the last holdings snapshot of the month. mau_tx_mkt = same with transactions only.
#   Validated against the sheet Jun 2025-Nov 2026: MAU TX exact, MAU TX+Holders within 1.3%.
MAU_FROM = "2025-06"
# --through YYYY-MM: drop every month after it (use on the 1st of a month to publish the closed month with no partial month after it).
THROUGH = sys.argv[sys.argv.index("--through")+1] if "--through" in sys.argv else None  # from BigQuery: account.account + customers.customer type B
wb = load_workbook(SRC, data_only=True)

def rows_by_label(ws):
    d = {}
    for r in range(1, ws.max_row + 1):
        v = ws.cell(row=r, column=1).value
        if isinstance(v, str) and v.strip():
            d.setdefault(v.strip(), r)
    return d

def months_of(ws):
    out = []
    for c in range(4, ws.max_column + 1):
        v = ws.cell(row=2, column=c).value
        if isinstance(v, (dt.date, dt.datetime)):
            out.append((c, f"{v.year:04d}-{v.month:02d}"))
    return out

def find_row(labels, row_idx):
    """Exact label first; then a label that starts with the given text (the sheet renames rows now and then, e.g. 'ARPU' -> 'ARPU B2C')."""
    for lab in labels:
        if lab in row_idx:
            return row_idx[lab]
    for lab in labels:
        key = lab.split(" — ")[0].split(" (")[0].strip().lower()
        for name, r in row_idx.items():
            if name.lower().startswith(key):
                return r
    return None

def series(ws, labels, row_idx, cols):
    r = find_row(labels, row_idx)
    if r is not None:
        if True:
            return [ws.cell(row=r, column=c).value if isinstance(ws.cell(row=r, column=c).value, (int, float)) else None for c in cols]
    raise KeyError(labels)

def avg6(ws, labels, row_idx):
    r = find_row(labels, row_idx)
    return ws.cell(row=r, column=3).value if r is not None else None

today = dt.date.today()
cur = f"{today.year:04d}-{today.month:02d}"

ws = wb["DASHBOARD"]
idx = rows_by_label(ws)
mcols = months_of(ws)
months = [m for _, m in mcols]
cols = [c for c, _ in mcols]

total = {
    "months": months,
    "users": series(ws, ["Users Total (Cumul.)"], idx, cols),
    "mau": series(ws, ["MAU (TX + Holders)"], idx, cols),
    "mau_tx": series(ws, ["MAU (TX)"], idx, cols),
    "revenue": series(ws, ["Revenue ($)"], idx, cols),
    "volume": series(ws, ["Total Volume ($)"], idx, cols),
    "fee": series(ws, ["Avg Fee (%)"], idx, cols),
    "arpu": series(ws, ["ARPU — Rev ÷ MAU ($)"], idx, cols),
    "arppu": series(ws, ["ARPPU — Paying Users ($)"], idx, cols),
    "cac": series(ws, ["CAC (Spend ÷ New Active)"], idx, cols),
    "ltv": series(ws, ["LTV (ARPPU ÷ Churn)"], idx, cols),
    "b2b_rev": series(ws, ["Revenue Empresas"], idx, cols),
    "b2b_vol": series(ws, ["Vol Empresas"], idx, cols),
    "b2b_users": series(ws, ["users"], idx, cols),
    "operations": series(ws, ["Operations (Monthly)"], idx, cols),
    "aum": series(ws, ["AUM ($)"], idx, cols),
}
unit6 = {
    "arpu": avg6(ws, ["ARPU — Rev ÷ MAU ($)"], idx),
    "arppu": avg6(ws, ["ARPPU — Paying Users ($)"], idx),
    "cac": avg6(ws, ["CAC (Spend ÷ New Active)"], idx),
    "ltv": avg6(ws, ["LTV (ARPPU ÷ Churn)"], idx),
    "payback": avg6(ws, ["Time to Repay (months)"], idx),
    "fee": avg6(ws, ["Avg Fee (%)"], idx),
    "marketing": avg6(ws, ["Marketing Spend ($)"], idx),
    "new_active": avg6(ws, ["New Active Users"], idx),
}

countries = {}
for key, sheet in [("PA", "PANAMA"), ("GT", "GUATEMALA"), ("CR", "COSTA RICA")]:
    w = wb[sheet]
    ix = rows_by_label(w)
    mc = months_of(w)
    mm = {m: c for c, m in mc}
    cc = [mm.get(m) for m in months]
    def s(labels):
        for lab in labels:
            if lab in ix:
                r = ix[lab]
                return [(w.cell(row=r, column=c).value if c and isinstance(w.cell(row=r, column=c).value, (int, float)) else None) for c in cc]
        raise KeyError(labels)
    countries[key] = {
        "name": {"PA": "Panama", "GT": "Guatemala", "CR": "Costa Rica"}[key],
        "users": s(["Users Total (Cumul.)"]),
        "mau": s(["MAU (TX + Holders)"]),
        "revenue": s(["Revenue ($)"]),
        "volume": s(["Total Volume ($)"]),
        "fee": s(["Avg Fee (%)"]),
        "cac6": avg6(w, ["CAC (Spend ÷ New Active)"], ix),
        "ltv6": avg6(w, ["LTV (ARPPU ÷ Churn)"], ix),
        "arppu6": avg6(w, ["ARPPU — Paying Users ($)"], ix),
    }

# revenue by source (DATA sheet, table headed 'product' with month columns)
BUSINESS_SINCE = "2026-06"   # business platform launched as a separate product in June 2026
wd = wb["DATA"]
sources = {}
hdr_row = None
for r in range(1, wd.max_row + 1):
    if wd.cell(row=r, column=1).value == "product":
        hdr_row = r
if hdr_row:
    hmonths = [(c, str(wd.cell(row=hdr_row, column=c).value)) for c in range(2, wd.max_column + 1) if wd.cell(row=hdr_row, column=c).value]
    for r in range(hdr_row + 1, wd.max_row + 1):
        name = wd.cell(row=r, column=1).value
        if not name:
            break
        def num(v):  # a date-formatted cell comes back as datetime: convert it back to its number
            if isinstance(v, (dt.date, dt.datetime)):
                from openpyxl.utils.datetime import to_excel
                return float(to_excel(v))
            return v if isinstance(v, (int, float)) else 0
        sources[str(name).strip()] = {m: num(wd.cell(row=r, column=c).value) for c, m in hmonths}

if THROUGH:
    keep = [i for i, m in enumerate(months) if m <= THROUGH]
    months = [months[i] for i in keep]
    for k, v in list(total.items()):
        if isinstance(v, list) and k != "months": total[k] = [v[i] for i in keep]
    total["months"] = months
    for c in countries.values():
        for k, v in list(c.items()):
            if isinstance(v, list): c[k] = [v[i] for i in keep]
    cur = min(cur, f"{int(THROUGH[:4]) + (1 if THROUGH[5:] == '12' else 0):04d}-{(int(THROUGH[5:]) % 12) + 1:02d}")
    sources = {k: {m: v for m, v in mm.items() if m <= THROUGH} for k, mm in sources.items()}

# closed months = everything before the current calendar month
closed = [i for i, m in enumerate(months) if m < cur]
last = closed[-1]
data = {
    "generated": today.isoformat(),
    "current_month": cur,
    "last_closed": months[last],
    "total": total,
    "unit6": unit6,
    "countries": countries,
    "business_since": BUSINESS_SINCE,
    "companies": COMPANIES,
    "sources": sources,
}
# --- BigQuery overrides for the current partial month (and the Business platform revenue source) ---
if BQ:
    def sumrows(rows, pred): return sum(float(r[-1]) for r in rows if pred(r))
    for m in sorted({r[0] for r in BQ.get("rev", [])} | {r[0] for r in BQ.get("vol_retail", [])}):
        if m not in months or m < BQ_FROM:
            continue
        i = months.index(m)
        rev = BQ["rev"]
        card = float(BQ.get("card_paycaddy", {}).get(m, 0))
        total["revenue"][i] = sumrows(rev, lambda r: r[0] == m) + card
        # business volume/revenue: the sheet keeps the full series for closed months (the first months ran partly on the
        # previous custody provider, outside business_ledger); BigQuery fills the current month and any month the sheet left empty
        bq_b2b_rev = sumrows(rev, lambda r: r[0] == m and r[1] == "BUSINESS")
        bq_b2b_vol = sumrows(BQ["vol_biz"], lambda r: r[0] == m)
        if not (m < cur and (total["b2b_rev"][i] or 0) > 0): total["b2b_rev"][i] = bq_b2b_rev
        total["volume"][i] = sumrows(BQ["vol_retail"], lambda r: r[0] == m) + bq_b2b_vol
        if not (m < cur and (total["b2b_vol"][i] or 0) > 0): total["b2b_vol"][i] = bq_b2b_vol
        total["fee"][i] = total["revenue"][i] / total["volume"][i] if total["volume"][i] else None
        if m in BQ.get("b2b_active", {}):
            total["b2b_users"][i] = int(BQ["b2b_active"][m])
        for metric, key, extra in (("revenue", "rev_mkt", None), ("volume", "vol_mkt", "bvol_mkt")):
            bym = BQ.get(key, {}).get(m)
            if bym:
                bv = BQ.get("bvol_mkt", {}).get(m, {})
                bvt = sum(float(x) for x in bv.values()) or 0
                co_m = float(BQ.get("charge_order", {}).get(m, 0))
                for k in countries:
                    v = float(bym.get(k, 0)) + (float(BQ.get(extra, {}).get(m, {}).get(k, 0)) if extra else 0)
                    if metric == "revenue" and co_m:  # business-platform revenue follows the country mix of business volume (all Panama today)
                        v += co_m * ((float(bv.get(k, 0)) / bvt) if bvt else (1.0 if k == "PA" else 0.0))
                    countries[k][metric][i] = v
        # the country split comes from BigQuery market codes (and the sheets lag a day or two): scale each country so they add up to the month total
        for metric in ("revenue", "volume"):
            parts = {k: (countries[k][metric][i] or 0) for k in countries}
            tot = sum(parts.values())
            if tot > 0 and total[metric][i]:
                f = total[metric][i] / tot
                for k in countries:
                    countries[k][metric][i] = parts[k] * f
        t = lambda *types: sumrows(rev, lambda r: r[0] == m and r[1] == "RETAIL" and r[3] in types) + sumrows(rev, lambda r: r[0] == m and r[1] == "BUSINESS" and r[2] == "revenue.charge" and r[3] in types)
        src_m = {"Buy": t("BUY"), "Sell": t("SELL"), "Card": t("CARD", "CARD_OP_FEE", "RAIN_CARD_OP_FEE") + card, "Forex": t("FOREX"),
                 "Investment/Yield": t("INV_REDEEM"), "Swap": t("SWAP"), "US Account & PIX": t("FTPAY", "BRIDGE_DEV_FEE", "BRIDGE_PAYOUT_FEE", "PIX_PAYOUT_FEE", "CSHO_FEE")}
        for k, v in src_m.items():
            sources.setdefault(k, {})[m] = v
    for m, bym in BQ.get("users_mkt", {}).items():
        if m in months and m >= USERS_FROM:
            i = months.index(m)
            total["users"][i] = sum(int(v) for v in bym.values())
            for k in countries:
                countries[k]["users"][i] = int(bym.get(k, 0))
    for key, field in (("mau_mkt", "mau"), ("mau_tx_mkt", "mau_tx")):
        for m, bym in BQ.get(key, {}).items():
            if m in months and m >= MAU_FROM:
                i = months.index(m)
                total[field][i] = sum(int(v) for v in bym.values())
                if field == "mau":
                    for k in countries:
                        countries[k]["mau"][i] = int(bym.get(k, 0))
    co = BQ.get("charge_order", {})
    if co:
        sources["Business platform"] = {m: float(v) for m, v in co.items()}
    # products = {mes: {product: {usd, ops, users}}} from PRODUCTS_SQL (card, xstocks, xstocks_aum, yield, usacct, payouts, onchain)
    if BQ.get("products"):
        data["products"] = {m: v for m, v in BQ["products"].items() if m in months}
    data["bq_months"] = sorted({r[0] for r in BQ.get("rev", []) if r[0] >= BQ_FROM})
    data["bq_from"] = BQ_FROM
    data["users_from"] = USERS_FROM
    data["mau_from"] = MAU_FROM

json.dump(data, open(OUT, "w"), indent=1, default=float)
print("ok", months[0], "→", months[-1], "last closed", months[last])

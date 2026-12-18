"""Build the Lulubit data-room page.
Usage: python3 build.py <template_or_previous.html> <data.json> <out.html> [logo file]
Works on the original template or on a previously published page (it replaces the data block,
the logo and the embedded pipeline block in place)."""
import sys, re, json, base64, os, mimetypes

tpl, datap, outp = sys.argv[1], sys.argv[2], sys.argv[3]
logo = sys.argv[4] if len(sys.argv) > 4 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo_dark_text.png")
html = open(tpl, encoding="utf-8").read()
data = json.load(open(datap))
payload = json.dumps(data, separators=(",", ":"))

# 1. data block
block_js = '<script id="data" type="application/json">' + payload.replace("</", "<\\/") + '</script>'
html = re.sub(r'<script id="data" type="application/json">.*?</script>', lambda m: block_js, html, flags=re.S)

# 2. logo (data URI) — keep a previously embedded one if no new file is given
if logo and os.path.exists(logo):
    mt = mimetypes.guess_type(logo)[0] or "image/png"
    b64 = base64.b64encode(open(logo, "rb").read()).decode()
    brand = f'<img class="logo-l" src="data:{mt};base64,{b64}" alt="Lulubit">'
    alt = logo.replace("dark_text", "light_text")
    if os.path.exists(alt) and alt != logo:
        b64d = base64.b64encode(open(alt, "rb").read()).decode()
        brand += f'<img class="logo-d" src="data:{mt};base64,{b64d}" alt="">'
    html = re.sub(r'(<div class="brand" id="brand">).*?(</div>)', lambda m: m.group(1) + brand + m.group(2), html, flags=re.S)
elif "<!--LOGO-->" in html:
    html = html.replace("<!--LOGO-->", "<i></i>Lulubit")

# 3. embed the pipeline so a future run can rebuild from the published page alone
here = os.path.dirname(os.path.abspath(__file__))
def block(name, path):
    src = open(path, encoding="utf-8").read().replace("</script", "<\\/script")
    return f'<script type="text/plain" id="pipeline-{name}">\n{src}\n</script>'
pipeline = "\n".join([
    "<!--PIPELINE-START-->",
    "<!-- Update pipeline. To refresh this page: 1) export the Google Sheet 'LULUBIT - DASHBOARD - DATAROOM INTERNO' as xlsx; "
    "2) save the two text blocks below as extract.py and build.py; 2b) in BigQuery (project lulubitapp) run: "
    "SELECT (SELECT COUNT(*) FROM `lulubitapp.business_account.account`) + (SELECT COUNT(*) FROM `lulubitapp.customers.customer` WHERE customer_type = 'B') AS companies; "
    "2c) run the four SQL queries in the pipeline-sql block (project lulubitapp; REV_SQL, REV_VOL_SQL, REV_VOL_BIZ_SQL filtered to the current month, CHARGE_ORDER_SQL for all months) "
    "and read column BP of tab LULUBIT in sheet 19kNhoIcx-KsVHe0Muc0c8f_jGE7zkZWJHB2OLfMpSHg for the current month (card revenue); write them to bq.json as described at the top of extract.py; "
    "3) python3 extract.py dash.xlsx data.json --companies <companies> --bq bq.json; "
    "4) python3 build.py <this page> data.json out.html; 5) republish out.html to the same artifact url. -->",
    block("extract", os.path.join(here, "extract.py")),
    block("build", os.path.join(here, "build.py")),
    '<script type="text/plain" id="pipeline-sql">\n' + "\n".join(f"-- ===== {f} =====\n" + open(os.path.join(here, f), encoding="utf-8").read().strip() for f in sorted(os.listdir(here)) if f.endswith(".sql")) + '\n</script>',
    "<!--PIPELINE-END-->",
])
if "<!--PIPELINE-->" in html:
    html = html.replace("<!--PIPELINE-->", pipeline)
else:
    html = re.sub(r'<!--PIPELINE-START-->.*?<!--PIPELINE-END-->', lambda m: pipeline, html, flags=re.S)

open(outp, "w", encoding="utf-8").write(html)
print("built", outp, len(html), "bytes; generated", data.get("generated"), "last closed", data.get("last_closed"))

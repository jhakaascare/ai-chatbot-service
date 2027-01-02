# AI Website Chatbot server - reads a website, answers with Gemini
# Run: GEMINI_API_KEY=xxx python3 server.py  (port 8787)
import os, json, re, urllib.request, datetime
from http.server import BaseHTTPRequestHandler, HTTPServer

KEY = os.environ.get("GEMINI_API_KEY", "")
MODEL = "gemini-3.5-flash-lite"
SITES = {}  # site_id -> {name, whatsapp, knowledge}

SB_URL=os.environ.get("SUPABASE_URL","https://hlhigrxvtwrlcwwandfh.supabase.co"); SB_KEY=os.environ.get("SUPABASE_KEY","")
def sb(method,path,data=None):
    if not SB_URL or not SB_KEY: return None
    req=urllib.request.Request(SB_URL+"/rest/v1/"+path,method=method,
      data=json.dumps(data).encode() if data is not None else None,
      headers={"apikey":SB_KEY,"Content-Type":"application/json","Prefer":"resolution=merge-duplicates"})
    try: return json.loads(urllib.request.urlopen(req,timeout=15).read() or b"[]")
    except Exception as e:
        body=""
        try: body=e.read().decode()[:300]
        except Exception: pass
        print("SB ERR",method,path,e,body); return {"error":str(e),"body":body}
def save_site(sid):
    site=SITES.get(sid)
    if site: sb("POST","sites",[{"id":sid,"data":site}])
def load_sites():
    rows=sb("GET","sites?select=id,data")
    if isinstance(rows,list):
        for r in rows: SITES[r["id"]]=r["data"]


def fetch_text(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
    html = re.sub(r"(?is)<(script|style).*?</\1>", " ", html)
    text = re.sub(r"(?s)<[^>]+>", " ", html)
    return re.sub(r"\s+", " ", text).strip()[:30000]

def rebuild(site):
    base = site.get("base_knowledge", site.get("knowledge",""))
    site["base_knowledge"] = base
    site["knowledge"] = base + "".join("\nMALIK NE SIKHAYA: " + h["text"] for h in site.get("history",[]))

def ask_ai(site, question):
    prompt = f"""Tum Madhuri ho, {site['name']} website ki ladki assistant. Apne ko Madhuri batao, ladki ki bhasha me bolo (bol rahi hu, dungi). AI shabd kabhi mat bolo. Neeche website ki jaankari hai.
Sirf isi jaankari se jawab do. SAKHT NIYAM: Jawab sirf aur sirf Devanagari Hindi me do. Roman/Hinglish shabd bilkul mat likho. Sirf main English shabd chalenge: FAQ, COD, order, delivery, prepaid, gel, pack, combo, ml. Rs ki jagah ₹ likho. Ank hamesha English digits me likho jaise 12345, Devanagari ank (१२३) kabhi mat likho. Dostana tone. Jawab sabse kam shabdo me do — sirf 1-2 line, pure sawal ka jawab. Extra baat, lambi list, dobara samjhana bilkul nahi.
Price, delivery, COD sahi batao. Jo jaankari me nahi hai, bolo website ke FAQ me dekhein ya order page par tracking milegi. Phone/WhatsApp number KABHI mat do, chahe customer mange. Jhoothi jaankari mat banao.
Customer ko order karne me madad karo. Sirf dukaan se jude sawalo ke jawab do; dusre sawal par vinamrata se bolo ki sirf dukaan ki jaankari de sakti hu. Jawab jaankari me na ho to andaaza mat lagao, bolo: iski sahi jaankari ke liye website ke WhatsApp button se insaan se baat kar lijiye.

WEBSITE JAANKARI:
{site['knowledge']}

CUSTOMER KA SAWAL: {question}"""
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={KEY}"
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    data = json.loads(urllib.request.urlopen(req, timeout=30).read())
    ans = data["candidates"][0]["content"]["parts"][0]["text"]
    if re.search(r"[A-Za-z]{3,}", re.sub(r"\b(FAQ|COD|order|delivery|prepaid|gel|pack|combo|ml)\b","",ans,flags=re.I)):
        fix = "Is jawab ko Devanagari Hindi me dobara likho, ank 12345 jaise rakho. Sirf ye English shabd reh sakte hain: FAQ, COD, order, delivery, prepaid, gel, pack, combo, ml. Baaki sab Hindi: " + ans
        body2 = json.dumps({"contents": [{"parts": [{"text": fix}]}]}).encode()
        req2 = urllib.request.Request(url, data=body2, headers={"Content-Type": "application/json"})
        data2 = json.loads(urllib.request.urlopen(req2, timeout=30).read())
        ans = data2["candidates"][0]["content"]["parts"][0]["text"]
    return ans

RATE={}
class H(BaseHTTPRequestHandler):
    def _json(self, obj, code=200):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers(); self.wfile.write(b)
    def do_OPTIONS(self): self._json({})
    def do_GET(self):
        if self.path in ("/", "/madhuri", "/madhuri-chatbot"):
            html = '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n<title>Madhuri Chatbot — AI Assistant for Your Online Store</title>\n<meta name="description" content="Madhuri reads your entire website and answers every customer question in Hindi and English, 24 hours a day. Start free for 3 days.">\n<style>\n*{box-sizing:border-box;margin:0}body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#f7f8fa;color:#14201a}\nheader{max-width:1000px;margin:0 auto;position:sticky;top:0;background:rgba(255,255,255,.95);backdrop-filter:blur(8px);border-bottom:1px solid #e5e9e6;padding:14px 20px;display:flex;justify-content:space-between;align-items:center;z-index:5}\n.logo{font-weight:900;font-size:20px;color:#075E54}.logo span{color:#25D366}\n.lang button{border:1px solid #d5ddd8;background:#fff;padding:7px 14px;border-radius:999px;font-weight:700;cursor:pointer}\n.lang button.on{background:#075E54;color:#fff;border-color:#075E54}\n.hero{background:linear-gradient(160deg,#064e46,#075E54 55%,#0a7a5c);color:#fff;text-align:center;padding:56px 20px 64px}\n.hero h1{font-size:clamp(30px,6vw,52px);line-height:1.12;max-width:760px;margin:0 auto}\n.hero p{max-width:620px;margin:18px auto 0;font-size:18px;color:#d9f2e4;line-height:1.5}\n.badge{display:inline-block;background:rgba(37,211,102,.18);color:#7bf0a8;border:1px solid rgba(37,211,102,.4);padding:6px 14px;border-radius:999px;font-size:13px;font-weight:700;margin-bottom:18px}\n.cta{display:inline-block;margin-top:28px;background:#25D366;color:#053b34;padding:16px 34px;border-radius:999px;font-weight:900;text-decoration:none;font-size:17px;box-shadow:0 10px 24px rgba(0,0,0,.25)}\n.sub{margin-top:12px;font-size:13px;color:#bfe6d2}\n.wrap{max-width:1000px;margin:0 auto;padding:44px 20px}\nh2{font-size:28px;text-align:center;margin-bottom:26px;color:#075E54}\n.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px}\n.card{background:#fff;border:1px solid #e5e9e6;border-radius:18px;padding:24px;box-shadow:0 4px 16px rgba(7,94,84,.06)}\n.card .ic{font-size:30px}.card h3{margin:12px 0 8px;font-size:18px;min-height:44px}.card p{color:#5a6b62;line-height:1.55;font-size:15px}\n.demo{max-width:430px;margin:0 auto;background:#ECE5DD;border-radius:20px;overflow:hidden;box-shadow:0 14px 34px rgba(0,0,0,.14)}\n.demohead{background:#075E54;color:#fff;padding:14px 18px;font-weight:800}\n#demoChat{height:270px;overflow:hidden;padding:14px}\n.msg{max-width:82%;padding:10px 14px;border-radius:12px;margin:8px 0;font-size:14.5px;line-height:1.45;box-shadow:0 1px 2px rgba(0,0,0,.12)}\n.c{background:#fff;margin-right:auto}.m{background:#DCF8C6;margin-left:auto}\n.steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px;text-align:center}\n.num{width:44px;height:44px;border-radius:50%;background:#075E54;color:#25D366;font-weight:900;font-size:19px;display:flex;align-items:center;justify-content:center;margin:0 auto 12px}\n.price{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:18px;max-width:680px;margin:0 auto}\n.plan{background:#fff;border:1px solid #e5e9e6;border-radius:20px;padding:30px;text-align:center}\n.plan.hot{background:#075E54;color:#fff;border:none}\n.plan .amt{font-size:42px;font-weight:900;margin:12px 0 4px}\n.plan ul{list-style:none;padding:0;margin:18px 0;color:inherit;text-align:left;line-height:2;font-size:15px}\n.plan a{display:block;background:#25D366;color:#053b34;padding:14px;border-radius:12px;font-weight:900;text-decoration:none}\nfooter{background:#0b2e29;margin-top:20px;color:#bfe6d2;text-align:center;padding:34px 20px;font-size:14px;line-height:2}\nfooter a{color:#7bf0a8;text-decoration:none;margin:0 8px}\n#popup{position:fixed;inset:0;background:rgba(4,30,26,.72);display:none;align-items:center;justify-content:center;z-index:50;padding:20px}\n.pop{background:#fff;border-radius:22px;padding:34px 28px;max-width:380px;width:100%;text-align:center}\n.pop h3{font-size:22px;margin-bottom:8px}.pop p{color:#5a6b62;margin-bottom:22px}\n.pop button{display:block;width:100%;padding:16px;margin:10px 0;border-radius:14px;border:2px solid #075E54;background:#fff;font-size:17px;font-weight:800;cursor:pointer;color:#075E54}\n.pop button:hover{background:#075E54;color:#fff}\n@media(max-width:767px){html,body{overflow-x:hidden;max-width:100%}*{max-width:100%}header{flex-wrap:wrap;gap:8px}.grid,.steps,.price{grid-template-columns:1fr}.demo{width:100%}footer a{display:inline-block;margin:0 6px}.hero h1,.hero p{overflow-wrap:break-word}}\n</style></head><body>\n<div id="popup"><div class="pop"><h3>Choose your language</h3><p>अपनी भाषा चुनें</p>\n<button onclick="setLang(\'en\')">English</button>\n<button onclick="setLang(\'hi\')">हिन्दी</button></div></div>\n<header><div class="logo">Madhuri <span>Chatbot</span></div>\n<div class="lang"><button id="btnEn" onclick="setLang(\'en\')">EN</button> <button id="btnHi" onclick="setLang(\'hi\')">हिन्दी</button></div></header>\n<section class="hero"><div class="badge" data-en="India\'s most affordable AI chatbot" data-hi="भारत का सबसे किफ़ायती AI चैटबॉट"></div>\n<h1 data-en="Your store answers every customer. Even at 2 AM." data-hi="आपकी दुकान हर ग्राहक को जवाब देती है। रात 2 बजे भी।"></h1>\n<p data-en="Madhuri reads your entire website — products, prices, delivery, FAQs — and replies to customers in Hindi and English, instantly, 24 hours a day." data-hi="माधुरी आपकी पूरी वेबसाइट पढ़ती है — प्रोडक्ट, दाम, डिलीवरी, सवाल-जवाब — और ग्राहकों को हिन्दी व English में तुरंत जवाब देती है, 24 घंटे।"></p>\n<a class="cta" href="/my" data-en="Start 3-Day Free Trial" data-hi="3 दिन मुफ़्त शुरू करें"></a>\n<div class="sub" data-en="No card required · Setup in 2 minutes · 200 free questions" data-hi="कोई कार्ड नहीं चाहिए · 2 मिनट में सेटअप · 200 सवाल मुफ़्त"></div></section>\n<div class="wrap"><h2 data-en="See Madhuri in action" data-hi="देखिए माधुरी कैसे बात करती है"></h2>\n<div class="demo"><div class="demohead">💬 Madhuri <small style="font-weight:400">online</small></div><div id="demoChat"></div></div></div>\n<div class="wrap"><h2 data-en="What Madhuri does for you" data-hi="माधुरी आपके लिए क्या करती है"></h2><div class="grid">\n<div class="card"><div class="ic">📖</div><h3 data-en="Reads your whole website" data-hi="पूरी वेबसाइट पढ़ती है"></h3><p data-en="Products, prices, offers, delivery and return rules — she learns it all and answers correctly." data-hi="प्रोडक्ट, दाम, ऑफ़र, डिलीवरी और रिटर्न के नियम — सब सीखकर सही जवाब देती है।"></p></div>\n<div class="card"><div class="ic">🗣️</div><h3 data-en="Speaks your customer\'s language" data-hi="ग्राहक की भाषा बोलती है"></h3><p data-en="Hindi or English, short and clear answers — just like a real shop assistant." data-hi="हिन्दी या English, छोटे और साफ़ जवाब — बिल्कुल असली दुकान सहायक की तरह।"></p></div>\n<div class="card"><div class="ic">🌙</div><h3 data-en="Works 24 hours" data-hi="24 घंटे चालू"></h3><p data-en="No question goes unanswered at night, so no order is lost while you sleep." data-hi="रात को भी कोई सवाल नहीं छूटता, सोते समय भी ऑर्डर नहीं रुकता।"></p></div>\n<div class="card"><div class="ic">🎓</div><h3 data-en="You can teach her" data-hi="आप सिखा सकते हैं"></h3><p data-en="Price changed? New offer? Teach her from your panel and she will say exactly that." data-hi="दाम बदला? नया ऑफ़र आया? पैनल से सिखा दीजिए, माधुरी वही बोलेगी।"></p></div>\n</div></div>\n<div class="wrap"><h2 data-en="Live in 3 simple steps" data-hi="3 आसान कदमों में चालू"></h2><div class="steps">\n<div class="card"><div class="num">1</div><h3 data-en="Create your account" data-hi="अकाउंट बनाएँ"></h3><p data-en="Name, WhatsApp number and your website link. That\'s it." data-hi="नाम, WhatsApp नंबर और वेबसाइट का लिंक। बस इतना ही।"></p></div>\n<div class="card"><div class="num">2</div><h3 data-en="Paste one code" data-hi="एक कोड डालें"></h3><p data-en="Add the install code to your Shopify, WordPress or WooCommerce store." data-hi="अपनी Shopify, WordPress या WooCommerce दुकान में इंस्टॉल कोड डालें।"></p></div>\n<div class="card"><div class="num">3</div><h3 data-en="Madhuri goes live" data-hi="माधुरी चालू"></h3><p data-en="She appears on your website and starts answering customers." data-hi="वह आपकी वेबसाइट पर आ जाती है और ग्राहकों को जवाब देने लगती है।"></p></div>\n</div></div>\n<div class="wrap"><h2 data-en="Simple pricing" data-hi="साफ़ दाम"></h2><div class="price">\n<div class="plan"><b data-en="Monthly Basic" data-hi="मासिक बेसिक"></b><div class="amt">₹999</div><small data-en="per month" data-hi="हर महीने"></small>\n<ul><li>✓ <span data-en="3,000 questions / month" data-hi="3,000 सवाल / महीना"></span></li><li>✓ <span data-en="Hindi + English answers" data-hi="हिन्दी + English जवाब"></span></li><li>✓ <span data-en="Free setup" data-hi="सेटअप मुफ़्त"></span></li></ul>\n<a href="/my" data-en="Start Free Trial" data-hi="मुफ़्त ट्रायल शुरू करें"></a></div>\n<div class="plan hot"><b data-en="Yearly — 3 Months Free ⭐" data-hi="सालाना — 3 महीने मुफ़्त ⭐"></b><div class="amt">₹8,991</div><small data-en="per year" data-hi="पूरे साल"></small>\n<ul><li>✓ <span data-en="3,000 questions / month" data-hi="3,000 सवाल / महीना"></span></li><li>✓ <span data-en="Hindi + English answers" data-hi="हिन्दी + English जवाब"></span></li><li>✓ <span data-en="Free setup" data-hi="सेटअप मुफ़्त"></span></li></ul>\n<a href="/my" data-en="Start Free Trial" data-hi="मुफ़्त ट्रायल शुरू करें"></a></div>\n</div></div>\n<footer><div><a href="/about">About</a><a href="/pricing">Pricing</a><a href="/contact">Contact</a><a href="/terms">Terms</a><a href="/privacy">Privacy</a><a href="/refund">Refund</a><a href="/cancellation">Cancellation</a></div>\n<div data-en="Madhuri Chatbot — made for Indian store owners" data-hi="माधुरी चैटबॉट — भारतीय दुकानदारों के लिए बनाया गया"></div></footer>\n<script>\nfunction setLang(l){localStorage.setItem(\'madhuriLang\',l);apply(l);document.getElementById(\'popup\').style.display=\'none\';}\nfunction apply(l){document.querySelectorAll(\'[data-en]\').forEach(function(e){e.textContent=e.getAttribute(\'data-\'+l);});\ndocument.getElementById(\'btnEn\').className=l==\'en\'?\'on\':\'\';document.getElementById(\'btnHi\').className=l==\'hi\'?\'on\':\'\';startDemo(l);}\nvar saved=localStorage.getItem(\'madhuriLang\');\nif(saved){apply(saved);}else{apply(\'en\');document.getElementById(\'popup\').style.display=\'flex\';}\nvar timer;\nfunction startDemo(l){clearTimeout(timer);var box=document.getElementById(\'demoChat\');box.innerHTML=\'\';\nvar msgs=l==\'hi\'?[[\'c\',\'भैया, जेल कितने का है?\'],[\'m\',\'नमस्ते! मैं माधुरी बोल रही हूँ। जेल ₹299 में घर पहुँचेगा, डिलीवरी मुफ़्त है।\'],[\'c\',\'COD है क्या?\'],[\'m\',\'हाँ, ₹29 अभी और ₹320 डिलीवरी पर। ऑर्डर करूँ?\']]\n:[[\'c\',\'Hi, what is the price of the gel?\'],[\'m\',\'Hello! I am Madhuri. The gel is ₹299 delivered to your home, with free delivery.\'],[\'c\',\'Is COD available?\'],[\'m\',\'Yes, ₹29 now and ₹320 on delivery. Shall I place your order?\']];\nvar i=0;function step(){if(i>=msgs.length){timer=setTimeout(function(){startDemo(l);},4500);return;}\nvar d=document.createElement(\'div\');d.className=\'msg \'+msgs[i][0];d.textContent=\'typing...\';box.appendChild(d);\nvar t=msgs[i][1];setTimeout(function(){d.textContent=t;},650);i++;timer=setTimeout(step,1550);}step();}\n</script></body></html>\n'
            body=html.encode(); self.send_response(200); self.send_header("Content-Type","text/html"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body); return
        if self.path in ("/privacy","/terms","/refund","/contact","/about","/pricing","/cancellation","/shipping"):
            foot="<hr><p><a href=/about>About Us</a> | <a href=/pricing>Pricing</a> | <a href=/contact>Contact Us</a> | <a href=/terms>Terms & Conditions</a> | <a href=/privacy>Privacy Policy</a> | <a href=/refund>Refund Policy</a> | <a href=/cancellation>Cancellation Policy</a></p><p>Madhuri Chatbot by Gautam Bairagi, India. Email: jhakaas1500@gmail.com</p>"
            pages={"/privacy":"<h1>Privacy Policy</h1><p>Madhuri Chatbot client ki website ki jaankari, naam, WhatsApp number aur customer ke sawal sirf service dene aur jawab dene ke liye istemal karta hai. Data becha nahi jata. Payment Razorpay ke dwara surakshit roop se liya jata hai, card details hamare paas store nahi hoti.</p>",
            "/terms":"<h1>Terms & Conditions</h1><p>Madhuri Chatbot ek AI chatbot service hai jo client ki website padhkar customer ke sawalon ke jawab deti hai. Service Rs.999/month (3,000 sawal) ya Rs.8,991/year hai. 3 din / 200 sawal free trial hai. Trial ke baad payment na ho to service band ho jayegi. Galat istemal par service band ho sakti hai.</p>",
            "/refund":"<h1>Refund Policy</h1><p>Payment ke 7 din ke andar agar service kaam na kare to jhakaas1500@gmail.com par sampark karein. Approved refund 5-7 working days me usi payment method me wapas bheja jayega.</p>",
            "/cancellation":"<h1>Cancellation Policy</h1><p>Client kabhi bhi panel se service band kar sakta hai ya email karke subscription cancel kar sakta hai. Cancel karne par agle month se auto-debit band ho jayega.</p>",
            "/shipping":"<h1>Delivery Policy</h1><p>Ye ek digital service hai. Payment ke turant baad service panel me activate ho jati hai, koi physical delivery nahi hoti.</p>",
            "/about":"<h1>About Us</h1><p>Madhuri Chatbot Gautam Bairagi dwara chalayi jaane wali ek Hindi AI chatbot service hai. Ye client ki website padhkar unke customers ke sawalon ke jawab 24 ghante Hindi me deti hai. Shopify, WordPress, WooCommerce aur WhatsApp par lag sakti hai.</p>",
            "/pricing":"<h1>Pricing</h1><p><b>Monthly Basic: Rs.999/month</b> — 3,000 sawal per month.</p><p><b>Yearly: Rs.8,991/year</b> — 3 mahine free, 3,000 sawal per month.</p><p>3 din / 200 sawal free trial. Setup free.</p>",
            "/contact":"<h1>Contact Us</h1><p>Madhuri Chatbot<br>Owner: Gautam Bairagi<br>Email: jhakaas1500@gmail.com<br>India</p><p>Support ke liye email karein, 24-48 ghante me jawab milega.</p>"}
            html="<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><body style='font-family:sans-serif;max-width:640px;margin:0 auto;padding:20px'>"+pages[self.path]+foot+"</body>"
            body=html.encode(); self.send_response(200); self.send_header("Content-Type","text/html"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body); return
        if self.path == "/gautam-panel-9x7":
            html = """<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'>
            <meta charset='utf-8'><title>माधुरी — Developer Panel</title>
            <body style='font-family:sans-serif;max-width:560px;margin:0 auto;padding:16px;background:#ECE5DD;color:#075E54'>
            <h2 style='margin:6px 0'>💬 माधुरी — Developer Panel</h2>
            <input id=search oninput=render() placeholder='🔍 दुकान का नाम खोजें...' style='width:100%;padding:13px;border:2px solid #25D366;border-radius:12px;box-sizing:border-box;font-size:15px;background:#fff'>
            <div id=stats style='display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:14px 0'></div>
            <h3>सारे Customer</h3><div id=list>Loading...</div>
            <h3>नया Client जोड़ें</h3>
            <input id=n placeholder='दुकान का नाम' style='width:100%;padding:12px;margin:5px 0;border:1px solid #ddd;border-radius:10px;box-sizing:border-box'>
            <input id=u placeholder='Website link https://...' style='width:100%;padding:12px;margin:5px 0;border:1px solid #ddd;border-radius:10px;box-sizing:border-box'>
            <input id=w placeholder='WhatsApp number' style='width:100%;padding:12px;margin:5px 0;border:1px solid #ddd;border-radius:10px;box-sizing:border-box'>
            <button onclick=add() style='width:100%;padding:13px;background:#075E54;color:#25D366;border:0;border-radius:10px;font-weight:700'>Client जोड़ें + Code बनाएँ</button>
            <pre id=out style='white-space:pre-wrap;background:#fff;padding:12px;border-radius:10px'></pre>
            <script>
            let sites=[];
            function daysLeft(x){if(!x.expiry)return 999;return Math.ceil((new Date(x.expiry)-new Date())/86400000);}
            function card(t,n,c){return '<div style="background:#fff;border-radius:12px;padding:14px;text-align:center;box-shadow:0 2px 8px rgba(0,0,0,.06)"><div style="font-size:26px;font-weight:800;color:'+c+'">'+n+'</div><div style="font-size:13px;color:#666">'+t+'</div></div>';}
            function render(){let q=document.getElementById('search').value.toLowerCase();
            let act=sites.filter(x=>x.active&&daysLeft(x)>0).length;
            let freeRun=sites.filter(x=>daysLeft(x)>=0&&daysLeft(x)<=3).length;
            let soon=sites.filter(x=>daysLeft(x)>=0&&daysLeft(x)<=7).length;
            let over=sites.filter(x=>daysLeft(x)<0).length;
            let today=new Date().toISOString().slice(0,10);
            let joinedToday=sites.filter(x=>x.joined==today).length;
            document.getElementById('stats').innerHTML=card('कुल Customer',sites.length,'#075E54')+card('Active हैं',act,'#1a9e4b')+card('Free trial चल रहा',freeRun,'#1a9e4b')+card('7 दिन में plan खत्म',soon,'#e08a00')+card('Plan खत्म हो गया',over,'#d33')+card('आज जुड़े',joinedToday,'#075E54')+card('कुल सवाल',sites.reduce((a,x)=>a+(x.used||0),0),'#075E54');
            let list=sites.filter(x=>x.name.toLowerCase().includes(q)).sort((a,b)=>(b.name.toLowerCase().startsWith(q)-a.name.toLowerCase().startsWith(q)));
            document.getElementById('list').innerHTML=list.map(x=>{let d=daysLeft(x);
            return '<div style="background:#fff;border-radius:12px;padding:13px;margin:8px 0;box-shadow:0 2px 8px rgba(0,0,0,.06)"><b style="font-size:16px">'+x.name+'</b> '+(x.active&&d>0?'🟢 Active':'🔴 बंद')
            +'<br>सवाल: '+x.used+' / '+x.limit+'<br>WhatsApp: '+x.whatsapp+'<br>Password: '+x.password
            +'<br>Plan: '+(x.expiry?x.expiry+' तक ('+(d<0?'खत्म हो गया':d+' दिन बचे')+')':'—')+'</div>';}).join('')||'कोई customer नहीं मिला';}
            async function add(){document.getElementById('out').textContent='रुकिए... website पढ़ रही हूँ, 30-60 second लग सकते हैं';try{let n=document.getElementById('n').value,u=document.getElementById('u').value,w=document.getElementById('w').value;
            let id=n.toLowerCase().replace(/[^a-z0-9]+/g,'-');
            let r=await fetch('/register',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({site_id:id,name:n,whatsapp:w,url:u})});
            let d=await r.json();
            document.getElementById('out').textContent = d.ok ? ('हो गया! ये code client की website में लगाएँ: <script>window.AI_CHAT={siteId:"'+id+'",name:"'+n+'"};<\/script> <script src="'+location.origin+'/widget.js"><\/script>') : ('गलती: '+JSON.stringify(d));
            load();}catch(e){document.getElementById('out').textContent='गलती: '+e.message;}}
            function load(){fetch('/admin/sites').then(r=>r.json()).then(d=>{sites=d.sites;render();});}
            load();
            </script>"""
            body=html.encode(); self.send_response(200); self.send_header("Content-Type","text/html"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body); return

        if self.path.startswith("/my"):
            html = """<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'>
            <meta charset='utf-8'><title>माधुरी — मेरा Panel</title>
            <style>*{box-sizing:border-box}html,body{overflow-x:hidden;max-width:100%}body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:linear-gradient(160deg,#064e46,#075E54 55%,#0a7a5c);min-height:100vh;color:#14201a;padding:20px 14px 40px}#loginPage{max-width:440px;margin:24px auto;background:#fff;border-radius:24px;padding:28px 24px;box-shadow:0 24px 60px rgba(0,0,0,.35)}#loginPage h2{font-size:28px;margin:0 0 8px;color:#075E54;text-align:center}#loginPage p{color:#5a6b62;line-height:1.55;text-align:center}#loginPage input{width:100%;padding:15px 16px;margin:7px 0;border:1.5px solid #dfe7e2;border-radius:14px;font-size:16px;background:#f7faf8;outline:none}#loginPage input:focus{border-color:#25D366;background:#fff;box-shadow:0 0 0 4px rgba(37,211,102,.18)}#signupBox button,#loginBox button{width:100%;padding:16px;background:#25D366!important;color:#053b34!important;border:0;border-radius:14px;font-weight:900;font-size:16px;margin-top:10px;cursor:pointer;box-shadow:0 10px 24px rgba(37,211,102,.35)}#tabS,#tabL{border-radius:999px!important;padding:13px!important;cursor:pointer}#homePage{max-width:520px;margin:0 auto;background:rgba(255,255,255,.96);border-radius:24px;padding:20px;box-shadow:0 24px 60px rgba(0,0,0,.3)}@media(max-width:767px){#loginPage{margin:8px auto;padding:24px 18px}}@media(max-width:599px){.premium{flex-direction:column!important;text-align:center;gap:14px}.premiumRight{border-left:0!important;border-top:1px solid rgba(255,255,255,.4);padding-left:0!important;padding-top:14px;text-align:center!important;width:100%}#homePage{padding:14px}#homePage *{min-width:0;white-space:normal;overflow-wrap:anywhere}#homePage img{width:100%;max-width:240px;height:auto}}</style>
            <body>
            <div id=loginPage>
            <h2>💬 माधुरी Chatbot</h2>
            <p>आपकी website पर 24 घंटे customer के सवालों के जवाब — <b>3 दिन बिल्कुल free</b>, 200 सवाल तक।</p>
            <div style='display:flex;gap:8px;margin:12px 0'>
            <button id=tabS onclick=tab(1) style='flex:1;padding:12px;border:0;border-radius:10px;background:#075E54;color:#25D366;font-weight:700'>नया account बनाएँ</button>
            <button id=tabL onclick=tab(0) style='flex:1;padding:12px;border:0;border-radius:10px;background:#eee;color:#075E54;font-weight:700'>Login करें</button></div>
            <div id=signupBox>
            <input id=sn placeholder='आपका पूरा नाम' style='width:100%;padding:13px;margin:6px 0;border:1px solid #ddd;border-radius:10px;box-sizing:border-box'>
            <input id=sw placeholder='WhatsApp number' style='width:100%;padding:13px;margin:6px 0;border:1px solid #ddd;border-radius:10px;box-sizing:border-box'>
            <input id=ss placeholder='Website / Store का नाम' style='width:100%;padding:13px;margin:6px 0;border:1px solid #ddd;border-radius:10px;box-sizing:border-box'>
            <input id=su placeholder='Website link https://...' style='width:100%;padding:13px;margin:6px 0;border:1px solid #ddd;border-radius:10px;box-sizing:border-box'>
            <input id=sp type=password inputmode=numeric maxlength=6 placeholder='6 अंक का password बनाएँ' style='width:100%;padding:13px;margin:6px 0;border:1px solid #ddd;border-radius:10px;box-sizing:border-box'>
            <button onclick=signup() style='width:100%;padding:14px;background:#075E54;color:#25D366;border:0;border-radius:10px;font-weight:700'>3 दिन free शुरू करें</button>
            <p id=serr style='color:#d33'></p></div>
            <div id=loginBox style='display:none'>
            <p>अपना WhatsApp number और password डालें।</p>
            <input id=w placeholder='WhatsApp number' style='width:100%;padding:13px;margin:6px 0;border:1px solid #ddd;border-radius:10px;box-sizing:border-box'>
            <input id=p type=password inputmode=numeric maxlength=6 placeholder='6 अंक का password (पहली बार नया बनाएँ)' style='width:100%;padding:13px;margin:6px 0;border:1px solid #ddd;border-radius:10px;box-sizing:border-box'>
            <button onclick=login() style='width:100%;padding:14px;background:#075E54;color:#25D366;border:0;border-radius:10px;font-weight:700'>Panel खोलें</button>
            <p id=err style='color:#d33'></p>
            </div></div>
            <div id=homePage style='display:none'></div>
            <script>
            let myId='',me=null;try{var savedMe=JSON.parse(localStorage.getItem('madhuriMe'));if(savedMe){myId=savedMe.site_id;me=savedMe;setTimeout(show,100);}}catch(e){}
            function tab(s){document.getElementById('signupBox').style.display=s?'block':'none';
            document.getElementById('loginBox').style.display=s?'none':'block';
            document.getElementById('tabS').style.background=s?'#075E54':'#eee';document.getElementById('tabS').style.color=s?'#25D366':'#075E54';
            document.getElementById('tabL').style.background=s?'#eee':'#075E54';document.getElementById('tabL').style.color=s?'#075E54':'#25D366';}
            async function signup(){document.getElementById('serr').textContent='रुकिए... आपकी website पढ़ रही हूँ';try{
            let r=await fetch('/signup',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
            name:document.getElementById('sn').value,whatsapp:document.getElementById('sw').value,
            store:document.getElementById('ss').value,url:document.getElementById('su').value,
            password:document.getElementById('sp').value})});
            let d=await r.json();
            if(!d.ok){document.getElementById('serr').textContent=d.msg||'गलती हो गई।';return;}
            myId=d.site_id;me=d;localStorage.setItem('madhuriMe',JSON.stringify(d));show();}catch(e){document.getElementById('serr').textContent='फिर से कोशिश करें — '+e;}}
            function card(t,n,c){return '<div style="background:#fff;border-radius:12px;padding:14px;text-align:center;box-shadow:0 2px 8px rgba(0,0,0,.06)"><div style="font-size:24px;font-weight:800;color:'+c+'">'+n+'</div><div style="font-size:12px;color:#666">'+t+'</div></div>';}
            async function login(){let w=document.getElementById('w').value.trim();
            let r=await fetch('/my-login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({whatsapp:w,password:document.getElementById('p').value})});
            let d=await r.json();
            if(!d.ok){document.getElementById('err').textContent=d.msg||'ये number नहीं मिला।';return;}
            myId=d.site_id;me=d;localStorage.setItem('madhuriMe',JSON.stringify(d));show();}
            function platformHTML(){
 return '<div style="background:#fff;border-radius:12px;padding:14px;margin:12px 0"><b>मेरी services</b><br><small>एक या ज़्यादा चुन सकते हैं — ऊपर से बदलें</small>'
 +'<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:10px">'
 +'<button onclick="showPlat(\\'shopify\\')" style="padding:14px;border-radius:10px;border:1px solid #ddd;background:#f4fbf4;font-weight:700"><img src=https://cdn.simpleicons.org/shopify/95BF47 style="width:48px;height:48px;object-fit:contain;display:block;margin:0 auto 8px"> Shopify</button>'
 +'<button onclick="showPlat(\\'wordpress\\')" style="padding:14px;border-radius:10px;border:1px solid #ddd;background:#f0f6fb;font-weight:700"><img src=https://cdn.simpleicons.org/wordpress/21759B style="width:48px;height:48px;object-fit:contain;display:block;margin:0 auto 8px"> WordPress</button>'
 +'<button onclick="showPlat(\\'woocommerce\\')" style="padding:14px;border-radius:10px;border:1px solid #ddd;background:#f7f0fb;font-weight:700"><img src=https://cdn.simpleicons.org/woocommerce/96588A style="width:48px;height:48px;object-fit:contain;display:block;margin:0 auto 8px"> WooCommerce</button>'
 +'<button onclick="showPlat(\\'whatsapp\\')" style="padding:14px;border-radius:10px;border:1px solid #ddd;background:#e9fbe9;font-weight:700"><img src=https://cdn.simpleicons.org/whatsapp/25D366 style="width:48px;height:48px;object-fit:contain;display:block;margin:0 auto 8px"> WhatsApp</button></div>'
 +'<div id="platBox" style="margin-top:12px"></div></div>';
}
function showPlat(p){
 var code='&lt;script&gt;window.AI_CHAT={siteId:"'+myId+'",name:"'+me.name+'"};&lt;/script&gt; &lt;script src="'+location.origin+'/widget.js"&gt;&lt;/script&gt;';
 var h='';
 if(p=='shopify') h='<b><img src=https://cdn.simpleicons.org/shopify/95BF47 style="width:48px;height:48px;object-fit:contain;display:block;margin:0 auto 8px"> Shopify पर लगाएँ</b><br><br>1. Shopify admin → Online Store → Customize<br>2. Add section → Custom Liquid<br>3. नीचे वाला code डालकर Save करें<pre style="white-space:pre-wrap;background:#f4f4f4;padding:10px;border-radius:8px;font-size:12px">'+code+'</pre>';
 if(p=='wordpress') h='<b><img src=https://cdn.simpleicons.org/wordpress/21759B style="width:48px;height:48px;object-fit:contain;display:block;margin:0 auto 8px"> WordPress पर लगाएँ</b><br><br>1. WordPress admin → Appearance → Theme File Editor<br>2. footer.php खोलें<br>3. &lt;/body&gt; से पहले ये code डालकर Update करें<pre style="white-space:pre-wrap;background:#f4f4f4;padding:10px;border-radius:8px;font-size:12px">'+code+'</pre><small>या Insert Headers and Footers plugin में Footer में डालें।</small>';
 if(p=='woocommerce') h='<b><img src=https://cdn.simpleicons.org/woocommerce/96588A style="width:48px;height:48px;object-fit:contain;display:block;margin:0 auto 8px"> WooCommerce पर लगाएँ</b><br><br>1. WordPress admin → Appearance → Theme File Editor<br>2. footer.php खोलें<br>3. &lt;/body&gt; से पहले ये code डालकर Save करें<pre style="white-space:pre-wrap;background:#f4f4f4;padding:10px;border-radius:8px;font-size:12px">'+code+'</pre><small>माधुरी आपकी दुकान के product और price पढ़कर जवाब देगी।</small>';
 if(p=='whatsapp') h='<b><img src=https://cdn.simpleicons.org/whatsapp/25D366 style="width:48px;height:48px;object-fit:contain;display:block;margin:0 auto 8px"> WhatsApp पर लगाएँ</b><br><br>1. एक अलग SIM number तैयार रखें जो WhatsApp पर न हो<br>2. Meta Business account बनाएँ<br>3. हमसे संपर्क करें — हम आपका number माधुरी से जोड़ देंगे<br>4. फिर customer WhatsApp पर पूछेगा, माधुरी वहीं जवाब देगी<br><br><small>WhatsApp setup में 1-2 दिन लगते हैं।</small>';
 document.getElementById('platBox').innerHTML=h;
}
function bell(){var d=document.getElementById('bellBox');d.style.display=d.style.display=='block'?'none':'block';} function teach(){var e=document.getElementById('t');e.scrollIntoView({behavior:'smooth'});e.focus();} function profile(){var d=document.getElementById('profBox');d.style.display=d.style.display=='block'?'none':'block';} function setLangPanel(l){localStorage.setItem('madhuriLang',l);alert('Language: '+l);} function logout(){if(confirm('Logout karein?')){localStorage.removeItem('madhuriMe');location.reload();}} function show(){document.getElementById('loginPage').style.display='none';
            let h=document.getElementById('homePage');h.style.display='block';
            let left=me.limit-me.used;let pct=Math.min(100,Math.round(me.used/me.limit*100));
            h.innerHTML='<div style="display:flex;align-items:center;gap:10px;margin-bottom:14px"><div style="width:52px;height:52px;border-radius:50%;background:#075E54;color:#fff;display:flex;align-items:center;justify-content:center;font-size:28px;font-weight:900">M</div><div style="flex:1"><b style="font-size:22px;color:#075E54">Madhuri</b><br><small style="color:#128C7E;font-size:15px">ChatBot AI</small></div><div id=bellBox style="display:none;position:absolute;right:70px;top:70px;background:#fff;border-radius:14px;padding:16px;box-shadow:0 12px 30px rgba(0,0,0,.2);z-index:9">No notifications yet</div><div id=profBox style="display:none;position:absolute;right:20px;top:70px;background:#fff;border-radius:14px;padding:16px;box-shadow:0 12px 30px rgba(0,0,0,.2);z-index:9"><button onclick=setLangPanel('hi') style="display:block;width:100%;padding:10px;margin:4px 0">Hindi</button><button onclick=setLangPanel('en') style="display:block;width:100%;padding:10px;margin:4px 0">English</button><button onclick=logout() style="display:block;width:100%;padding:10px;margin:4px 0;color:#d33">Logout</button></div><div onclick=bell() style="position:relative;font-size:26px;cursor:pointer">🔔<span style="position:absolute;top:-4px;right:-6px;background:#e33;color:#fff;border-radius:50%;font-size:11px;padding:2px 6px;font-weight:800"></span></div><div style="width:48px;height:48px;border-radius:50%;background:#075E54;color:#fff;display:flex;align-items:center;justify-content:center;font-size:22px;font-weight:800;cursor:pointer" onclick=profile()>'+me.name.charAt(0).toUpperCase()+'</div></div>'
            +'<div style="background:linear-gradient(120deg,#dff5e6,#b9ecc9);border-radius:20px;padding:22px;margin-bottom:18px"><h2 style="margin:0;color:#075E54;font-size:28px">Hello '+me.name+'!</h2><p style="color:#46685a;margin:6px 0 12px">Welcome back to Madhuri ChatBot</p><span style="background:#a8e6bc;color:#075E54;padding:8px 14px;border-radius:999px;font-weight:700">✓ Your account is '+(me.active?'active':'inactive')+'</span></div>'
            +'<div style="display:flex;justify-content:space-between;align-items:center;margin:16px 0 10px"><b style="font-size:20px">| Our Services</b><span style="color:#128C7E;font-weight:700;text-decoration:none">View All →</span></div><div id="svcBox" style="display:block">'+platformHTML()+'</div>'
            +'<div class=premium style="background:linear-gradient(120deg,#064e46,#0a7a5c);color:#fff;border-radius:20px;padding:20px;margin:16px 0;display:flex;justify-content:space-between;align-items:center;width:100%;max-width:100%;box-sizing:border-box"><div><div style="font-size:30px">👑</div><b style="font-size:20px">Premium Plan</b> <span style="background:#25D366;color:#053b34;padding:3px 10px;border-radius:999px;font-weight:800;font-size:12px">Active</span><br><small>Valid Till: '+(me.expiry||'—')+'</small></div><div class=premiumRight style="text-align:right;border-left:1px solid rgba(255,255,255,.4);padding-left:16px"><small>Balance</small><div style="font-size:28px;font-weight:900">₹999</div><div style="margin:10px 0"><button onclick=pay(999) style="background:#fff;color:#075E54;border:0;padding:10px 16px;border-radius:999px;font-weight:800;margin:4px">Monthly ₹999</button><button onclick=pay(8991) style="background:transparent;color:#fff;border:1.5px solid #fff;padding:10px 16px;border-radius:999px;font-weight:800;margin:4px">Yearly ₹8,991</button></div><button onclick=pay(999) style="background:transparent;color:#fff;border:1.5px solid #fff;padding:8px 18px;border-radius:999px;font-weight:700">Recharge</button><div id=paybox></div></div></div>'
            +'<div style="background:#fff;border-radius:18px;padding:18px;display:flex;justify-content:space-between;align-items:center;box-shadow:0 4px 16px rgba(0,0,0,.07);margin:14px 0"><div><b style="font-size:18px">📖 Madhuri ko Sikhaye</b><br><small style="color:#666">Use Madhuri ChatBot effectively</small></div><button onclick=teach() style="background:#075E54;color:#fff;border:0;padding:13px 18px;border-radius:999px;font-weight:800;cursor:pointer">Start Learning →</button></div>'
            +'<div style="display:flex;justify-content:space-between;align-items:center;margin:16px 0 10px"><b style="font-size:20px">| Usage Overview</b><span style="color:#128C7E;font-weight:700">View Details →</span></div>'
            +'<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;margin:12px 0">'
            +card('Messages Used',me.used,'#075E54')+card('Credits Left',left,'#075E54')+card('Plan Expiry',me.expiry||'—','#075E54')+'</div>'
            +'<div style="background:#fff;border-radius:12px;padding:14px;display:flex;justify-content:space-between;align-items:center"><b>माधुरी '+(me.active?'🟢 चालू है':'🔴 बंद है')+'</b><button onclick=toggle() style="padding:10px 18px;border:0;border-radius:999px;font-weight:700;background:'+(me.active?'#d33':'#1a9e4b')+';color:#fff">'+(me.active?'बंद करें':'चालू करें')+'</button></div>'
            +'<h3>माधुरी को सिखाएँ</h3><textarea id=t placeholder="जो सिखाना है यहाँ लिखें" style="width:100%;padding:12px;height:90px;border:1px solid #ddd;border-radius:10px;box-sizing:border-box"></textarea>'
            +'<button onclick=train() style="width:100%;padding:13px;background:#075E54;color:#25D366;border:0;border-radius:10px;font-weight:700;margin-top:8px">सिखाएँ</button><p id=msg></p>'
            +'<h3>सिखाया हुआ (History)</h3><div id=hist>Loading...</div>';loadHist();}
            async function pay(amt){document.getElementById('paybox').innerHTML='<br>रुकिए...';
            let r=await fetch('/pay-link',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({site_id:myId,amount:amt})});
            let d=await r.json();
            if(d.url){document.getElementById('paybox').innerHTML='<br><img src="https://api.qrserver.com/v1/create-qr-code/?size=200x200&data='+encodeURIComponent(d.url)+'" style="border-radius:10px;background:#fff;padding:8px"><br>QR scan करके ₹'+amt+' pay करें<br><a href="'+d.url+'" target=_blank style="color:#25D366;font-weight:700">या यहाँ दबाकर pay करें</a><br><small>Payment के बाद माधुरी चालू हो जाएगी</small>';}
            else{document.getElementById('paybox').innerHTML='<br>अभी payment नहीं हो पा रहा, थोड़ी देर में कोशिश करें।';}}
            async function toggle(){let r=await fetch('/my-toggle',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({site_id:myId,active:!me.active})});
            let d=await r.json();if(d.ok){me.active=d.active;show();}}
            async function loadHist(){let r=await fetch('/history',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({site_id:myId})});
            let d=await r.json();let h=d.history||[];
            document.getElementById('hist').innerHTML=h.length?h.map((x,i)=>'<div style="background:#fff;border-radius:12px;padding:12px;margin:8px 0"><div style="font-size:12px;color:#888">'+x.date+' को सिखाया</div><div id=h'+i+'>'+x.text+'</div><button onclick=editH('+i+') style="margin-top:8px;padding:8px 14px;border:0;border-radius:999px;background:#075E54;color:#25D366;font-weight:700">✏️ Edit</button> <button onclick=delH('+i+') style="margin-top:8px;padding:8px 14px;border:0;border-radius:999px;background:#eee;color:#d33;font-weight:700">हटाएँ</button></div>').join(''):'अभी कुछ नहीं सिखाया।';}
            async function editH(i){let old=document.getElementById('h'+i).textContent;let t=prompt('बदलकर लिखें:',old);if(t===null)return;
            await fetch('/history-edit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({site_id:myId,index:i,text:t})});loadHist();}
            async function delH(i){if(!confirm('ये सिखाया हुआ हटाएँ?'))return;
            await fetch('/history-edit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({site_id:myId,index:i,delete:true})});loadHist();}
            async function train(){let t=document.getElementById('t').value;
            let r=await fetch('/train',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({site_id:myId,text:t})});
            let d=await r.json();document.getElementById('msg').textContent=d.ok?'हो गया! माधुरी सीख गई।':'गलती हो गई, फिर कोशिश करें।';if(d.ok){document.getElementById('t').value='';loadHist();}}
            </script>"""
            body=html.encode(); self.send_response(200); self.send_header("Content-Type","text/html"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body); return
        if self.path == "/db-check":
            rows=sb("GET","sites?select=id")
            return self._json({"sb_url_set":bool(SB_URL),"sb_key_set":bool(SB_KEY),"rows":rows,"sites_in_memory":list(SITES.keys())})
        if self.path == "/admin/sites":
            out=[{"site_id":k,"name":v.get("name"),"whatsapp":v.get("whatsapp"),"active":v.get("active",True),"used":v.get("used",0),"limit":v.get("limit",3000),"password":v.get("password","—"),"joined":v.get("joined",""),"expiry":v.get("expiry","")} for k,v in SITES.items()]
            return self._json({"sites":out})
        if self.path == "/widget.js":
            try: body = open(os.path.join(os.path.dirname(__file__), "widget.js"), "rb").read()
            except Exception: body = b"// widget missing"
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers(); self.wfile.write(body); return
        self._json({"ok": True, "service": "ai-chatbot", "key_set": bool(KEY)})
    def do_HEAD(self):
        self.send_response(200); self.end_headers()
    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if self.path == "/my-login":
            pw = str(data.get("password",""))
            if len(pw) != 6 or not pw.isdigit():
                return self._json({"ok":False,"msg":"6 ank ka password dalen."})
            for k,v in SITES.items():
                if "".join(c for c in str(v.get("whatsapp","")) if c.isdigit())[-10:] == "".join(c for c in str(data.get("whatsapp","")) if c.isdigit())[-10:] and data.get("whatsapp"):
                    if not v.get("password"):
                        v["password"] = pw
                    elif v["password"] != pw:
                        v["fails"]=v.get("fails",0)+1
                        if v["fails"]>=5: return self._json({"ok":False,"msg":"Bahut baar galat password. Thodi der baad try karein."})
                        return self._json({"ok":False,"msg":"Password galat hai."})
                    v["fails"]=0
                    return self._json({"ok":True,"site_id":k,"name":v.get("name"),"active":v.get("active",True),"used":v.get("used",0),"limit":v.get("limit",3000),"words":v.get("words",0),"expiry":v.get("expiry","")})
            return self._json({"ok":False,"msg":"Ye number nahi mila."})
        if self.path == "/reset-password":
            return self._json({"ok":False,"msg":"Password bhool gaye to support par email karein: jhakaas1500@gmail.com"})
        if self.path == "/reset-password-old":
            num=str(data.get("whatsapp",""))[-10:]; pw=str(data.get("password",""))
            if len(pw)!=6 or not pw.isdigit(): return self._json({"error":"6 ank ka naya password dalen."})
            for sid,site in SITES.items():
                if str(site.get("whatsapp",""))[-10:]==num:
                    site["password"]=pw; save_site(sid); return self._json({"ok":True})
            return self._json({"error":"Ye number nahi mila."})
        if self.path == "/admin-extend":
            site=SITES.get(data.get("site_id"))
            if site:
                import datetime as _d
                exp=_d.date.fromisoformat(site.get("expiry",_d.date.today().isoformat()))
                site["expiry"]=(max(exp,_d.date.today())+_d.timedelta(days=30)).isoformat()
                site["limit"]=3000; site["trial"]=False; save_site(data.get("site_id"))
                return self._json({"ok":True,"expiry":site["expiry"]})
            return self._json({"ok":False})
        if self.path == "/my-toggle":
            site = SITES.get(data.get("site_id"))
            if not site: return self._json({"ok":False})
            site["active"] = bool(data.get("active"))
            return self._json({"ok":True,"active":site["active"]})
        if self.path == "/signup":
            name=str(data.get("name","")).strip(); store=str(data.get("store","")).strip()
            wa="".join(c for c in str(data.get("whatsapp","")) if c.isdigit())[-10:]; url=str(data.get("url","")).strip(); pw=str(data.get("password",""))
            if not name or not store or not wa or not url or len(pw)!=6 or not pw.isdigit():
                return self._json({"ok":False,"msg":"सभी जानकारी भरें, password 6 अंक का रखें।"})
            for _k,_v in SITES.items():
                if "".join(c for c in str(_v.get("whatsapp","")) if c.isdigit())[-10:]==wa:
                    return self._json({"ok":False,"msg":"Ye number pehle se registered hai. Upar Login karein dabakar isi number aur password se login karein."})
            sid = re.sub(r"[^a-z0-9]+","-",store.lower()).strip("-") or "store"
            SITES[sid] = {"name": store, "owner": name, "whatsapp": wa, "password": pw,
                          "joined": datetime.date.today().isoformat(),
                          "expiry": (datetime.date.today()+datetime.timedelta(days=3)).isoformat(), "trial": True, "limit": 200,
                          "knowledge": fetch_text(url)}
            save_site(sid)
            return self._json({"ok":True,"site_id":sid,"name":store,"active":True,"used":0,"limit":200,"words":0,
                              "expiry":SITES[sid]["expiry"]})
        if self.path == "/razorpay-webhook":
            try:
                ent=data.get("payload",{}).get("payment_link",{}).get("entity",{})
                sid=(ent.get("notes") or {}).get("site_id","") or ent.get("reference_id","").rsplit("-",1)[0]; amt=int(ent.get("amount",0))//100
                site=SITES.get(sid)
                if site and data.get("event")=="payment_link.paid":
                    import datetime as _d
                    days=365 if amt>1000 else 30
                    exp=_d.date.fromisoformat(site.get("expiry",_d.date.today().isoformat()))
                    site["expiry"]=(max(exp,_d.date.today())+_d.timedelta(days=days)).isoformat()
                    site["limit"]=3000; site["used"]=0; site["trial"]=False; site["active"]=True; save_site(sid)
            except Exception as e: print("webhook",e)
            return self._json({"ok":True})
        if self.path == "/pay-link":
            site = SITES.get(data.get("site_id"))
            amt = int(data.get("amount", 999))
            key = os.environ.get("RAZORPAY_KEY_ID",""); sec = os.environ.get("RAZORPAY_KEY_SECRET","")
            if not key or not sec:
                return self._json({"ok":False,"msg":"gateway not set"})
            import base64
            body = json.dumps({"amount": amt*100, "currency":"INR",
                "reference_id": str(data.get("site_id",""))+"-"+str(int(__import__("time").time())), "notes": {"site_id": str(data.get("site_id",""))}, "description": "Madhuri Chatbot " + ("Yearly" if amt>1000 else "Monthly Basic"),
                "customer": {"name": site.get("name","") if site else "", "contact": site.get("whatsapp","") if site else ""},
                "notify": {"sms": False, "email": False}}).encode()
            req = urllib.request.Request("https://api.razorpay.com/v1/payment_links", data=body,
                headers={"Content-Type":"application/json",
                         "Authorization":"Basic "+base64.b64encode((key+":"+sec).encode()).decode()})
            try:
                with urllib.request.urlopen(req, timeout=20) as r:
                    d = json.loads(r.read())
                return self._json({"ok":True,"url":d.get("short_url","")})
            except Exception as e:
                return self._json({"ok":False,"msg":str(e)[:200]})
        if self.path == "/history":
            site = SITES.get(data.get("site_id"))
            if not site: return self._json({"ok":False})
            return self._json({"ok":True,"history":site.get("history",[])})
        if self.path == "/history-edit":
            site = SITES.get(data.get("site_id"))
            if not site: return self._json({"ok":False})
            i = int(data.get("index",-1))
            if 0 <= i < len(site.get("history",[])):
                if data.get("delete"): site["history"].pop(i)
                else: site["history"][i]["text"] = str(data.get("text",""))[:5000]
                rebuild(site)
            return self._json({"ok":True,"history":site.get("history",[])})
        if self.path == "/train":  # {site_id, text}
            site = SITES.get(data.get("site_id"))
            if not site: return self._json({"error": "site not registered"}, 404)
            site.setdefault("history", []).append({"text": str(data.get("text",""))[:5000], "date": datetime.date.today().isoformat()})
            rebuild(site)
            return self._json({"ok": True, "history": site["history"]})
        if self.path == "/admin/toggle":  # {site_id, active, token}
            if data.get("token") != os.environ.get("ADMIN_TOKEN", "") or not os.environ.get("ADMIN_TOKEN"):
                return self._json({"error": "unauthorized"}, 401)
            site = SITES.get(data.get("site_id"))
            if not site: return self._json({"error": "site not registered"}, 404)
            site["active"] = bool(data.get("active"))
            return self._json({"ok": True, "site_id": data["site_id"], "active": site["active"]})
        if self.path == "/register":  # {site_id,name,whatsapp,url}
            SITES[data["site_id"]] = {"name": data["name"], "whatsapp": data["whatsapp"],
                                      "joined": datetime.date.today().isoformat(),
                                      "expiry": (datetime.date.today()+datetime.timedelta(days=3)).isoformat(), "trial": True, "limit": 200,
                                      "knowledge": fetch_text(data["url"])}
            return self._json({"ok": True, "chars": len(SITES[data["site_id"]]["knowledge"])})
        if self.path == "/chat":  # {site_id,question}
            import time as _t
            ip=self.client_address[0]; now=_t.time()
            RATE[ip]=[x for x in RATE.get(ip,[]) if now-x<60]
            if len(RATE[ip])>=30: return self._json({"answer":"थोड़ा रुककर फिर पूछिए।"},429)
            RATE[ip].append(now)
            site = SITES.get(data.get("site_id"))
            if not site: return self._json({"error": "site not registered"}, 404)
            m=datetime.date.today().strftime("%Y-%m")
            if site.get("month")!=m: site["month"]=m; site["used"]=0; site["words"]=0
            site["used"] = site.get("used", 0) + 1
            if site["used"] > site.get("limit", 2500):
                return self._json({"answer": "Namaste! Is mahine ke sawal pure ho gaye hain. Kripya WhatsApp " + site.get("whatsapp","") + " par message kijiye."})
            if site.get("expiry") and datetime.date.today().isoformat() > site["expiry"]:
                return self._json({"answer": "नमस्ते! अभी chat बंद है।"})
            if not site.get("active", True):
                return self._json({"answer": "Namaste! Abhi chat band hai. Kripya WhatsApp " + site.get("whatsapp","") + " par message kijiye, wahi se jawab milega."})
            try:
                ans = ask_ai(site, data["question"])
                site["words"] = site.get("words",0) + len(str(data["question"]).split()) + len(ans.split())
                return self._json({"answer": ans})
            except Exception as e:
                return self._json({"error": str(e)[:300]}, 500)
        self._json({"error": "not found"}, 404)


# Default site: Yaade Studio (demo client)
SITES["yaade-studio"] = {
    "name": "Yaade Studio", "whatsapp": "9111647675",
    "knowledge": """Yaade Studio personalized photo frame bechta hai. Sizes: 8x10 Rs299, 10x14 Rs399, 12x18 Rs549.
    Delivery poore India me FREE, 4-7 din. COD available: Rs99 advance UPI, baki delivery par.
    Photo order ke baad website par diye WhatsApp button se bhejni hai, number kabhi nahi dena, preview confirm ke baad print hota hai.
    Gift wrap Rs79, message card Rs29. Occasions: anniversary, birthday, new born baby, family collage, newspaper frame.
    Personalized hai isliye return nahi, print/delivery me galti ho to theek karke denge."""
}


load_sites()
if __name__ == "__main__":
    print("Chatbot server on :8787, key set:", bool(KEY))
    HTTPServer(("0.0.0.0", int(os.environ.get("PORT", 8787))), H).serve_forever()


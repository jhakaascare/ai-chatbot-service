# AI Website Chatbot server - reads a website, answers with Gemini
# Run: GEMINI_API_KEY=xxx python3 server.py  (port 8787)
import os, json, re, urllib.request, datetime
from http.server import BaseHTTPRequestHandler, HTTPServer

KEY = os.environ.get("GEMINI_API_KEY", "")
MODEL = "gemini-3.5-flash-lite"
SITES = {}  # site_id -> {name, whatsapp, knowledge}

SB_URL=os.environ.get("SUPABASE_URL",""); SB_KEY=os.environ.get("SUPABASE_KEY","")
def sb(method,path,data=None):
    if not SB_URL or not SB_KEY: return None
    req=urllib.request.Request(SB_URL+"/rest/v1/"+path,method=method,
      data=json.dumps(data).encode() if data is not None else None,
      headers={"apikey":SB_KEY,"Authorization":"Bearer "+SB_KEY,"Content-Type":"application/json","Prefer":"resolution=merge-duplicates"})
    try: return json.loads(urllib.request.urlopen(req,timeout=15).read() or b"[]")
    except Exception: return None
def save_site(sid):
    site=SITES.get(sid)
    if site: sb("POST","sites",[{"id":sid,"data":site}])
def load_sites():
    rows=sb("GET","sites?select=id,data")
    if rows:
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
            html = """<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'>
            <meta charset='utf-8'><title>Madhuri Chatbot — पूरे हिंदुस्तान में सबसे सस्ता और किफ़ायती — हमसे किफ़ायती कोई नहीं!</title>
            <meta name=description content='Madhuri Chatbot आपकी पूरी website पढ़कर customer के हर सवाल का जवाब Hindi में देती है, 24 घंटे। 3 दिन free trial।'>
            <body style='font-family:sans-serif;max-width:560px;margin:0 auto;padding:0 16px 30px;background:#ECE5DD;color:#075E54'>
            <div style='background:#075E54;color:#fff;border-radius:0 0 20px 20px;padding:28px 20px;text-align:center;margin:0 -16px'>
            <div style='font-size:40px'>💬</div>
            <h1 style='margin:8px 0;color:#25D366'>Madhuri Chatbot</h1>
            <p style='margin:0;font-size:16px'>पूरे हिंदुस्तान में सबसे सस्ता और किफ़ायती — हमसे किफ़ायती कोई नहीं! — customer के हर सवाल का जवाब, Hindi में, 24 घंटे।</p>
            <a href='/my' style='display:inline-block;margin-top:18px;background:#25D366;color:#075E54;padding:14px 28px;border-radius:999px;font-weight:800;text-decoration:none'>3 दिन FREE शुरू करें</a>
            <p style='font-size:13px;color:#ccc;margin-top:10px'>कोई card नहीं चाहिए · 2 मिनट में setup</p></div>
            <div style='background:#ECE5DD;border-radius:16px;padding:16px;margin:16px 0'>
<div style='text-align:center;font-weight:800;margin-bottom:12px'>देखिए माधुरी कैसे बात करती है 👇</div>
<div style='background:#075E54;color:#fff;border-radius:12px 12px 0 0;padding:10px 14px;font-weight:700'>💬 माधुरी <small style='font-weight:400'>online</small></div><div id='demoChat' style='height:260px;overflow:hidden;background:#ECE5DD;padding:10px;border-radius:0 0 12px 12px'></div><div style='display:flex;gap:8px;margin-top:8px'><div style='flex:1;background:#fff;border-radius:999px;padding:10px 14px;color:#888;font-size:14px'>Message लिखें...</div><div style='background:#25D366;color:#fff;border-radius:50%;width:42px;height:42px;display:flex;align-items:center;justify-content:center;font-size:18px'>➤</div></div>
<script>
var msgs=[['c','भैया gel कितने का है?'],['m','नमस्ते! मैं माधुरी बोल रही हूँ। gel prepaid ₹299 में घर पहुँचेगा, delivery free है।'],['c','COD है क्या?'],['m','हाँ, ₹29 अभी और ₹320 delivery पर। order करूँ?']];
var i=0;function step(){if(i>=msgs.length){setTimeout(function(){document.getElementById('demoChat').innerHTML='';i=0;step();},4000);return;}
var d=document.createElement('div');var c=msgs[i][0]=='c';
d.style.cssText='max-width:80%;padding:10px 14px;border-radius:12px;margin:8px 0;font-size:14px;'+(c?'background:#fff;margin-right:auto':'background:#DCF8C6;margin-left:auto');
d.textContent='typing...';document.getElementById('demoChat').appendChild(d);var t=msgs[i][1];setTimeout(function(){d.textContent=t;},700);i++;setTimeout(step,1600);}
step();
</script></div><h2>माधुरी क्या करती है?</h2>
            <div style='background:#fff;border-radius:14px;padding:16px;margin:10px 0'>📖 <b>पूरी website पढ़ती है</b><br>Product, price, FAQ, delivery — सब याद करके जवाब देती है।</div>
            <div style='background:#fff;border-radius:14px;padding:16px;margin:10px 0'>🗣️ <b>Hindi में बात करती है</b><br>Customer जैसे पूछे, वैसे ही आसान Hindi में छोटा और सही जवाब।</div>
            <div style='background:#fff;border-radius:14px;padding:16px;margin:10px 0'>🌙 <b>24 घंटे चालू</b><br>रात को भी customer का सवाल नहीं छूटता, order नहीं रुकता।</div>
            <div style='background:#fff;border-radius:14px;padding:16px;margin:10px 0'>🎓 <b>आप सिखा सकते हैं</b><br>Price बदले या नया offer आए — panel से सिखा दीजिए, माधुरी वैसे ही बोलेगी।</div>
            <h2>कैसे लगाएँ?</h2>
            <div style='background:#fff;border-radius:14px;padding:16px;margin:10px 0'>
            <b>1.</b> Account बनाएँ — नाम, WhatsApp, website link<br><br>
            <b>2.</b> मिला हुआ code अपनी website के Custom Liquid में डालें<br><br>
            <b>3.</b> हो गया! माधुरी आपकी website पर आ जाएगी</div>
            <h2>Price</h2>
            <div style='display:grid;grid-template-columns:1fr 1fr;gap:10px'>
            <div style='background:#fff;border-radius:14px;padding:18px;text-align:center'><b>Monthly Basic</b><div style='font-size:28px;font-weight:800;margin:8px 0'>₹999</div><small>हर महीने<br>3000 सवाल</small></div>
            <div style='background:#075E54;color:#fff;border-radius:14px;padding:18px;text-align:center'><b style='color:#25D366'>Yearly ⭐</b><div style='font-size:28px;font-weight:800;margin:8px 0'>₹8,991</div><small>पूरे साल<br>3 महीने FREE</small></div></div>
            <a href='/my' style='display:block;text-align:center;margin-top:20px;background:#075E54;color:#25D366;padding:16px;border-radius:12px;font-weight:800;text-decoration:none'>अभी 3 दिन FREE शुरू करें</a>
            <p style='text-align:center;color:#888;font-size:13px;margin-top:16px'>Madhuri Chatbot · India के दुकानदारों के लिए बनाया गया</p>
            </body>"""
            body=html.encode(); self.send_response(200); self.send_header("Content-Type","text/html"); self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body); return
        if self.path in ("/privacy","/terms","/refund","/contact"):
            pages={"/privacy":"<h1>Privacy Policy</h1><p>Madhuri Chatbot client ki website ki jaankari aur customer ke sawal sirf jawab dene ke liye istemal karta hai. Data becha nahi jata.</p>",
            "/terms":"<h1>Terms</h1><p>Service ₹999/month ya ₹8,991/year hai. 3 din free trial. Galat istemal par service band ho sakti hai.</p>",
            "/refund":"<h1>Refund Policy</h1><p>Payment ke 7 din ke andar service kaam na kare to refund ke liye sampark karein.</p>",
            "/contact":"<h1>Contact</h1><p>Madhuri Chatbot — sampark ke liye apne panel se message karein.</p>"}
            html="<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'><meta charset=utf-8><body style='font-family:sans-serif;max-width:560px;margin:0 auto;padding:20px;background:#ECE5DD'>"+pages[self.path]+"</body>"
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
            <body style='font-family:sans-serif;max-width:520px;margin:0 auto;padding:16px;background:#ECE5DD;color:#075E54'>
            <div id=loginPage>
            <img src='data:image/jpeg;base64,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' style='width:90px;height:90px;border-radius:50%;object-fit:cover;border:3px solid #25D366'><h2>माधुरी Chatbot</h2>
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
            let myId='',me=null;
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
            myId=d.site_id;me=d;show();}catch(e){document.getElementById('serr').textContent='फिर से कोशिश करें — '+e;}}
            function card(t,n,c){return '<div style="background:#fff;border-radius:12px;padding:14px;text-align:center;box-shadow:0 2px 8px rgba(0,0,0,.06)"><div style="font-size:24px;font-weight:800;color:'+c+'">'+n+'</div><div style="font-size:12px;color:#666">'+t+'</div></div>';}
            async function login(){let w=document.getElementById('w').value.trim();
            let r=await fetch('/my-login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({whatsapp:w,password:document.getElementById('p').value})});
            let d=await r.json();
            if(!d.ok){document.getElementById('err').textContent=d.msg||'ये number नहीं मिला।';return;}
            myId=d.site_id;me=d;show();}
            function platformHTML(){
 return '<div style="background:#fff;border-radius:12px;padding:14px;margin:12px 0"><b>मेरी services</b><br><small>एक या ज़्यादा चुन सकते हैं — ऊपर से बदलें</small>'
 +'<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:10px">'
 +'<button onclick="showPlat(\\'shopify\\')" style="padding:14px;border-radius:10px;border:1px solid #ddd;background:#f4fbf4;font-weight:700"><img src=https://cdn.simpleicons.org/shopify/95BF47 width=20 style=vertical-align:middle> Shopify</button>'
 +'<button onclick="showPlat(\\'wordpress\\')" style="padding:14px;border-radius:10px;border:1px solid #ddd;background:#f0f6fb;font-weight:700"><img src=https://cdn.simpleicons.org/wordpress/21759B width=20 style=vertical-align:middle> WordPress</button>'
 +'<button onclick="showPlat(\\'woocommerce\\')" style="padding:14px;border-radius:10px;border:1px solid #ddd;background:#f7f0fb;font-weight:700"><img src=https://cdn.simpleicons.org/woocommerce/96588A width=20 style=vertical-align:middle> WooCommerce</button>'
 +'<button onclick="showPlat(\\'whatsapp\\')" style="padding:14px;border-radius:10px;border:1px solid #ddd;background:#e9fbe9;font-weight:700"><img src=https://cdn.simpleicons.org/whatsapp/25D366 width=20 style=vertical-align:middle> WhatsApp</button></div>'
 +'<div id="platBox" style="margin-top:12px"></div></div>';
}
function showPlat(p){
 var code='&lt;script&gt;window.AI_CHAT={siteId:"'+myId+'",name:"'+me.name+'"};&lt;/script&gt; &lt;script src="'+location.origin+'/widget.js"&gt;&lt;/script&gt;';
 var h='';
 if(p=='shopify') h='<b><img src=https://cdn.simpleicons.org/shopify/95BF47 width=20 style=vertical-align:middle> Shopify पर लगाएँ</b><br><br>1. Shopify admin → Online Store → Customize<br>2. Add section → Custom Liquid<br>3. नीचे वाला code डालकर Save करें<pre style="white-space:pre-wrap;background:#f4f4f4;padding:10px;border-radius:8px;font-size:12px">'+code+'</pre>';
 if(p=='wordpress') h='<b><img src=https://cdn.simpleicons.org/wordpress/21759B width=20 style=vertical-align:middle> WordPress पर लगाएँ</b><br><br>1. WordPress admin → Appearance → Theme File Editor<br>2. footer.php खोलें<br>3. &lt;/body&gt; से पहले ये code डालकर Update करें<pre style="white-space:pre-wrap;background:#f4f4f4;padding:10px;border-radius:8px;font-size:12px">'+code+'</pre><small>या Insert Headers and Footers plugin में Footer में डालें।</small>';
 if(p=='woocommerce') h='<b><img src=https://cdn.simpleicons.org/woocommerce/96588A width=20 style=vertical-align:middle> WooCommerce पर लगाएँ</b><br><br>1. WordPress admin → Appearance → Theme File Editor<br>2. footer.php खोलें<br>3. &lt;/body&gt; से पहले ये code डालकर Save करें<pre style="white-space:pre-wrap;background:#f4f4f4;padding:10px;border-radius:8px;font-size:12px">'+code+'</pre><small>माधुरी आपकी दुकान के product और price पढ़कर जवाब देगी।</small>';
 if(p=='whatsapp') h='<b><img src=https://cdn.simpleicons.org/whatsapp/25D366 width=20 style=vertical-align:middle> WhatsApp पर लगाएँ</b><br><br>1. एक अलग SIM number तैयार रखें जो WhatsApp पर न हो<br>2. Meta Business account बनाएँ<br>3. हमसे संपर्क करें — हम आपका number माधुरी से जोड़ देंगे<br>4. फिर customer WhatsApp पर पूछेगा, माधुरी वहीं जवाब देगी<br><br><small>WhatsApp setup में 1-2 दिन लगते हैं।</small>';
 document.getElementById('platBox').innerHTML=h;
}
function show(){document.getElementById('loginPage').style.display='none';
            let h=document.getElementById('homePage');h.style.display='block';
            let left=me.limit-me.used;let pct=Math.min(100,Math.round(me.used/me.limit*100));
            h.innerHTML='<div style="display:flex;justify-content:space-between;align-items:center"><h2>💬 '+me.name+'</h2><button onclick="document.getElementById(\\'svcBox\\').style.display=document.getElementById(\\'svcBox\\').style.display==\\'none\\'?\\'block\\':\\'none\\'" style="background:#075E54;color:#fff;border:0;padding:10px 14px;border-radius:999px;font-weight:700">⚙️ Service चुनें</button></div><div id="svcBox" style="display:none">'+platformHTML()+'</div>'
            +'<div style="background:#fff;border-radius:12px;padding:14px;display:flex;justify-content:space-between;align-items:center;box-shadow:0 2px 8px rgba(0,0,0,.06)"><b>माधुरी '+(me.active?'🟢 चालू है':'🔴 बंद है')+'</b>'
            +'<button onclick=toggle() style="padding:10px 18px;border:0;border-radius:999px;font-weight:700;background:'+(me.active?'#d33':'#1a9e4b')+';color:#fff">'+(me.active?'बंद करें':'चालू करें')+'</button></div>'
            +'<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:12px 0">'
            +card('सवाल हो गए',me.used,'#075E54')+card('सवाल बाकी',left,'#1a9e4b')
            +card('Plan खत्म',me.expiry||'—','#e08a00')+'</div>'
            +'<div style="background:#fff;border-radius:12px;padding:14px"><b>सवाल इस्तेमाल: '+pct+'%</b><div style="background:#eee;border-radius:999px;height:12px;margin-top:8px"><div style="background:#25D366;height:12px;border-radius:999px;width:'+pct+'%"></div></div></div>'
            +(function(){let d=me.expiry?Math.ceil((new Date(me.expiry)-new Date())/86400000):99;
            if(d>3)return '';
            return '<div style="background:#075E54;color:#fff;border-radius:12px;padding:16px;margin:12px 0;text-align:center"><b style="color:#25D366;font-size:17px">'
            +(d<0?'आपका free plan खत्म हो गया':'आपका free plan '+d+' दिन में खत्म होगा')
            +'</b><br>माधुरी को continue करने के लिए plan लें<br><br>'
            +'<button onclick=pay(999) style="width:100%;padding:14px;border:0;border-radius:10px;background:#25D366;color:#075E54;font-weight:800;margin:5px 0">Monthly Basic — ₹999/महीना</button>'
            +'<button onclick=pay(8991) style="width:100%;padding:14px;border:0;border-radius:10px;background:#fff;color:#075E54;font-weight:800;margin:5px 0">Yearly — ₹8,991/साल (3 महीने free)</button>'
            +'<div id=paybox></div></div>';})()
                        +'<h3>माधुरी को सिखाएँ</h3><textarea id=t placeholder="जो सिखाना है यहाँ लिखें, जैसे: delivery 3-5 दिन में होती है" style="width:100%;padding:12px;height:90px;border:1px solid #ddd;border-radius:10px;box-sizing:border-box"></textarea>'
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
            if pw in str(data.get("whatsapp","")):
                return self._json({"ok":False,"msg":"Password number se milta hai, dusra rakhein."})
            for k,v in SITES.items():
                if str(v.get("whatsapp",""))[-10:] == str(data.get("whatsapp",""))[-10:] and data.get("whatsapp"):
                    if not v.get("password"):
                        v["password"] = pw
                    elif v["password"] != pw:
                        v["fails"]=v.get("fails",0)+1
                        if v["fails"]>=5: return self._json({"ok":False,"msg":"Bahut baar galat password. Thodi der baad try karein."})
                        return self._json({"ok":False,"msg":"Password galat hai."})
                    return self._json({"ok":True,"site_id":k,"name":v.get("name"),"active":v.get("active",True),"used":v.get("used",0),"limit":v.get("limit",3000),"words":v.get("words",0),"expiry":v.get("expiry","")})
            return self._json({"ok":False,"msg":"Ye number nahi mila."})
        if self.path == "/reset-password":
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
            wa=str(data.get("whatsapp","")).strip(); url=str(data.get("url","")).strip(); pw=str(data.get("password",""))
            if not name or not store or not wa or not url or len(pw)!=6 or not pw.isdigit():
                return self._json({"ok":False,"msg":"सभी जानकारी भरें, password 6 अंक का रखें।"})
            sid = re.sub(r"[^a-z0-9]+","-",store.lower()).strip("-") or "store"
            SITES[sid] = {"name": store, "owner": name, "whatsapp": wa, "password": pw,
                          "joined": datetime.date.today().isoformat(),
                          "expiry": (datetime.date.today()+datetime.timedelta(days=3)).isoformat(), "trial": True, "limit": 200,
                          "knowledge": fetch_text(url)}
            save_site(sid)
            return self._json({"ok":True,"site_id":sid,"name":store,"active":True,"used":0,"limit":200,"words":0,
                              "expiry":SITES[sid]["expiry"]})
        if self.path == "/pay-link":
            site = SITES.get(data.get("site_id"))
            amt = int(data.get("amount", 999))
            key = os.environ.get("RAZORPAY_KEY_ID",""); sec = os.environ.get("RAZORPAY_KEY_SECRET","")
            if not key or not sec:
                return self._json({"ok":False,"msg":"gateway not set"})
            import base64
            body = json.dumps({"amount": amt*100, "currency":"INR",
                "description": "Madhuri Chatbot " + ("Yearly" if amt>1000 else "Monthly Basic"),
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


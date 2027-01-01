// AI Chatbot widget - ek line me kisi bhi website me lagao
(function(){
  var cfg = window.AI_CHAT || {};
  var server = cfg.server || "https://ai-chatbot-service-1o2n.onrender.com";
  var siteId = cfg.siteId || "yaade-studio";
  var name = cfg.name || "AI सहायक";
  var btn = document.createElement("button");
  btn.textContent = "💬 AI से पूछें";
  btn.style.cssText = "position:fixed;left:12px;bottom:84px;z-index:99999;background:#1a1a2e;color:#f5c518;border:1px solid #f5c518;border-radius:999px;padding:9px 14px;font-size:13px;font-weight:600;box-shadow:0 4px 16px rgba(0,0,0,.35);cursor:pointer";
  var panel = document.createElement("div");
  panel.style.cssText = "position:fixed;left:10px;bottom:132px;z-index:99999;width:min(300px,calc(100vw - 60px));height:380px;max-height:62vh;background:#fff;border-radius:16px;box-shadow:0 10px 40px rgba(0,0,0,.35);display:none;flex-direction:column;overflow:hidden;font-family:system-ui,sans-serif";
  panel.innerHTML = '<div style="background:#1a1a2e;color:#f5c518;padding:11px 13px;font-weight:700;display:flex;justify-content:space-between;align-items:center;font-size:14px"><span>'+name+' — AI सहायक</span><span id="aic-x" style="cursor:pointer;font-size:18px;line-height:1;padding:2px 6px">✕</span></div>'
    + '<div id="aic-msgs" style="flex:1;overflow-y:auto;padding:10px;background:#f7f5ef"></div>'
    + '<div style="display:flex;gap:6px;padding:9px;border-top:1px solid #eee"><input id="aic-in" placeholder="अपना सवाल लिखें..." style="flex:1;border:1px solid #ddd;border-radius:999px;padding:9px 13px;font-size:13px;outline:none;min-width:0"><button id="aic-send" style="background:#1a1a2e;color:#f5c518;border:none;border-radius:999px;padding:9px 14px;font-weight:700;cursor:pointer;font-size:13px">भेजो</button></div>';
  document.body.appendChild(btn); document.body.appendChild(panel);
  var msgs = panel.querySelector("#aic-msgs"), inp = panel.querySelector("#aic-in");
  function bubble(text, mine){
    var d = document.createElement("div");
    d.textContent = text;
    d.style.cssText = "max-width:85%;padding:8px 11px;border-radius:14px;margin:5px 0;font-size:13px;line-height:1.45;white-space:pre-wrap;"
      + (mine ? "background:#1a1a2e;color:#fff;margin-left:auto" : "background:#fff;color:#222;box-shadow:0 1px 4px rgba(0,0,0,.08)");
    msgs.appendChild(d); msgs.scrollTop = msgs.scrollHeight; return d;
  }
  bubble("नमस्ते! 🙏 मैं "+name+" का AI सहायक हूँ। कुछ भी पूछिए, जवाब दूँगा।", false);
  btn.onclick = function(){ panel.style.display = panel.style.display === "flex" ? "none" : "flex"; if(panel.style.display==="flex") inp.focus(); };
  panel.querySelector("#aic-x").onclick = function(){ panel.style.display = "none"; };
  function ask(){
    var q = inp.value.trim(); if(!q) return;
    inp.value = ""; bubble(q, true);
    var wait = bubble("सोच रहा हूँ... 🤔", false);
    fetch(server + "/chat", {method:"POST", headers:{"Content-Type":"application/json"},
      body: JSON.stringify({site_id: siteId, question: q})})
      .then(function(r){ return r.json(); })
      .then(function(d){ wait.textContent = (d.answer || "माफ़ कीजिए, अभी जवाब नहीं दे पाया। थोड़ी देर में फिर कोशिश कीजिए।").replace(/\*\*/g,""); })
      .catch(function(){ wait.textContent = "नेटवर्क में दिक्कत है, थोड़ी देर में फिर कोशिश कीजिए।"; });
  }
  panel.querySelector("#aic-send").onclick = ask;
  inp.addEventListener("keydown", function(e){ if(e.key === "Enter") ask(); });
})();

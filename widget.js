// AI Chatbot widget - ek line me kisi bhi website me lagao
(function(){
  var cfg = window.AI_CHAT || {};
  var server = cfg.server || "https://ai-chatbot-service-1o2n.onrender.com";
  var siteId = cfg.siteId || "yaade-studio";
  var name = cfg.name || "AI Assistant";
  var btn = document.createElement("button");
  btn.textContent = "💬 AI se puche";
  btn.style.cssText = "position:fixed;left:14px;bottom:84px;z-index:99999;background:#1a1a2e;color:#f5c518;border:1px solid #f5c518;border-radius:999px;padding:11px 16px;font-size:14px;font-weight:600;box-shadow:0 4px 16px rgba(0,0,0,.35);cursor:pointer";
  var panel = document.createElement("div");
  panel.style.cssText = "position:fixed;left:12px;bottom:140px;z-index:99999;width:min(340px,calc(100vw - 24px));height:440px;max-height:70vh;background:#fff;border-radius:16px;box-shadow:0 10px 40px rgba(0,0,0,.35);display:none;flex-direction:column;overflow:hidden;font-family:system-ui,sans-serif";
  panel.innerHTML = '<div style="background:#1a1a2e;color:#f5c518;padding:13px 15px;font-weight:700">'+name+' — AI Assistant</div>'
    + '<div id="aic-msgs" style="flex:1;overflow-y:auto;padding:12px;background:#f7f5ef"></div>'
    + '<div style="display:flex;gap:6px;padding:10px;border-top:1px solid #eee"><input id="aic-in" placeholder="Apna sawal likho..." style="flex:1;border:1px solid #ddd;border-radius:999px;padding:10px 14px;font-size:14px;outline:none"><button id="aic-send" style="background:#1a1a2e;color:#f5c518;border:none;border-radius:999px;padding:10px 16px;font-weight:700;cursor:pointer">Bhejo</button></div>';
  document.body.appendChild(btn); document.body.appendChild(panel);
  var msgs = panel.querySelector("#aic-msgs"), inp = panel.querySelector("#aic-in");
  function bubble(text, mine){
    var d = document.createElement("div");
    d.textContent = text;
    d.style.cssText = "max-width:85%;padding:9px 12px;border-radius:14px;margin:6px 0;font-size:14px;line-height:1.45;white-space:pre-wrap;"
      + (mine ? "background:#1a1a2e;color:#fff;margin-left:auto" : "background:#fff;color:#222;box-shadow:0 1px 4px rgba(0,0,0,.08)");
    msgs.appendChild(d); msgs.scrollTop = msgs.scrollHeight; return d;
  }
  bubble("Namaste! 🙏 Main "+name+" ka AI assistant hu. Kuch bhi puchiye, jawab dunga.", false);
  btn.onclick = function(){ panel.style.display = panel.style.display === "flex" ? "none" : "flex"; if(panel.style.display==="flex") inp.focus(); };
  function ask(){
    var q = inp.value.trim(); if(!q) return;
    inp.value = ""; bubble(q, true);
    var wait = bubble("Soch raha hu... 🤔", false);
    fetch(server + "/chat", {method:"POST", headers:{"Content-Type":"application/json"},
      body: JSON.stringify({site_id: siteId, question: q})})
      .then(function(r){ return r.json(); })
      .then(function(d){ wait.textContent = (d.answer || "Maaf kijiye, abhi jawab nahi de paya. WhatsApp par puch lijiye.").replace(/\*\*/g,""); })
      .catch(function(){ wait.textContent = "Network dikkat hai, thodi der me fir try kijiye."; });
  }
  panel.querySelector("#aic-send").onclick = ask;
  inp.addEventListener("keydown", function(e){ if(e.key === "Enter") ask(); });
})();

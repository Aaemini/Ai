const $=id=>document.getElementById(id), money=n=>"₹"+Number(n||0).toLocaleString("en-IN",{maximumFractionDigits:2});
async function api(url,opts={}){const r=await fetch(url,{...opts,headers:{"Content-Type":"application/json",...(opts.headers||{})}});const d=await r.json();if(!r.ok)throw Error(d.detail||"Error");return d}
function esc(s){return String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
const labels={sale:"बिक्री",purchase:"खरीद",credit:"उधारी",payment:"भुगतान",expense:"खर्च"};
async function load(){
 const [me,s,p,a,c,e]=await Promise.all([api("/api/me"),api("/api/summary"),api("/api/products"),api("/api/alerts"),api("/api/customers"),api("/api/entries")]);
 $("who").textContent=`Login: ${me.username} · भूमिका: ${me.role==="owner"?"मालिक":"कर्मचारी"}`;
 $("sales").textContent=money(s.sales);$("purchases").textContent=money(s.purchases);$("credit").textContent=money(s.credit);$("low").textContent=s.low_stock;
 $("products").innerHTML=p.map(x=>`<tr><td>${esc(x.name)} (${esc(x.unit)})</td><td>${esc(x.barcode||"—")}</td><td>${x.stock}</td><td>${money(x.price)}</td><td><span class="${x.stock<=x.low_stock?"low":"ok"}">${x.stock<=x.low_stock?"कम":"ठीक"}</span></td><td><button onclick="changeStock(${x.id},1)">+1</button> <button onclick="changeStock(${x.id},-1)">−1</button></td></tr>`).join("")||"<tr><td colspan=6>कोई सामान नहीं</td></tr>";
 $("alerts").innerHTML=a.map(x=>`<p>⚠️ ${esc(x.name)} — ${x.stock} ${esc(x.unit)} बचा (सीमा ${x.low_stock})</p>`).join("")||"कोई अलर्ट नहीं";
 $("customers").innerHTML=c.map(x=>`<tr><td>${esc(x.name)}</td><td>${money(x.balance)}</td></tr>`).join("")||"<tr><td colspan=2>ग्राहक हिसाब नहीं</td></tr>";
 $("entries").innerHTML=e.map(x=>`<tr><td>${esc(x.created_at)}</td><td>${labels[x.kind]||x.kind}</td><td>${esc(x.description)}</td><td>${esc(x.customer||"—")}</td><td>${money(x.amount)}</td><td>${esc(x.user)}</td></tr>`).join("");
 if(me.role!=="owner")$("userForm").parentElement.hidden=true;
}
window.changeStock=async(id,delta)=>{try{await api(`/api/stock/${id}`,{method:"POST",body:JSON.stringify({delta,reason:"dashboard adjustment"})});load()}catch(e){alert(e.message)}};
$("loginForm").onsubmit=async ev=>{ev.preventDefault();const o=Object.fromEntries(new FormData(ev.target));try{await api("/api/login",{method:"POST",body:JSON.stringify(o)});$("login").hidden=true;$("app").hidden=false;$("logout").hidden=false;load()}catch(e){alert(e.message)}};
$("logout").onclick=async()=>{await api("/api/logout",{method:"POST"});location.reload()};
$("productForm").onsubmit=async ev=>{ev.preventDefault();let o=Object.fromEntries(new FormData(ev.target));["price","stock","low_stock"].forEach(k=>o[k]=Number(o[k]));try{await api("/api/products",{method:"POST",body:JSON.stringify(o)});ev.target.reset();load()}catch(e){alert(e.message)}};
$("entryForm").onsubmit=async ev=>{ev.preventDefault();let o=Object.fromEntries(new FormData(ev.target));o.amount=Number(o.amount);try{await api("/api/entries",{method:"POST",body:JSON.stringify(o)});ev.target.reset();load()}catch(e){alert(e.message)}};
$("userForm").onsubmit=async ev=>{ev.preventDefault();let o=Object.fromEntries(new FormData(ev.target));try{await api("/api/users",{method:"POST",body:JSON.stringify(o)});ev.target.reset();alert("User बनाया गया");}catch(e){alert(e.message)}};
(async()=>{try{const m=await api("/api/me");$("login").hidden=true;$("app").hidden=false;$("logout").hidden=false;load()}catch{}})();

const fmt = n => new Intl.NumberFormat('ar', {maximumFractionDigits:0}).format(n||0);
const money = n => new Intl.NumberFormat('en-US',{maximumFractionDigits:0}).format(n||0);
const el = id => document.getElementById(id);
let latest = null;
function render(d){
 latest=d; const k=d.kpis;
 el('revenue').textContent=money(k.revenue); el('profit').textContent=money(k.profit);
 el('margin').textContent=k.margin+'%'; el('orders').textContent=fmt(k.orders);
 renderTrend(d.trend); renderBars('branchChart',d.branches);
 el('productsTable').innerHTML=`<table class="data-table"><thead><tr><th>#</th><th>المنتج</th><th>الإيرادات</th></tr></thead><tbody>${d.products.map((x,i)=>`<tr><td><span class="rank">${i+1}</span></td><td>${escapeHtml(x.name)}</td><td class="money">${money(x.value)}</td></tr>`).join('')}</tbody></table>`;
 el('insightsList').innerHTML=d.insights.map(x=>`<div class="insight ${x.level}"><div class="insight-icon">${x.level==='warning'?'!':x.level==='good'?'✓':'↗'}</div><div><b>${escapeHtml(x.title)}</b><p>${escapeHtml(x.detail)}</p></div></div>`).join('');
 el('alertCount').textContent=d.alerts.length;
 el('forecastList').innerHTML=d.forecast.map(x=>`<div class="forecast-item"><span>${x.name}</span><b>${money(x.value)}</b></div>`).join('')||'لا تتوفر بيانات كافية';
 el('inventoryList').innerHTML=d.alerts.length?d.alerts.map(x=>`<div class="inventory-item"><span>${escapeHtml(x.product)}</span><b class="stock-badge">${fmt(x.stock)} وحدة</b></div>`).join(''):'<div class="note">لا توجد تنبيهات مخزون وفق حد 12 وحدة.</div>';
}
function escapeHtml(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function renderBars(id,items){
 const max=Math.max(1,...items.map(x=>x.value));
 el(id).innerHTML=items.map(x=>`<div class="bar-row"><span>${escapeHtml(x.name)}</span><div class="bar-track"><div class="bar-fill" style="width:${x.value/max*100}%"></div></div><span class="bar-value">${money(x.value)}</span></div>`).join('');
}
function renderTrend(items){
 if(!items.length){el('trendChart').textContent='لا توجد بيانات';return}
 const W=620,H=220,L=42,R=10,T=14,B=32, vals=items.map(x=>x.value), max=Math.max(1,...vals)*1.15;
 const pts=vals.map((v,i)=>[L+i*(W-L-R)/Math.max(1,vals.length-1),H-B-(v/max)*(H-T-B)]);
 const line=pts.map(p=>p.join(',')).join(' ');
 const area=`${L},${H-B} ${line} ${pts[pts.length-1][0]},${H-B}`;
 const labels=items.map((x,i)=>`<text x="${pts[i][0]}" y="${H-8}" text-anchor="middle" font-size="10" fill="#9aa6b7">${x.name.slice(5)}</text>`).join('');
 const circles=pts.map(p=>`<circle cx="${p[0]}" cy="${p[1]}" r="3.5" fill="#5269ed" stroke="white" stroke-width="2"/>`).join('');
 el('trendChart').innerHTML=`<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none"><defs><linearGradient id="fill" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#6579f3" stop-opacity=".22"/><stop offset="1" stop-color="#6579f3" stop-opacity="0"/></linearGradient></defs>${[0,1,2,3].map(i=>`<line x1="${L}" x2="${W-R}" y1="${T+i*(H-T-B)/3}" y2="${T+i*(H-T-B)/3}" stroke="#edf1f6" stroke-dasharray="3 4"/>`).join('')}<polygon points="${area}" fill="url(#fill)"/><polyline points="${line}" fill="none" stroke="#586ff0" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>${circles}${labels}</svg>`;
}
async function load(){el('refreshBtn').textContent='…';try{const r=await fetch('/api/dashboard');render(await r.json())}catch(e){alert('تعذر الاتصال بالخادم')}finally{el('refreshBtn').textContent='↻'}}
async function ask(q){if(!q.trim())return;el('answerBox').classList.remove('hidden');el('answerBox').innerHTML='جارٍ تحليل السؤال…';try{const r=await fetch('/api/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q})});const d=await r.json();let html=`<div class="answer-title">نتيجة التحليل</div><div>${escapeHtml(d.answer||d.error||'')}</div>`;if(d.rows?.length)html+=`<table>${d.rows.map(x=>`<tr><td>${escapeHtml(x.name||x.product)}</td><td>${money(x.value??x.stock)}</td></tr>`).join('')}</table>`;html+=`<div class="note">نية السؤال: ${escapeHtml(d.parsed?.intent||'غير محددة')} · ثقة قواعد التحليل: ${Math.round((d.parsed?.confidence||0)*100)}%</div>`;el('answerBox').innerHTML=html}catch(e){el('answerBox').textContent='حدث خطأ أثناء التحليل.'}}
el('askBtn').addEventListener('click',()=>ask(el('questionInput').value));
el('questionInput').addEventListener('keydown',e=>{if(e.key==='Enter')ask(el('questionInput').value)});
document.querySelectorAll('.suggestion').forEach(b=>b.addEventListener('click',()=>{el('questionInput').value=b.textContent;ask(b.textContent)}));
el('refreshBtn').addEventListener('click',load);
el('csvFile').addEventListener('change',async e=>{const file=e.target.files[0];if(!file)return;el('uploadStatus').textContent='جارٍ تحميل الملف…';try{const csv=await file.text();const r=await fetch('/api/upload',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({csv})});const d=await r.json();if(!r.ok)throw new Error(d.error);render(d.dashboard);el('uploadStatus').textContent=`تم تحميل ${fmt(d.records)} سجل بنجاح. البيانات الحالية مستبدلة في جلسة التشغيل.`}catch(err){el('uploadStatus').textContent=err.message}finally{e.target.value=''}});
load();

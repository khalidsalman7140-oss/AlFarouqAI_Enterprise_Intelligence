from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import json, mimetypes
from enterprise.engine import load_sales, dashboard, DataError
from enterprise.nlp import answer_question

BASE=Path(__file__).resolve().parent
DATA=BASE/"data"/"sample_sales.csv"
CURRENT_DATA=load_sales(DATA)

class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, content_type="application/json; charset=utf-8"):
        raw=body if isinstance(body,bytes) else body.encode("utf-8")
        self.send_response(code); self.send_header("Content-Type",content_type)
        self.send_header("Content-Length",str(len(raw)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers(); self.wfile.write(raw)
    def do_GET(self):
        global CURRENT_DATA
        if self.path=="/api/dashboard":
            self._send(200,json.dumps(dashboard(CURRENT_DATA),ensure_ascii=False))
        elif self.path=="/":
            p=BASE/"static"/"index.html"; self._send(200,p.read_bytes(),"text/html; charset=utf-8")
        elif self.path.startswith("/static/"):
            p=(BASE/self.path.lstrip("/")).resolve()
            if BASE/"static" not in p.parents or not p.exists(): self._send(404,"Not found","text/plain"); return
            self._send(200,p.read_bytes(),mimetypes.guess_type(str(p))[0] or "application/octet-stream")
        elif self.path=="/api/health":
            self._send(200,json.dumps({"status":"ok","records":len(CURRENT_DATA)}))
        else: self._send(404,"Not found","text/plain")
    def do_POST(self):
        global CURRENT_DATA
        length=int(self.headers.get("Content-Length","0"))
        if length>8_000_000: self._send(413,json.dumps({"error":"الملف أكبر من الحد المسموح"})); return
        try:
            payload=json.loads(self.rfile.read(length).decode("utf-8"))
            if self.path=="/api/ask":
                result=answer_question(payload.get("question",""),CURRENT_DATA)
                self._send(200,json.dumps(result,ensure_ascii=False))
            elif self.path=="/api/upload":
                import csv,io
                text=payload.get("csv","")
                if not text.strip(): raise DataError("الملف فارغ.")
                reader=csv.DictReader(io.StringIO(text))
                temp=[]
                from datetime import date
                for line,r in enumerate(reader,start=2):
                    try:
                        q=float(r["quantity"]); price=float(r["unit_price"]); cost=float(r["unit_cost"]); stock=float(r["stock"])
                        temp.append({**r,"date":date.fromisoformat(r["order_date"][:10]),"quantity":q,
                          "unit_price":price,"unit_cost":cost,"stock":stock,"revenue":q*price,"profit":q*(price-cost)})
                    except Exception: raise DataError(f"تعذر قراءة الصف {line} أو أن الأعمدة غير مطابقة.")
                if not temp: raise DataError("لم يتم العثور على سجلات.")
                CURRENT_DATA=temp
                self._send(200,json.dumps({"ok":True,"records":len(temp),"dashboard":dashboard(CURRENT_DATA)},ensure_ascii=False))
            else: self._send(404,json.dumps({"error":"Not found"}))
        except DataError as e: self._send(400,json.dumps({"error":str(e)},ensure_ascii=False))
        except Exception as e: self._send(400,json.dumps({"error":f"تعذر تنفيذ الطلب: {e}"},ensure_ascii=False))
    def log_message(self,fmt,*args): print("[Enterprise]",fmt%args)

if __name__=="__main__":
    print("="*58)
    print(" AlFarouqAI Enterprise Intelligence")
    print(" Open: http://127.0.0.1:8765")
    print(" Demo data is synthetic. Copyright Khaled Salman.")
    print("="*58)
    ThreadingHTTPServer(("127.0.0.1",8765),Handler).serve_forever()

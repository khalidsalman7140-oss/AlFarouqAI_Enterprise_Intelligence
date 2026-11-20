"""Core business analytics for AlFarouqAI Enterprise Intelligence."""
from __future__ import annotations
import csv
from collections import defaultdict, Counter
from datetime import date, datetime, timedelta
from pathlib import Path

REQUIRED = {"order_date", "order_id", "customer", "product", "category", "branch",
            "quantity", "unit_price", "unit_cost", "stock"}

class DataError(ValueError):
    pass

def load_sales(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fields = set(reader.fieldnames or [])
        missing = REQUIRED - fields
        if missing:
            raise DataError("أعمدة ناقصة في الملف: " + "، ".join(sorted(missing)))
        data = []
        for line, r in enumerate(reader, start=2):
            try:
                qty = float(r["quantity"])
                price = float(r["unit_price"])
                cost = float(r["unit_cost"])
                stock = float(r["stock"])
                dt = date.fromisoformat(r["order_date"][:10])
                if qty < 0 or price < 0 or cost < 0 or stock < 0:
                    raise ValueError()
                data.append({**r, "date": dt, "quantity": qty, "unit_price": price,
                             "unit_cost": cost, "stock": stock,
                             "revenue": qty * price, "profit": qty * (price-cost)})
            except Exception:
                raise DataError(f"تعذر قراءة الصف رقم {line}. راجع التاريخ والقيم الرقمية.")
    if not data:
        raise DataError("الملف لا يحتوي على سجلات صالحة.")
    return data

def summarize(data):
    revenue=sum(x["revenue"] for x in data)
    profit=sum(x["profit"] for x in data)
    qty=sum(x["quantity"] for x in data)
    orders=len(set(x["order_id"] for x in data))
    customers=len(set(x["customer"] for x in data))
    return {
        "revenue": round(revenue,2), "profit": round(profit,2),
        "margin": round((profit/revenue*100) if revenue else 0,1),
        "orders": orders, "customers": customers, "units": int(qty),
        "avg_order": round(revenue/orders,2) if orders else 0,
        "records": len(data)
    }

def group_total(data, key, metric="revenue", limit=8):
    sums=defaultdict(float)
    for x in data: sums[x[key]] += x[metric]
    return [{"name":k,"value":round(v,2)} for k,v in sorted(sums.items(), key=lambda z:z[1], reverse=True)[:limit]]

def monthly_trend(data):
    sums=defaultdict(float)
    for x in data: sums[x["date"].strftime("%Y-%m")] += x["revenue"]
    return [{"name":k,"value":round(v,2)} for k,v in sorted(sums.items())]

def inventory_alerts(data):
    latest={}
    for x in sorted(data,key=lambda r:r["date"]):
        latest[x["product"]]={"product":x["product"],"stock":x["stock"],"category":x["category"]}
    return sorted([v for v in latest.values() if v["stock"] <= 12],key=lambda x:x["stock"])

def forecast(data, periods=3):
    trend=monthly_trend(data)
    vals=[x["value"] for x in trend]
    if not vals: return []
    window=vals[-3:]
    avg=sum(window)/len(window)
    last=datetime.strptime(trend[-1]["name"],"%Y-%m").date()
    out=[]
    y,m=last.year,last.month
    for _ in range(periods):
        m+=1
        if m==13: y+=1; m=1
        out.append({"name":f"{y}-{m:02d}","value":round(avg,2),"type":"تقدير مبسط"})
    return out

def business_insights(data):
    s=summarize(data)
    insights=[]
    if s["margin"] < 15:
        insights.append({"level":"warning","title":"هامش الربح يحتاج مراجعة","detail":f"هامش الربح الحالي {s['margin']}%. راجع تكاليف المنتجات والتسعير."})
    else:
        insights.append({"level":"good","title":"هامش الربح الإجمالي","detail":f"هامش الربح المحسوب {s['margin']}% وفق البيانات المتاحة."})
    alerts=inventory_alerts(data)
    if alerts:
        insights.append({"level":"warning","title":"مخزون منخفض","detail":f"يوجد {len(alerts)} منتجًا بمخزون مسجل لا يتجاوز 12 وحدة."})
    top=group_total(data,"product","profit",1)
    if top:
        insights.append({"level":"info","title":"أعلى منتج ربحًا","detail":f"{top[0]['name']} بإجمالي ربح {top[0]['value']:,.2f}."})
    return insights

def dashboard(data):
    return {"kpis":summarize(data),"products":group_total(data,"product","revenue",7),
            "branches":group_total(data,"branch","revenue",8),"trend":monthly_trend(data),
            "alerts":inventory_alerts(data),"forecast":forecast(data),
            "insights":business_insights(data)}

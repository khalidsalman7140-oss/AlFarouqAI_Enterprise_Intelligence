"""Rule-based Arabic business question parser. No external NLP package is used."""
import re
from .engine import summarize, group_total, monthly_trend, inventory_alerts, forecast

def normalize(text):
    text=str(text or "").strip().lower()
    text=re.sub(r"[\u064b-\u065f\u0670ـ]", "", text)
    text=text.translate(str.maketrans({"أ":"ا","إ":"ا","آ":"ا","ى":"ي","ة":"ه"}))
    text=re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+"," ",text).strip()

def parse_question(question):
    q=normalize(question)
    if not q:
        return {"intent":"UNKNOWN","confidence":0.0,"clarification_required":True}
    if any(w in q for w in ["مخزون","ينفد","نفاد","اعاده الطلب","اعادة الطلب"]):
        return {"intent":"INVENTORY","metric":"stock","confidence":0.91,"clarification_required":False}
    if any(w in q for w in ["توقع","تنبؤ","القادم","المستقبل"]):
        return {"intent":"FORECAST","metric":"revenue","confidence":0.88,"clarification_required":False}
    if any(w in q for w in ["فرع","الفروع"]):
        return {"intent":"BRANCH_RANK","metric":"revenue","confidence":0.9,"clarification_required":False}
    if any(w in q for w in ["ربح","ارباح","الارباح","هامش"]):
        metric="profit"
    elif any(w in q for w in ["عميل","العملاء"]):
        return {"intent":"CUSTOMERS","metric":"customers","confidence":0.86,"clarification_required":False}
    elif any(w in q for w in ["طلب","الطلبات"]):
        return {"intent":"ORDERS","metric":"orders","confidence":0.86,"clarification_required":False}
    else:
        metric="revenue"
    if any(w in q for w in ["منتج","المنتجات"]):
        return {"intent":"PRODUCT_RANK","metric":metric,"confidence":0.9,"clarification_required":False}
    if any(w in q for w in ["كم","اجمالي","اجمالي","مجموع","قيمة"]):
        return {"intent":"TOTAL","metric":metric,"confidence":0.84,"clarification_required":False}
    return {"intent":"SUMMARY","metric":metric,"confidence":0.65,"clarification_required":True}

def answer_question(question,data):
    parsed=parse_question(question)
    intent=parsed["intent"]
    if intent=="UNKNOWN" or parsed.get("clarification_required"):
        return {"parsed":parsed,"answer":"لم أحدد المطلوب بدقة. جرّب سؤالًا مثل: إجمالي المبيعات، أعلى المنتجات ربحًا، أداء الفروع، أو المنتجات منخفضة المخزون."}
    if intent=="TOTAL":
        s=summarize(data); val=s["profit"] if parsed["metric"]=="profit" else s["revenue"]
        label="الأرباح الإجمالية" if parsed["metric"]=="profit" else "الإيرادات الإجمالية"
        return {"parsed":parsed,"answer":f"{label} في البيانات المحمّلة: {val:,.2f}.","value":val}
    if intent=="PRODUCT_RANK":
        rows=group_total(data,"product",parsed["metric"],5)
        label="الأرباح" if parsed["metric"]=="profit" else "الإيرادات"
        return {"parsed":parsed,"answer":f"أعلى خمسة منتجات حسب {label}:","rows":rows}
    if intent=="BRANCH_RANK":
        rows=group_total(data,"branch","revenue",10)
        return {"parsed":parsed,"answer":"ترتيب الفروع حسب الإيرادات:","rows":rows}
    if intent=="INVENTORY":
        rows=inventory_alerts(data)
        return {"parsed":parsed,"answer":f"عدد المنتجات ذات المخزون المنخفض (12 وحدة أو أقل): {len(rows)}.","rows":rows}
    if intent=="FORECAST":
        rows=forecast(data)
        return {"parsed":parsed,"answer":"تقدير الإيرادات للأشهر الثلاثة القادمة باستخدام متوسط آخر ثلاثة أشهر متاحة. هذا خط أساس مبسط وليس نموذجًا موسميًا.","rows":rows}
    if intent=="CUSTOMERS":
        return {"parsed":parsed,"answer":f"عدد العملاء الفريدين في البيانات: {summarize(data)['customers']}."}
    if intent=="ORDERS":
        return {"parsed":parsed,"answer":f"عدد الطلبات الفريدة في البيانات: {summarize(data)['orders']}."}
    return {"parsed":parsed,"answer":"تم تحليل البيانات، لكن السؤال يحتاج إلى صياغة أكثر تحديدًا."}

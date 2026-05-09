from rapidfuzz import fuzz
import jellyfish
from .normalize import normalize_text, phonetic_keys


def jaro_winkler(a: str, b: str) -> float:
    try:
        return float(jellyfish.jaro_winkler_similarity(a, b))
    except Exception:
        return 0.0


def phonetic_score(q_raw: str, n_raw: str) -> float:
    qk = phonetic_keys(q_raw)
    nk = phonetic_keys(n_raw)

    # لغتان مختلفتان: نعتمد تشابه النص فقط (0 فونيتك)
    if qk.get("lang") != nk.get("lang"):
        return 0.0

    if qk["lang"] == "ar":
        return 1.0 if qk.get("code") and qk.get("code") == nk.get("code") else 0.0
    else:
        qcodes = qk.get("codes", set())
        ncodes = nk.get("codes", set())
        if not qcodes or not ncodes:
            return 0.0
        inter = len(qcodes & ncodes)
        union = len(qcodes | ncodes)
        return inter / union if union else 0.0


def similarity_scores(query: str, names_list: list, threshold: float = 0.5, search_type: str = "embedded") -> list:
    qn = normalize_text(query)
    results = []
    
    for name in names_list:
        if not name or not isinstance(name, str):
            continue
            
        nn = normalize_text(name)
        score = 0.0
        
        # تحديد نوع البحث
        if search_type == "exact":
            # تطابق تعبير دقيق
            score = 1.0 if qn == nn else 0.0
        
        elif search_type == "embedded":
            # مضمن (النتائج تحتوي على المصطلح المدخل)
            score = 1.0 if qn in nn or nn in qn else 0.0
        
        elif search_type == "fuzzy":
            # ضبابي (النتائج متهجئة بشكل مشابه للمصطلح المدخل)
            token_set = fuzz.token_set_ratio(qn, nn) / 100.0
            wratio = fuzz.WRatio(qn, nn) / 100.0
            jw = jaro_winkler(qn, nn)
            score = max(token_set, wratio, jw)
        
        elif search_type == "phonetic":
            # صوتي (يطابق الصوت مثل المصطلح المدخل)
            score = phonetic_score(query, name)
        
        elif search_type == "stemming":
            # جذعي (النتائج تشترك في نفس الجذر أو الجذع مثل المصطلح المدخل)
            # تبسيط: استخدام تطابق الكلمات الأساسية
            qn_words = set(qn.split())
            nn_words = set(nn.split())
            if qn_words and nn_words:
                common = len(qn_words & nn_words)
                total = len(qn_words | nn_words)
                score = common / total if total > 0 else 0.0
        
        else:
            # الطريقة الافتراضية: دمج كل الطرق
            token_set = fuzz.token_set_ratio(qn, nn) / 100.0
            wratio = fuzz.WRatio(qn, nn) / 100.0
            jw = jaro_winkler(qn, nn)
            ph = phonetic_score(query, name)
            base = max(token_set, wratio, jw)
            score = 0.7 * base + 0.3 * ph
        
        # إضافة النتيجة إذا كانت أعلى من العتبة
        if score >= threshold:
            results.append((name, score))
    
    return results
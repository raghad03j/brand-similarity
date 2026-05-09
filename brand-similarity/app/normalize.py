import re
import unicodedata
from unidecode import unidecode

# تعريف التعبيرات النمطية
ARABIC_DIACRITICS = re.compile(r"[\u0617-\u061A\u064B-\u0652\u0657-\u065F\u0670\u06D6-\u06ED]")
ARABIC_LETTERS_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")
LATIN_LETTERS_RE = re.compile(r"[^a-zA-Z0-9\s]")
MULTISPACE_RE = re.compile(r"\s+")
REPEATS_RE = re.compile(r"(.)\1{2,}")

# تعريف خريطة الأصوات العربية
AR_SOUND_MAP = {
    'ا': '0', 'أ': '0', 'إ': '0', 'آ': '0', 'ء': '0', 'ؤ': '0', 'ئ': '0', 'ى': '0',
    'ب': '1', 'ت': '2', 'ث': '2', 'ج': '3', 'ح': '3', 'خ': '3',
    'د': '4', 'ذ': '4', 'ر': '5', 'ز': '5', 'س': '6', 'ش': '6',
    'ص': '7', 'ض': '7', 'ط': '8', 'ظ': '8', 'ع': '9', 'غ': '9',
    'ف': 'F', 'ق': 'F', 'ك': 'K', 'ل': 'L', 'م': 'M', 'ن': 'N',
    'ه': 'H', 'و': 'W', 'ي': 'Y', 'ة': 'H'
}

def is_arabic_text(text: str) -> bool:
    """تحديد ما إذا كان النص يحتوي على أحرف عربية بشكل أساسي"""
    if not text:
        return False
    arabic_chars = len(ARABIC_LETTERS_RE.findall(text))
    return arabic_chars > len(text) / 3  # أكثر من ثلث الأحرف عربية

def normalize_arabic(text: str) -> str:
    """تطبيع النص العربي"""
    if not text:
        return ""
    # إزالة التشكيل
    t = ARABIC_DIACRITICS.sub("", str(text))
    # تبسيط الهمزات والألفات
    t = t.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا")
    t = t.replace("ة", "ه").replace("ى", "ي")
    # تصغير تكرارات طويلة
    t = REPEATS_RE.sub(r"\1", t)
    t = MULTISPACE_RE.sub(" ", t)
    return t.strip()

def normalize_latin(text: str) -> str:
    """تطبيع النص اللاتيني"""
    if not text:
        return ""
    t = str(text).strip()
    # إزالة تشكيل/لهجات لاتينية
    t = unidecode(t)
    # إبقاء أحرف لاتينية ومسافات
    t = LATIN_LETTERS_RE.sub(" ", t)
    # تصغير تكرارات طويلة
    t = REPEATS_RE.sub(r"\1", t)
    t = MULTISPACE_RE.sub(" ", t)
    return t.lower().strip()

def normalize_text(text: str) -> str:
    """تطبيع النص حسب اللغة المكتشفة"""
    if not text:
        return ""
    # تنميط Unicode
    t = unicodedata.normalize("NFKC", str(text))
    if is_arabic_text(t):
        return normalize_arabic(t)
    else:
        return normalize_latin(t)

def arabic_soundex_approx(text: str) -> str:
    """تقريب صوتي للنص العربي"""
    t = normalize_arabic(text)
    if not t:
        return ""
    code = []
    prev = None
    for ch in t:
        if ch == " ":
            continue
        c = AR_SOUND_MAP.get(ch)
        if c and c != prev:
            code.append(c)
        prev = c
    return "".join(code)

def english_metaphones(text: str):
    """إرجاع مجموعة كودات Double Metaphone (إنجليزي)"""
    try:
        import jellyfish
    except Exception:
        return set()
    t = normalize_latin(text)
    codes = set()
    for token in t.split():
        if not token:
            continue
        dm1, dm2 = jellyfish.double_metaphone(token)
        if dm1:
            codes.add(dm1)
        if dm2:
            codes.add(dm2)
    return codes

def phonetic_keys(text: str):
    """يرجع dict يحتوي مفاتيح فونيتك حسب اللغة المتوقعة"""
    if is_arabic_text(text):
        return {"lang": "ar", "code": arabic_soundex_approx(text)}
    else:
        return {"lang": "en", "codes": english_metaphones(text)}
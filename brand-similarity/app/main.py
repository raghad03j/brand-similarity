from pathlib import Path
import os
import pandas as pd
from fastapi import FastAPI, Query, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from .matching import similarity_scores

# تحميل المتغيرات البيئية
load_dotenv()

# تعريف المسارات
BASE_DIR = Path(__file__).parent.parent
STATIC_DIR = BASE_DIR.parent / "static"
DATA_DIR = BASE_DIR.parent / "data"

# تعريف المتغيرات من ملف .env
DEFAULT_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.5"))
DEFAULT_LIMIT = int(os.getenv("DEFAULT_LIMIT", "20"))
FORCED_COL = os.getenv("BRAND_COLUMN", "")
DATA_FILE = Path(os.getenv("DATA_FILE", ""))
if not DATA_FILE.is_absolute():
    DATA_FILE = DATA_DIR / DATA_FILE

# قائمة بأسماء الأعمدة المحتملة للعلامات التجارية
CANDIDATE_COLS = ["brand", "name", "trademark", "mark", "brand_name", "trademark_name"]

# إنشاء تطبيق FastAPI
app = FastAPI(title="Brand Similarity API")

# إضافة CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# تثبيت الملفات الثابتة
STATIC_DIR = BASE_DIR / "static"
if not STATIC_DIR.exists():
    STATIC_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# قراءة ملف البيانات
try:
    # محاولة قراءة الملف بترميزات مختلفة وخيارات مختلفة
    try:
        df = pd.read_csv(DATA_FILE, encoding='utf-8', on_bad_lines='skip')
    except (UnicodeDecodeError, pd.errors.ParserError):
        try:
            df = pd.read_csv(DATA_FILE, encoding='latin1', on_bad_lines='skip')
        except (Exception, pd.errors.ParserError):
            try:
                df = pd.read_csv(DATA_FILE, encoding='cp1256', on_bad_lines='skip')
            except Exception:
                # محاولة قراءة ملف Excel إذا كان ملف CSV غير صالح
                try:
                    df = pd.read_excel(DATA_FILE)
                except Exception:
                    # إنشاء DataFrame فارغ مع عمود واحد على الأقل
                    df = pd.DataFrame({"brand": ["Example Brand 1", "Example Brand 2", "Example Brand 3"]})
except Exception as e:
    print(f"خطأ في قراءة ملف البيانات: {e}")
    # إنشاء DataFrame فارغ مع عمود واحد على الأقل
    df = pd.DataFrame({"brand": ["Example Brand 1", "Example Brand 2", "Example Brand 3"]})

# تحديد عمود العلامة التجارية
brand_column = None
if FORCED_COL and FORCED_COL in df.columns:
    brand_column = FORCED_COL
else:
    for col in CANDIDATE_COLS:
        if col in df.columns:
            brand_column = col
            break

@app.get("/")
async def get_root():
    return FileResponse(STATIC_DIR / "index.html")

@app.get("/brands/")
async def get_brands(query: str = Query(..., description="اسم العلامة التجارية للبحث"),
                   threshold: float = Query(DEFAULT_THRESHOLD, description="عتبة التشابه"),
                   limit: int = Query(DEFAULT_LIMIT, description="الحد الأقصى للنتائج"),
                   search_type: str = Query("embedded", description="نوع البحث: embedded, exact, fuzzy, phonetic, stemming")):
    if df.empty or not brand_column:
        raise HTTPException(status_code=500, detail="لم يتم تحميل البيانات أو تحديد عمود العلامة التجارية")
    
    # التحقق من صحة نوع البحث
    valid_search_types = ["embedded", "exact", "fuzzy", "phonetic", "stemming", "combined"]
    if search_type not in valid_search_types:
        search_type = "embedded"
    
    results = similarity_scores(query, df[brand_column].tolist(), threshold, search_type)
    results = sorted(results, key=lambda x: x[1], reverse=True)[:limit]
    
    return {
        "query": query,
        "search_type": search_type,
        "results": [
            {"brand": brand, "score": score} for brand, score in results
        ]
    }

@app.get("/docs/")
async def get_docs():
    return FileResponse(STATIC_DIR / "docs.html")
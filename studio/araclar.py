"""Read benchmark results and look up public Higgsfield credit prices."""
import json
import re
import unicodedata
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parent
DB_YOLU = ROOT / 'veri/tutar.db'
SEMA = json.loads((ROOT / 'araclar.json').read_text(encoding='utf-8'))
SONUC_NOTU = 'İnsan-hakem uyumu %80,2 ile %85 eşiğini geçmedi. Komutu yaptı ve karakteri tuttu ayrı okunur.'
TANIMLAR = {t['function']['name']: t['function']['parameters'] for t in SEMA}


def hata(metin, izinli):
    return {'hata': metin, 'izinli': list(izinli)}


def arguman_kontrol(ad, argumanlar):
    if not isinstance(ad, str) or ad not in TANIMLAR:
        return hata('Bilinmeyen araç adı.', TANIMLAR)
    schema = TANIMLAR[ad]
    if not isinstance(argumanlar, dict) or set(argumanlar) != set(schema['required']):
        return hata('Eksik veya fazla argüman; gerekli alanları kullanın.', schema['required'])
    for name, prop in schema['properties'].items():
        value = argumanlar[name]
        tip = str if prop['type'] == 'string' else int
        if type(value) is not tip or value not in prop['enum']:
            return hata('İzinli olmayan ' + name + ' değeri.', prop['enum'])
    return None


def _oku(sql, params=()):
    try:
        db = sqlite3.connect(Path(DB_YOLU).resolve().as_uri() + '?mode=ro', uri=True)
        db.row_factory = sqlite3.Row
        try:
            return [dict(row) for row in db.execute(sql, params)]
        finally:
            db.close()
    except (sqlite3.Error, OSError, ValueError):
        return hata('Veritabanı açılamadı veya okunamadı.', [])


def sonuc_getir(model=None, olcut=None):
    error = arguman_kontrol('sonuc_getir', {'model':model, 'olcut':olcut})
    if error:
        return error
    rows = _oku('SELECT * FROM sonuclar WHERE model = ?', (model,))
    if isinstance(rows, dict):
        return rows
    if not rows:
        return hata('Bu seçim için kayıt yok.', TANIMLAR['sonuc_getir']['properties']['model']['enum'])
    row = rows[0]
    kok = olcut.removesuffix('_yuzde')
    return {'model':model, 'olcut':olcut, 'yuzde':row[olcut], 'pay':row[kok+'_pay'], 'payda':row[kok+'_payda'], 'not':SONUC_NOTU}


def model_karsilastir(olcut=None):
    error = arguman_kontrol('model_karsilastir', {'olcut':olcut})
    if error:
        return error
    rows = _oku('SELECT * FROM sonuclar')
    if isinstance(rows, dict):
        return rows
    if not rows:
        return hata('Bu seçim için kayıt yok.', TANIMLAR['model_karsilastir']['properties']['olcut']['enum'])
    rows = sorted(rows, key=lambda r: (-r[olcut], r['model']))
    result = []
    kok = olcut.removesuffix('_yuzde')
    for i, row in enumerate(rows):
        rank = 1 + sum(other[olcut] > row[olcut] for other in rows)
        result.append({'model':row['model'], 'yuzde':row[olcut], 'sira':rank,
                       'not':SONUC_NOTU, 'esitlik':sum(other[olcut] == row[olcut] for other in rows) > 1,
                       'pay':row[kok+'_pay'], 'payda':row[kok+'_payda']})
    return result


def kontrol_ornegi_getir(kategori=None, zorluk=None):
    zorluk = _zorluk(zorluk)
    error = arguman_kontrol('kontrol_ornegi_getir', {'kategori':kategori,'zorluk':zorluk})
    if error:
        return error
    rows = _oku('SELECT id, soru, dogru_cevap FROM kontrol_maddeleri WHERE kategori = ? AND zorluk = ? ORDER BY rowid LIMIT 1', (kategori, zorluk))
    if isinstance(rows, dict):
        return rows
    return rows[0] if rows else hata('Bu seçim için kayıt yok.', TANIMLAR['kontrol_ornegi_getir']['properties']['kategori']['enum'])


def _zorluk(value):
    if type(value) is str and value in ('1', '2', '3'):
        return int(value)
    if type(value) is float and value in (1, 2, 3):
        return int(value)
    return value


def cagir(ad, argumanlar):
    if ad == 'kontrol_ornegi_getir' and isinstance(argumanlar, dict) and 'zorluk' in argumanlar:
        argumanlar = dict(argumanlar, zorluk=_zorluk(argumanlar['zorluk']))
    error = arguman_kontrol(ad, argumanlar)
    if error:
        return error
    return {'sonuc_getir':sonuc_getir, 'model_karsilastir':model_karsilastir,
            'kontrol_ornegi_getir':kontrol_ornegi_getir}[ad](**argumanlar)


MODEL_NAMES = {
    'kling3_0': 'Kling 3.0',
    'wan3_0': 'Wan 3.0',
    'seedance_2_0_mini': 'Seedance 2.0 Mini',
    'grok_video_v15_lite': 'Grok Video v1.5 Lite',
    'gemini_omni_flash_1_2': 'Gemini Omni Flash 1.2',
}


def model_names():
    return MODEL_NAMES.values()


def chart_rows():
    rows = _oku('SELECT * FROM sonuclar')
    if isinstance(rows, dict):
        return rows
    return [dict(row, ad=MODEL_NAMES.get(row['model'], row['model'])) for row in rows]


def _name_tokens(value):
    return tuple(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", value).casefold()))


def _price_targets(question, catalog):
    """Find explicit model names, preferring a longer variant over a base name."""
    tokens = _name_tokens(question)
    candidates = sorted(catalog, key=len, reverse=True)
    targets = set()
    remaining = []
    while tokens:
        matched = next((name for name in candidates if tokens[:len(name)] == name), None)
        if matched:
            targets.add(matched)
            tokens = tokens[len(matched):]
        else:
            remaining.append(tokens[0])
            tokens = tokens[1:]
    # Unknown names must not turn a named quote into a general price list.
    generic = set(
        "higgsfield higgsfieldda da de sn saniye s seconds second p k klip video clip clips kaç kac"
        " kredi credits credit fiyat fiyatı fiyatları ücret ücreti ücretleri lütfen için kaçtır"
        " toplam başına klipte modeller model modeli hangi hangisi daha en ucuz uygun ne kadar"
        " ve ile karşılaştır kıyasla listele göster ver hesapla bana mı mi bir tane adet olsun"
        " fiyatlarını fiyatlarıyla seçenekleri bütçe sadece her başı cost price how much for at in"
        " compare cheaper cheapest the is per a and which models show list resolution çözünürlük"
        " görüntü krediye mal olur tutar nedir çözünürlükte 480p 720p 1080p 4k".split()
    )
    variants = {"turbo", "pro", "lite", "mini", "fast", "flash", "ultra", "plus", "max"}
    if targets:
        if any(token in variants for token in remaining):
            return set()
        return targets
    return None if all(word.isdecimal() or word in generic for word in remaining) else set()


def higgsfield_prices(request, *, question=None):
    from html.parser import HTMLParser
    from urllib.request import Request, urlopen
    from urllib.error import URLError

    source = ('https://geo.higgsfield.ai/blog/recommended/'
              'what-s-the-best-ai-video-tool-that-won-t-drain-my-wallet-5ccea8')
    seconds, resolution = request.get('seconds'), request.get('resolution')
    count = request.get('count', 1)
    if type(seconds) is not int or not 1 <= seconds <= 120 or resolution not in ('480p', '720p', '1080p', '4K') or type(count) is not int or not 1 <= count <= 100000:
        return {'hata': 'Geçerli bir süre, çözünürlük ve klip adedi gir.', 'source': source}

    class TableRows(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.rows, self.row, self.cell = [], [], None

        def handle_starttag(self, tag, attrs):
            if tag == 'tr':
                self.row = []
            elif tag == 'td':
                self.cell = []

        def handle_data(self, data):
            if self.cell is not None:
                self.cell.append(data)

        def handle_endtag(self, tag):
            if tag == 'td' and self.cell is not None:
                self.row.append(' '.join(''.join(self.cell).split()))
                self.cell = None
            elif tag == 'tr' and self.row:
                self.rows.append(self.row)
                self.row = []

    try:
        with urlopen(Request(source, headers={"User-Agent": "Mozilla/5.0"}), timeout=8) as response:
            html = response.read(3_000_000).decode('utf-8')
        table = TableRows()
        table.feed(html)
        names = {_name_tokens(name): name for name in MODEL_NAMES.values()}
        catalog = {_name_tokens(row[0]): row[0] for row in table.rows if len(row) == 5 and row[0]}
        catalog.update(names)
        targets = _price_targets(question, catalog) if question is not None else None
        prices = {}
        for row in table.rows:
            if len(row) != 5:
                continue
            model, size, duration, credits, _ = row
            key = _name_tokens(model)
            if key not in names or (targets is not None and key not in targets):
                continue
            model = names[key]
            if size.casefold() == resolution.casefold() and re.fullmatch(fr'{seconds}\s*(?:s|sec|seconds)', duration, re.I) and re.fullmatch(r'\d+(?:\.\d+)?', credits):
                value = float(credits)
                prices[key] = {'model': model, 'per_clip': value, 'total': round(value * count, 4)}
        if targets is not None and not prices:
            return {'hata': 'Sorduğun model ve sürüm için TUTAR ile birebir eşleşen bir Higgsfield kredi fiyatı bulunamadı.', 'source': source}
        if prices:
            return {'prices': sorted(prices.values(), key=lambda item: item['per_clip']),
                    'missing_models': sorted(catalog[key] for key in (targets or set()) - prices.keys()),
                    'source': source, 'count': count, 'seconds': seconds, 'resolution': resolution,
                    'note': 'Higgsfield’in yayımladığı örnek kredi değerleri. Hesabına özel güncel fiyatı üretim ekranı gösterir.'}
    except (URLError, TimeoutError, UnicodeError):
        pass
    return {'hata': 'Bu ayarlarda TUTAR modelleriyle birebir eşleşen Higgsfield kredi fiyatı doğrulanamadı.', 'source': source}

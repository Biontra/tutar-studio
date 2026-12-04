"""Bounded, verifiable replies for common Studio and everyday questions."""
from decimal import Decimal
import re
import unicodedata

PLATE_SOURCE = "https://resmigazete.gov.tr/eskiler/2014/02/20140219-8.htm"
PROVINCES = (
    "Adana|Adıyaman|Afyonkarahisar|Ağrı|Amasya|Ankara|Antalya|Artvin|Aydın|Balıkesir|"
    "Bilecik|Bingöl|Bitlis|Bolu|Burdur|Bursa|Çanakkale|Çankırı|Çorum|Denizli|"
    "Diyarbakır|Edirne|Elazığ|Erzincan|Erzurum|Eskişehir|Gaziantep|Giresun|Gümüşhane|Hakkâri|"
    "Hatay|Isparta|Mersin|İstanbul|İzmir|Kars|Kastamonu|Kayseri|Kırklareli|Kırşehir|"
    "Kocaeli|Konya|Kütahya|Malatya|Manisa|Kahramanmaraş|Mardin|Muğla|Muş|Nevşehir|"
    "Niğde|Ordu|Rize|Sakarya|Samsun|Siirt|Sinop|Sivas|Tekirdağ|Tokat|"
    "Trabzon|Tunceli|Şanlıurfa|Uşak|Van|Yozgat|Zonguldak|Aksaray|Bayburt|Karaman|"
    "Kırıkkale|Batman|Şırnak|Bartın|Ardahan|Iğdır|Yalova|Karabük|Kilis|Osmaniye|Düzce"
).split("|")
assert len(PROVINCES) == 81
UNITS = {"gun":86400,"saat":3600,"dakika":60,"dk":60,"saniye":1,"sn":1}
LABEL = {"gun":"gün","saat":"saat","dakika":"dakika","dk":"dakika","saniye":"saniye","sn":"saniye"}
NUMBERS = dict(zip("sifir bir iki uc dort bes alti yedi sekiz dokuz on".split(),range(11)))
NUMBERS.update({"yirmi":20,"otuz":30,"kirk":40,"elli":50,"altmis":60,"yetmis":70,"seksen":80,"doksan":90})
QUANTITY = r"(?:\d{1,6}(?:[.,]\d{1,4})?|(?:[a-z]+\s+){0,2}[a-z]+)"
TIME = re.compile(rf"(?P<v>{QUANTITY}) (?P<from>gun|saat|dakika|dk|saniye|sn)(?: (?P<other>{QUANTITY}) (?P<from2>gun|saat|dakika|dk|saniye|sn))? (?:toplam )?kac (?P<to>gun|saat|dakika|dk|saniye|sn)(?: olur| eder| yapar| oluyor| yapar acaba| var)?")
PLATE = (
    re.compile(r"(?:turkiye(?:nin)? )?plaka (?:kodu|numarasi) (\d{1,2}) olan (?:il|ili|sehir) hangisi"),
    re.compile(r"(\d{1,2})(?: numarali)? (?:plaka|plakasi|plaka kodu) (?:nerenin|nereye ait|hangi il|hangi ilin|hangi il(?:e|in) ait|hangi sehir)"),
    re.compile(r"(\d{1,2}) nerenin (?:plakasi|plaka kodu)"),
    re.compile(r"(?:hangi ilin plaka kodu|plaka kodu) (\d{1,2})(?: dir| nedir| neresi)?"),
)


def folded(text):
    value=unicodedata.normalize("NFD",text.casefold().replace("ı","i"))
    return "".join(c for c in value if not unicodedata.combining(c))


def amount(value):
    if re.fullmatch(r"\d{1,6}(?:[.,]\d{1,4})?",value):
        return Decimal(value.replace(",","."))
    if value in ("yarim","bucuk","ceyrek"):
        return Decimal(".25" if value=="ceyrek" else ".5")
    words=value.split()
    half=Decimal(".5") if words[-1]=="bucuk" else Decimal(0)
    if half:
        words.pop()
    if len(words)==1 and words[0] in NUMBERS:
        return Decimal(NUMBERS[words[0]])+half
    if len(words)==2 and NUMBERS.get(words[0],0)>=20 and 1<=NUMBERS.get(words[1],0)<=9:
        return Decimal(NUMBERS[words[0]]+NUMBERS[words[1]])+half
    return None


def everyday(question):
    text=" ".join(folded(question).replace("’","").replace("'","").strip().strip("!? .").split())
    text=re.sub(r"^peki ","",text)
    for pattern in PLATE:
        match=pattern.fullmatch(text)
        if match:
            code=int(match[1])
            if not 1<=code<=len(PROVINCES):
                return f"{code:02d} Türkiye’de bir il plaka kodu değil."
            return f"{code:02d} plaka kodu {PROVINCES[code-1]} iline aittir."
    m=TIME.fullmatch(text)
    if m:
        v=amount(m["v"])
        other=amount(m["other"]) if m["other"] else Decimal(0)
        if v is not None and other is not None:
            seconds=v*UNITS[m["from"]]+other*UNITS.get(m["from2"],0)
            result=seconds/UNITS[m["to"]]
            if result!=result.quantize(Decimal(".0001")):
                return f"Yaklaşık {format(result.quantize(Decimal('.0001')).normalize(),'f').replace('.',',')} {LABEL[m['to']]}."
            return f"{format(result.normalize(),'f').replace('.',',')} {LABEL[m['to']]}."
    return None


def media_help(normalized):
    if (re.search(r"\b(?:kli[pb]|video)\w*\b",normalized) and
        re.search(r"\b(?:ses|sesini|sesi|konuşma|konuşmayı|diyalog|altyazı|müzi[kğ]|şarkı)\w*\b",normalized) and
        re.search(r"\b(?:analiz|incele|dinle|çıkar|algıla|anla|duya|işit|tespit)\w*\b", normalized)):
        return "Hayır. Klip kontrolü yalnızca seçilen görüntü karelerini inceler; klibin sesini veya konuşmaları analiz etmez. Mikrofonla konuşma ayrı bir özelliktir."
    if re.search(r"\b(?:örnek|özgün)\b",normalized) and re.search(r"\bsenaryo\w*\b",normalized):
        if re.search(r"\b(?:kapüşon|maske|ört|gizle|kapan)\w*\b",normalized) and re.search(r"\b(?:yüz|kimlik)\w*\b",normalized):
            covering="maskesini takar" if re.search(r"\bmaske\w*\b",normalized) else "kapüşonunu çekip yüzünü örter"
            return f"Karakter kameraya dönük birkaç adım atar, sonra {covering}. Yüz açıkken referansla karşılaştır; yüz kapandıktan sonra kimliği tahmin etmek yerine “görünmüyor” olarak işaretle."
        if re.search(r"\b(?:kıyafet|renk|ceket|ışık)\w*\b",normalized) and ("test" in normalized or "tutarlılık" in normalized):
            return "Mavi ceketli karakter gün ışığındaki bir odadan loş bir koridora geçer. Ceketin renginin yalnızca ışık nedeniyle koyulaşıp koyulaşmadığını, kesim ve desenin aynı kalıp kalmadığını kontrol et."
    return None

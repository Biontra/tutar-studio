"""Resolve benchmark measurements against the published SQLite metrics."""
from decimal import Decimal
import re

import araclar

PROMPT = "yapti_yuzde"
RETENTION = "tuttu_yuzde"
SHARED = "ortak_komut_tuttu_yuzde"
MOTION = re.compile(r"komut\w*\s+(?:uy\w*|yap\w*|yerine\s+getir\w*)|(?:hareket\w*|eylem\w*)\s+(?:uygula\w*|doğru\w*)|prompt\s+(?:adherence|following)")
IDENTITY = re.compile(r"karakter\w*\s+(?:(?:en\s+iyi|ne\s+kadar)\s+)?(?:koru\w*|tu[tt]\w*|benzer\w*|tutarlı\w*|sadaka\w*)|(?:genel\s+)?koruma\s+(?:yüzde\w*|oran\w*)|referans\w*\s+(?:kişiyi\s+)?koru\w*|character\s+retention")
SHARED_SCOPE = re.compile(r"ortak\s+komut\w*|shared\s+prompts")
GENERAL_SCOPE = re.compile(r"\bgenel\b|iki\s+farklı\s+örneklem")
RANK = re.compile(r"\bilk\s+(iki|2|üç|3|dört|4|beş|5)\b|\ben\s+(?:iyi|başarılı)\b|\bbirinci\b|\bsırala\w*|\bhangisi\s+daha\s+(?:iyi|başarılı)\b")
OTHER_METRIC = re.compile(r"\b(?:fps|kare\s+hızı|gecikme|işlem\s+süresi|üretim\s+süresi|fiyat|maliyet|kredi)\b")
MEASUREMENT = re.compile(r"yüzde\w*|oran\w*|puan\w*|istatistik\w*|kaç\s+(?:kontrol|tane|adet)|kontrol\s+(?:sayısı|adedi)|toplam\w*|score|percent")
NUMERIC_PROSE = re.compile(r"\d|\byüzde\b|\b(?:iki|üç|dört|beş|altı|yedi|sekiz|dokuz|on|yüz|bin|milyon)\b", re.I)
MODEL_VARIANT = r"(?![\w]|\.\d|\s+(?:turbo|pro|lite|mini|fast|flash|ultra|plus|max)\b)"
VERSIONED_FAMILY = re.compile(
    r"(?<!\w)(?:kling|wan|seedance|grok(?:\s+video)?|gemini(?:\s+omni(?:\s+flash)?)?)"
    r"\s+v?\d+(?:\.\d+)*(?:\s+(?:turbo|pro|lite|mini|fast|flash|ultra|plus|max))?\b"
)
DIFFERENCE = re.compile(r"\bfark\w*|\bdifference\b|\bpercentage points\b")
LABELS = {
    "Turkish": ("Komutu uygulama", "Genel karakteri koruma", "Ortak komutlarda karakteri koruma", "Fark", "yüzde puan"),
    "English": ("Prompt following", "Overall character retention", "Character retention on shared prompts", "Difference", "percentage points"),
    "German": ("Befolgen der Anweisung", "Allgemeine Charaktertreue", "Charaktertreue bei gemeinsamen Prompts", "Differenz", "Prozentpunkte"),
    "French": ("Respect de la consigne", "Fidélité globale du personnage", "Fidélité sur les consignes communes", "Écart", "points de pourcentage"),
}
NO_DATA = "Bu soru için doğrulanmış TUTAR verisi yok."
CLARIFY = "Hangi ölçütü istiyorsun? Komutu uygulama, genel karakteri koruma veya ortak komutlarda karakteri koruma."


def response(message, tools=()):
    return {"answer": message, "tools": list(tools)}


def percentage(value, language):
    value = f"{value:.1f}"
    if language == "English":
        return value + "%"
    value = value.replace(".", ",")
    return value + " %" if language in ("German", "French") else "%" + value


BENCHMARK_DOMAIN = re.compile(r"\b(?:tutar|benchmark)\w*\b|(?:video|görsel)\s+model\w*", re.I)
BENCHMARK_FAMILY = re.compile(r"\b(?:kling|wan|seedance|grok|gemini)\b", re.I)


def benchmark_context(question):
    return bool(BENCHMARK_DOMAIN.search(question) or BENCHMARK_FAMILY.search(question)
                or MOTION.search(question) or IDENTITY.search(question) or SHARED_SCOPE.search(question))


def clarify_comparison(question, prior, language="Turkish"):
    """Never infer one model from a comparison or declare a best model without a metric."""
    text = question.casefold().replace("i\u0307", "i").strip()
    if len(text) > 130 or BENCHMARK_FAMILY.search(text):
        return None
    best = bool(re.fullmatch(r"(?:peki\s+)?(?:bunlardan\s+)?(?:en iyi(?:si)? hangisi|hangisi daha iyi|hangisi daha başarılı|hangisi en iyi)[?!.\s]*", text))
    referenced = re.search(r"\b(?:onun|bunun|diğerinin|diğeri|o modelin)\b", text)
    metric = bool(MOTION.search(text) or IDENTITY.search(text) or SHARED_SCOPE.search(text))
    ranking = bool(RANK.search(text))
    if not best and not (referenced and (metric or MEASUREMENT.search(text) or re.search(r"\bskor\w*\b",text))) and not (ranking and metric):
        return None
    previous = " ".join(m["content"] for m in prior[-2:] if m.get("role") in {"assistant","user"}).casefold()
    names = [name for name in araclar.MODEL_NAMES.values()
             if re.search(r"(?<!\w)" + re.escape(name.casefold()) + MODEL_VARIANT, previous)]
    if referenced and len(names)>1:
        return response(f"Hangi modeli kastediyorsun: {' mı, '.join(names)}? Modeli netleştirmeden skor seçmeyeyim.")
    if best and not metric:
        if not names:
            return response("Hangi modelleri karşılaştırıyorsun ve hangi ölçüt önemli: karakteri koruma mı, komutu uygulama mı?")
        return response(CLARIFY)
    if ranking and metric and len(names)>1:
        compact = " ve ".join(names)
        return resolve(f"{compact} {question}",language)
    return None


def with_recent_model(question, prior):
    text = question.casefold()
    if not prior or len(question) > 110 or BENCHMARK_FAMILY.search(text) or RANK.search(text):
        return question
    if not (MOTION.search(text) or IDENTITY.search(text) or SHARED_SCOPE.search(text)):
        return question
    if not (MEASUREMENT.search(text) or re.search(r"\b(?:peki|bunun|onun|aynı modelin)\b", text)):
        return question
    recent_user = next((m["content"] for m in reversed(prior) if m.get("role") == "user"), "")
    recent_assistant = next((m["content"] for m in reversed(prior) if m.get("role") == "assistant"), "")
    if not benchmark_context(recent_user.casefold()) and not ("%" in recent_assistant and benchmark_context(recent_assistant.casefold())):
        return question
    history = f"{recent_user}\n{recent_assistant}".casefold()
    spans = [(m.start(), name) for name in araclar.MODEL_NAMES.values()
             for m in re.finditer(r"(?<!\w)" + re.escape(name.casefold()) + MODEL_VARIANT, history)]
    if any(m.start() not in {x[0] for x in spans} for m in VERSIONED_FAMILY.finditer(history)):
        return question
    names = {x[1] for x in spans}
    return f"{next(iter(names))} {question}" if len(names) == 1 else question


def resolve(question, language="Turkish"):
    text = question.casefold().replace("i\u0307", "i")
    if ("gizli" in text or "kapalı" in text or "özel" in text) and re.search(r"soru|test seti|değerlendirme seti|cevap anahtarı", text):
        return response("Gizli soru setini ve cevap anahtarını paylaşamam. Açık soru setinden örnek isteyebilirsin.")
    if re.search(r"yüklenmedi|yüklemedim|video\w*\s+yükle|kli[pb]\w*\s+yükle", text) and re.search(r"saniye|hata|analiz|izle", text):
        return response("Klip olmadan görüntüyü inceleyemem ve hangi saniyede gerçekleştiğini doğrulayamam.")

    models = []
    for key, name in araclar.MODEL_NAMES.items():
        match = re.search(r"(?<!\w)" + re.escape(name.casefold()) + MODEL_VARIANT, text)
        if match:
            models.append((match.start(), key))
    matched_positions = {start for start, _ in models}
    unknown = [match for match in VERSIONED_FAMILY.finditer(text) if match.start() not in matched_positions]
    models = [key for _, key in sorted(models)]
    if len(models) == 1 and not unknown and re.search(
            r"\b(?:hakkında ne biliyorsun|hakkında bilgi ver|nedir|ne modeli)[?.!\s]*$", text):
        name = araclar.MODEL_NAMES[models[0]]
        return resolve(f"{name} genel karakteri koruma oranı ve komutu uygulama oranı", language)
    shared = SHARED_SCOPE.search(text)
    identity = IDENTITY.search(text)
    motion = MOTION.search(text)
    rank = RANK.search(text)
    if not benchmark_context(text):
        return None
    if not (rank or MEASUREMENT.search(text) or (models and (motion or identity))):
        return None
    if unknown:
        variants = ", ".join(dict.fromkeys(question[m.start():m.end()] for m in unknown))
        return response(f"{variants}: {NO_DATA}")

    known_families = {m.group() for key in models
                      if (m := BENCHMARK_FAMILY.search(araclar.MODEL_NAMES[key].casefold()))}
    named_families = {m.group() for m in BENCHMARK_FAMILY.finditer(text)}
    if named_families - known_families:
        return response("Modelin tam sürümünü yazar mısın? Sürümleri birbirinin yerine kullanmıyorum.")
    if len(models) == 1 and re.search(r"\bhangisi\s+daha\s+(?:iyi|başarılı)\b", text):
        return response("Karşılaştırmak istediğin ikinci modelin tam adı nedir?")

    positions = {}
    if motion:
        positions[PROMPT] = motion.start()
    if shared and (identity or "karakter" in text or GENERAL_SCOPE.search(text)):
        positions[SHARED] = shared.start()
    if identity and (SHARED not in positions or GENERAL_SCOPE.search(text)):
        positions[RETENTION] = identity.start()
    metrics = sorted(positions, key=positions.get)
    if not metrics:
        return response(CLARIFY if models or rank else NO_DATA)
    if not models and not rank:
        return response("Hangi video modelini ve sürümünü soruyorsun?")
    if not models and re.search(r"\b(?:v\d+|\w+\s+\d+\.\d+)\b", text):
        return response(NO_DATA)

    labels = LABELS.get(language, LABELS["Turkish"])
    metric_label = dict(zip((PROMPT, RETENTION, SHARED), labels))
    tools, lines, sample_sizes = [], [], []
    for metric in metrics:
        verified, verified_names = [], []
        name = "sonuc_getir" if models else "model_karsilastir"
        args_list = [{"olcut": metric, "model": key} for key in models] if models else [{"olcut": metric}]
        for args in args_list:
            data = araclar.cagir(name, args)
            tools.append({"name": name, "arguments": args, "result": data})
            if models:
                display_name = araclar.MODEL_NAMES[args["model"]]
                if not isinstance(data, dict) or "hata" in data or data.get("model") != args["model"] or data.get("olcut") != metric:
                    lines.append(f"{display_name} · {metric_label[metric]}: {NO_DATA}")
                    continue
                if not all(isinstance(data.get(field), (int, float)) for field in ("yuzde", "pay", "payda")):
                    lines.append(f"{display_name} · {metric_label[metric]}: {NO_DATA}")
                    continue
                verified.append(data["yuzde"])
                verified_names.append(display_name)
                sample_sizes.append(data["payda"])
                lines.append(f"{display_name} · {metric_label[metric]}: {percentage(data['yuzde'], language)} ({data['pay']}/{data['payda']}).")
            elif isinstance(data, list) and data:
                limits = {"iki": 2, "2": 2, "üç": 3, "3": 3, "dört": 4, "4": 4, "beş": 5, "5": 5}
                count = limits.get(rank[1], len(data) if "sırala" in rank[0] else 1)
                for row in data:
                    if row["sira"] > count or row["model"] not in araclar.MODEL_NAMES:
                        continue
                    has_count = isinstance(row.get("pay"), int) and isinstance(row.get("payda"), int)
                    sample = f" ({row['pay']}/{row['payda']})" if has_count else ""
                    if has_count:
                        sample_sizes.append(row["payda"])
                    lines.append(f"{row['sira']}. {araclar.MODEL_NAMES[row['model']]} · {metric_label[metric]}: {percentage(row['yuzde'], language)}{sample}.")
            else:
                lines.append(f"{metric_label[metric]}: {NO_DATA}")
        if rank and len(verified) > 1 and len(verified) == len(models) and len(metrics) == 1 and language == "Turkish":
            top = [name for name, value in zip(verified_names, verified) if value == max(verified)]
            lines.append("Bu ölçütte kayıtlı oranı en yüksek: " + ", ".join(top) + ".")
        if len(models) == 2 and len(verified) == 2 and DIFFERENCE.search(text):
            difference = abs(Decimal(str(verified[0])) - Decimal(str(verified[1])))
            value = f"{difference:.1f}"
            prefix = f"{metric_label[metric]} · " if len(metrics) > 1 else ""
            lines.append(f"{prefix}{labels[3]}: {value if language == 'English' else value.replace('.', ',')} {labels[4]}.")
    if len(models) == 1 and len(metrics) > 1 and DIFFERENCE.search(text):
        lines.append("Bunlar ayrı ölçütler; aynı ölçütte iki model olmadan karşılaştırma farkı vermiyorum.")
    if language == "Turkish" and (rank or DIFFERENCE.search(text) or len(models)>1) and len(set(sample_sizes))>1:
        lines.append("Oranlar farklı sayıda kontrolden geliyor; bu sonuç tek başına genel üstünlük göstermez.")
    unmeasured = OTHER_METRIC.search(text)
    if unmeasured:
        lines.append(f"{unmeasured[0].capitalize()} için doğrulanmış TUTAR verisi yok.")
    return response("\n".join(lines) or NO_DATA, tools)


def guard_model_reply(text, used, question=None):
    """Keep numeric benchmark facts out of unverified model-generated prose."""
    public = next((tool["result"] for tool in used
                   if tool["name"] == "kontrol_ornegi_getir" and "hata" not in tool["result"]), None)
    if public:
        return f"Açık örnek: {public['soru']}\nKontroller: {public['dogru_cevap']}"
    without_names = text
    for name in araclar.model_names():
        without_names = re.sub(re.escape(name), "", without_names, flags=re.I)
    if not NUMERIC_PROSE.search(without_names):
        return text
    if question is None or benchmark_context(question.casefold()):
        return NO_DATA
    # A plain number in everyday conversation is not a benchmark claim.
    claims_score = re.search(r"%\s*\d|yüzde\s+\d|\d\s*/\s*\d", without_names, re.I)
    if claims_score and (benchmark_context(text.casefold()) or re.search(r"\b(?:kli[pb]|video)\w*\b", question, re.I)):
        return NO_DATA
    return text

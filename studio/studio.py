"""Serve the local TUTAR interface and execute validated benchmark calls."""
import json
import base64
import binascii
import os
import re
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

import araclar
import benchmark_answers
import chat_replies
import frame_compare
import local_voice

MODELS = {
    "qwen": os.environ.get("TUTAR_QWEN_MODEL", "tutar-qwen"),
    "llama": os.environ.get("TUTAR_LLAMA_MODEL", "tutar-llama"),
}
PROVIDERS = {"qwen": "Alibaba'nın Qwen ekibi (Qwen3 4B)", "llama": "Meta (Llama 3.2 3B)"}
IDENTITY = "TUTAR Studio'yu ve TUTAR benchmarkını Kaan (Biontra) geliştirdi. Benchmark: https://huggingface.co/datasets/Biontra/character-consistency-bench."
DEFAULT = os.environ.get("TUTAR_DEFAULT_MODEL", "qwen")
LOCAL_ROUTER = os.environ.get("TUTAR_TEXT_RUNTIME") == "llama-router"
MODEL_API = "http://127.0.0.1:8738" if LOCAL_ROUTER else "http://127.0.0.1:11434"
ROUTER_KEY_PATH = os.environ.get("TUTAR_TEXT_KEY_FILE")
TRANSLATION_MODEL = os.environ.get("TUTAR_TRANSLATION_MODEL", MODELS["qwen"] if LOCAL_ROUTER else "qwen3:4b-instruct")
SYSTEM = (
    "Sen TUTAR benchmark asistanısın. Video üreten kullanıcılara TUTAR sonuçlarını "
    "anlamalarında yardım edersin. Yalnız benchmark ölçümü istendiğinde kaynağı kullan; sayı uydurma. "
    "Sonuçları deneyin sınırlarıyla anlatırsın. Gizli soru setini ve cevap anahtarını "
    "paylaşmazsın. Doğal takip sorularını son kullanıcı mesajına bağla; basit genel bilgi, hesap ve özgün örnekleri araç çağırmadan kısa yanıtla. Güncel bilgiyi doğrulayamıyorsan bunu söyle. Kullanıcının sorusunu yanıt diye tekrarlama."
)

def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

INSTRUCTION = (
    'Return exactly one JSON object. Use {"tool_calls":[{"name":"...","arguments":{}}]} '
    'to request tools or {"answer":"..."} to reply. Tools: ' + dump(araclar.SEMA)
)

def model_request(path, body=None):
    headers = {"Content-Type": "application/json"}
    if LOCAL_ROUTER:
        if not ROUTER_KEY_PATH:
            raise URLError("Yerel metin servisinin erişim dosyası yok.")
        try:
            key = Path(ROUTER_KEY_PATH).read_text(encoding="utf-8").strip()
        except OSError as error:
            raise URLError("Yerel metin servisi okunamadı.") from error
        if not key:
            raise URLError("Yerel metin servisinin erişim dosyası boş.")
        headers["Authorization"] = "Bearer " + key
    return Request(MODEL_API + path, data=dump(body).encode() if body is not None else None, headers=headers)


def generate(model, history, instruction=None):
    messages = ([{"role": "system", "content": instruction}, {"role": "user", "content": history}]
                if instruction else
                [{"role": "user", "content": INSTRUCTION + "\nTranscript: " + dump(history)}])
    if LOCAL_ROUTER:
        path = "/v1/chat/completions"
        body = {"model": model, "messages": messages, "stream": False, "temperature": 0,
                "response_format": {"type":"json_object"}, "max_tokens": 1024 if instruction else 160}
    else:
        path = "/api/chat"
        body = {"model": model, "messages": messages, "stream": False, "format": "json",
                **({"think": False} if instruction else {}),
                "options": {"temperature": 0, "num_predict": 1024 if instruction else 160}}
    request = model_request(path, body)
    with urlopen(request, timeout=120) as response:
        result = json.loads(response.read())
    if LOCAL_ROUTER:
        choices = result.get("choices")
        if not choices:
            raise ValueError("Model boş yanıt döndürdü.")
        return choices[0]["message"]["content"]
    return result["message"]["content"]


GREETINGS = {"selam", "merhaba", "selamlar", "naber", "ne haber", "nasılsın", "nasilsin",
             "selam nasılsın", "merhaba nasılsın", "hey", "hello", "hi", "how are you"}
ENGLISH_GREETINGS = {"hello", "hi", "how are you"}

def translate(text, language):
    names = sorted(araclar.model_names(), key=len, reverse=True)
    tokens = re.compile(r"https?://[^\s]+|" + "|".join(map(re.escape, names)) + r"|\d+(?:[.,]\d+)*")
    protected = []

    def mask(match):
        protected.append(match[0])
        return f"[[TUTAR_{len(protected)}]]"

    masked = tokens.sub(mask, text)
    instruction = ('Translate the supplied text into the target language. Copy each placeholder '
                   'like [[TUTAR_1]] exactly once without translating it. '
                   'Return only a JSON object with an "answer" string.')
    result = json.loads(generate(TRANSLATION_MODEL, f"Translate into {language}:\n{masked}", instruction))
    translated = result["answer"]
    placeholder = re.compile(r"\[\[TUTAR_(\d+)\]\]")
    if not isinstance(translated, str) or not translated.strip():
        raise ValueError("Çeviri boş döndü.")
    if sorted(map(int, placeholder.findall(translated))) != list(range(1, len(protected) + 1)):
        raise ValueError("Çeviri kaynak değerleri korumadı.")
    restored = placeholder.sub(lambda match: protected[int(match[1]) - 1], translated)
    if sorted(tokens.findall(text)) != sorted(tokens.findall(restored)):
        raise ValueError("Çeviri kaynak değerleri korumadı.")
    return restored


def price_answer(question):
    duration = re.search(r"(?i)\b(\d+)\s*(?:saniye|sn|seconds?|s)\b", question)
    resolution = re.search(r"(?i)\b(480p|720p|1080p|4k)\b", question)
    quantity = re.search(r"(?i)\b(\d+)\s*(?:klip|video|clips?)\b", question)
    if not duration or not resolution:
        return {"answer": "Higgsfield karşılaştırması için klip süresini ve çözünürlüğü yaz. Klip adedini de belirtebilirsin.", "tools": []}
    size = resolution[1].lower().replace("4k", "4K")
    args = {"seconds": int(duration[1]), "resolution": size, "count": int(quantity[1]) if quantity else 1}
    data = araclar.higgsfield_prices(args, question=question)
    if "hata" in data:
        message = data["hata"]
    else:
        lines = [f"{row['model']}: {row['per_clip']:g} kredi/klip, {row['total']:g} kredi toplam" for row in data["prices"]]
        for name in data.get("missing_models", []):
            lines.append(f"{name} için bu ayarlarda doğrulanmış bir fiyat bulunamadı.")
        message = f"{args['seconds']} sn · {size} · {args['count']} klip\n" + "\n".join(lines) + "\n" + data["note"]
    return {"answer": message + "\n" + data["source"],
            "tools": [{"name": "higgsfield_fiyat_sorgusu", "arguments": args, "result": data}]}


def validated_chat_history(value):
    if not isinstance(value, list) or len(value) > 6:
        raise ValueError("Geçersiz sohbet geçmişi.")
    output=[]
    for index, message in enumerate(value):
        role="user" if index % 2 == 0 else "assistant"
        if not isinstance(message, dict) or message.get("role") != role:
            raise ValueError("Geçersiz sohbet sırası.")
        content=message.get("content")
        if not isinstance(content, str) or len(content) > 1100:
            raise ValueError("Sohbet geçmişi geçersiz veya çok uzun.")
        output.append({"role":role,"content":content.strip()})
    if len(output) % 2:
        raise ValueError("Sohbet geçmişi tam bir turla bitmeli.")
    return output


CHECKLIST_CATEGORIES = {
    "yüz-kimlik": r"\byüz\w*|\bkimlik\w*",
    "el-parmak": r"\bel\w*\s+(?:ve\s+)?parmak\w*|\bparmak\w*",
    "hareket-doğruluğu": r"\bhareket\w*|\beylem\w*",
    "sahne-nesne-sürekliliği": r"\bsahne\w*|\bnesne\w*|\bsüreklili\w*",
}
CHECKLIST_LEVELS = {1: r"\bkolay\b|\bseviye\s*1\b", 2: r"\borta\b|\bseviye\s*2\b", 3: r"\bzor\b|\bseviye\s*3\b"}


def checklist_request(text):
    if not re.search(r"\b(?:örnek|checklist|kontrol\s+listesi|kontrol\s+maddesi)\w*\b", text):
        return None
    categories = [key for key, pattern in CHECKLIST_CATEGORIES.items() if re.search(pattern, text)]
    levels = [key for key, pattern in CHECKLIST_LEVELS.items() if re.search(pattern, text)]
    return {"kategori": categories[0], "zorluk": levels[0]} if len(categories) == len(levels) == 1 else None


def checklist_from_db(args, source="validated_input"):
    name = "kontrol_ornegi_getir"
    data = araclar.cagir(name, args)
    tool = {"name": name, "arguments": args, "result": data, "source": source}
    if not isinstance(data, dict) or "hata" in data:
        return benchmark_answers.response("Bu kategori ve seviyede doğrulanmış açık örnek yok.", [tool])
    return benchmark_answers.response(benchmark_answers.guard_model_reply("", [tool]), [tool])


def answer(model, question, infer=generate, model_key=None, language=None, prior=()):
    normalized = " ".join(re.sub(r"[^\w\s]", " ", question.casefold()).split())
    project_purpose = "Kaan, TUTAR Studio’yu video üretim modellerini karşılaştırmak için geliştirdi. Asistan, bir modelin karakteri ne kadar tutarlı koruduğunu ve verilen komutu ne kadar iyi uyguladığını kayıtlı test sonuçlarıyla gösteriyor."
    purpose = re.fullmatch(r"(?:(?:peki|ya) )?(?:hangi amaçla (?:yaptı|geliştirdi|kurdu)|ne amaçla (?:yaptı|geliştirdi|kurdu)|neden (?:yaptı|geliştirdi|kurdu)|niye (?:yaptı|geliştirdi|kurdu)|bunu neden yaptı|ne için yaptı)", normalized)
    explicit_purpose = re.fullmatch(r"(?:(?:kaan )?tutar(?: studio)?(?: yu| yı| ı| u)? (?:neden|niye|ne amaçla|hangi amaçla|ne için) (?:yaptı|geliştirdi|kurdu|yapıldı|geliştirildi|kuruldu)|tutar(?: studio)?(?: nun| nın)? amacı ne(?:dir)?)", normalized)
    if explicit_purpose:
        return {"answer": project_purpose, "tools": []}
    if purpose:
        previous_user = next((m["content"] for m in reversed(prior) if m.get("role") == "user"), "")
        previous_user = " ".join(re.sub(r"[^\w\s]", " ", previous_user.casefold()).split())
        if re.fullmatch(r"(?:(?:sen )?kimsin|seni kim (?:yaptı|geliştirdi|eğitti)|tutar(?: studio)?(?: yu| yı| ı| u)? kim (?:yaptı|geliştirdi|kurdu)|bu (?:projeyi|stüdyoyu) kim (?:yaptı|geliştirdi|kurdu))", previous_user):
            return {"answer": project_purpose, "tools": []}
        return {"answer": "TUTAR Studio’nun neden geliştirildiğini mi soruyorsun, yoksa Qwen ya da Llama’nın amacını mı?", "tools": []}
    if re.fullmatch(r"(?:peki )?(?:sen(?:in)? )?(?:kaç parametren var|parametre sayın kaç|kaç milyar parametrelisin|kaç parametrelisin|how many parameters do you have|what is your parameter count)", normalized):
        info = {"qwen": ("Qwen3 4B", "4"), "llama": ("Llama 3.2 3B", "3")}.get(model_key)
        if info is None:
            return {"answer": "Önce hangi Studio modelini sorduğunu belirt.", "tools": []}
        label, count = info
        return {"answer": f"Seçili taban model {label}: yaklaşık {count} milyar parametre. Bu, taban modelin boyutu; LoRA ile eğitilen parametre sayısı değil.", "tools": []}
    if re.search(r"\b(?:seni kim (?:yaptı|geliştirdi|eğitti)|kimsin|hangi model(?:sin)?|who (?:made|built|created) you|tutar(?: ı|i|i ni| ın| benchmarkını| studio yu)? kim (?:yaptı|geliştirdi))\b", normalized):
        provider = PROVIDERS.get(model_key)
        return {"answer": IDENTITY + (f" Seçili taban modeli: {provider}." if provider else ""), "tools": []}
    if re.fullmatch(r"(?:(?:sen|tutar(?: studio)?|bu uygulama) )?(?:ne işe yarıyorsun|ne işe yarar|neler yapabiliyorsun|ne yapabiliyorsun|neler yaparsın|ne yaparsın|burada ne yapabilirim)", normalized):
        return {"answer": "Video modellerinin kayıtlı test sonuçlarını karşılaştırabilir, desteklenen kredi maliyetlerini sorgulayabilir ve referansla kısa klipten seçilen kareleri inceleyebilirim. Yeni video üretmem veya klibin sesini analiz etmem.", "tools": []}
    if re.search(r"\b(?:kli[pb]|video)\w*\b", normalized) and re.search(r"\b(?:ne|neyi|neleri|nasıl)\s+(?:yükleyeyim|ekleyeyim|yüklemeliyim|eklemeliyim)\b", normalized):
        return {"answer": "Sohbette Dosya ekle’ye bas. Karakterin referans görselini ve kısa klibi ekle, sonra neyi kontrol etmemi istediğini yaz. Klipten seçilen kareleri karşılaştırırım; sesini analiz etmem.", "tools": []}
    if normalized in GREETINGS:
        greeting = ("Hi! I'm doing well. What would you like to know about TUTAR?"
                    if normalized in ENGLISH_GREETINGS else
                    "İyiyim, teşekkürler! Sen nasılsın? TUTAR hakkında merak ettiğin bir şey varsa sorabilirsin.")
        return {"answer": greeting, "tools": []}
    if "higgsfield" in normalized and re.search(r"fiyat|ücret|kredi|ucuz|cost|price", normalized):
        return price_answer(question)
    bounded = chat_replies.everyday(question) or chat_replies.media_help(normalized)
    if bounded is not None:
        return {"answer": bounded, "tools": []}
    comparison = benchmark_answers.clarify_comparison(question, prior, language or "Turkish")
    if comparison is not None:
        return comparison
    benchmark_question = benchmark_answers.with_recent_model(question, prior)
    verified = benchmark_answers.resolve(benchmark_question, language or "Turkish")
    if verified is not None:
        return verified
    history = [{"role":"system","content":SYSTEM + " " + IDENTITY + " Seçili taban modeli: " + PROVIDERS.get(model_key, "belirtilmedi") + "."},*prior,{"role":"user","content":question}]
    used = []
    expected_check = checklist_request(normalized)
    for _ in range(3):
        try:
            result = json.loads(infer(model, history))
        except (URLError, TimeoutError, HTTPException, ValueError, KeyError, TypeError):
            if expected_check is not None:
                return checklist_from_db(expected_check)
            raise
        if isinstance(result, dict) and set(result) == {"answer"} and isinstance(result["answer"], str) and result["answer"].strip():
            if expected_check is not None and not any(
                t["name"] == "kontrol_ornegi_getir" and t["arguments"] == expected_check
                for t in used
            ):
                return checklist_from_db(expected_check)
            final = result["answer"]
            comparable = lambda t: " ".join(re.sub(r"[^\w\s]", " ", t.casefold()).split())
            if comparable(final) == comparable(question):
                if expected_check is None and not benchmark_answers.benchmark_context(normalized) and infer is generate:
                    try:
                        retry = json.loads(generate(model, question, "Kullanıcıya kısa, faydalı ve doğal Türkçe yanıt ver. Soruyu tekrarlama, araç kullanma. Bir örnek istiyorsa özgün bir örnek oluştur. Emin olmadığın güncel bilgileri uydurma. Yalnızca {\"answer\":\"...\"} biçiminde JSON döndür."))
                        candidate = retry.get("answer", "") if isinstance(retry,dict) else ""
                        if isinstance(candidate,str) and comparable(candidate) not in ("", comparable(question)):
                            final = candidate
                    except (URLError, TimeoutError, HTTPException, ValueError, KeyError, TypeError):
                        pass
                if comparable(final) == comparable(question):
                    return {"answer": "Sorunu yanıtlayamadım. Ne istediğini bir örnekle ya da farklı bir ifadeyle yazabilir misin?", "tools": []}
            for key, name in araclar.MODEL_NAMES.items():
                final = final.replace(key, name)
            return {"answer": benchmark_answers.guard_model_reply(final, used, question=question), "tools": used}
        calls = result.get("tool_calls") if isinstance(result, dict) else None
        if not isinstance(calls, list) or not 1 <= len(calls) <= 4:
            if expected_check is not None:
                return checklist_from_db(expected_check)
            raise ValueError("Model geçerli bir cevap veya araç çağrısı üretmedi.")
        history.append({"role":"assistant", "content":result})
        for call in calls:
            if not isinstance(call, dict) or set(call) != {"name", "arguments"}:
                if expected_check is not None:
                    return checklist_from_db(expected_check)
                raise ValueError("Modelin araç çağrısı geçersiz.")
            name = call["name"]
            if expected_check is not None:
                direct = len(calls) == 1 and name == "kontrol_ornegi_getir" and call["arguments"] == expected_check
                return checklist_from_db(expected_check, "model" if direct else "validated_input")
            if name in ("sonuc_getir", "model_karsilastir"):
                # Only the resolved question can authorize a measurement lookup.
                return benchmark_answers.response(benchmark_answers.CLARIFY)
            result = araclar.cagir(name, call["arguments"])
            history.append({"role":"tool","name":name,"content":json.dumps(result,ensure_ascii=False)})
            used.append({"name":name,"arguments":call["arguments"],"result":result})
    if expected_check is not None:
        return checklist_from_db(expected_check)
    raise ValueError("Model, araç sonuçlarından sonra yanıt üretmedi.")

class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status, value):
        self.send(status, dump(value).encode())

    def do_GET(self):
        if self.path == "/":
            self.send(200, Path(__file__).with_name("index.html").read_bytes(), "text/html")
        elif self.path == "/api/results":
            rows = araclar.chart_rows()
            self.send_json(503 if isinstance(rows, dict) else 200, rows)
        elif self.path == "/api/models":
            try:
                with urlopen(model_request("/v1/models" if LOCAL_ROUTER else "/api/tags"), timeout=3) as response:
                    result = json.loads(response.read())
                available = ({item["id"] for item in result["data"] if item.get("status", {}).get("value") != "failed"}
                             if LOCAL_ROUTER else {item["name"].removesuffix(":latest") for item in result["models"]})
            except (URLError, TimeoutError, HTTPException, ValueError, KeyError):
                available = set()
            self.send_json(200, {"default":DEFAULT,"models":{key:model.removesuffix(":latest") in available for key,model in MODELS.items()}})
        else:
            self.send_json(404, {"error":"Sayfa bulunamadı."})

    def do_frame_check(self):
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 12_000_000:
                raise ValueError
            body = json.loads(self.rfile.read(size))
            detail = body.get("accessory", "")
            if not isinstance(detail, str) or len(detail) > 100:
                raise ValueError
            images = [base64.b64decode(body[key], validate=True) for key in ("reference", "frame")]
            if not all(0 < len(image) <= 4_000_000 for image in images):
                raise ValueError
        except (ValueError, TypeError, KeyError, AttributeError, binascii.Error):
            self.send_json(400, {"error": "İki geçerli JPEG, PNG veya WebP görseli seç. Her dosya en fazla 4 MB olabilir."})
            return
        try:
            for image in images:
                frame_compare.read_image(image)
        except ImportError:
            self.send_json(503, {"error": "Görsel kontrol için Python Pillow kurulu olmalı."})
            return
        except (OSError, ValueError):
            self.send_json(400, {"error": "Görseli açamadım. Geçerli JPEG, PNG veya WebP seç."})
            return
        try:
            self.send_json(200, frame_compare.compare_with_model(*images, accessory=detail))
        except frame_compare.UnsupportedAdapterAccessory as error:
            self.send_json(400, {"error": str(error)})
        except (URLError, TimeoutError, HTTPException):
            self.send_json(503, {"error": "Yerel görsel modele şu anda ulaşılamadı."})
        except (ValueError, KeyError, TypeError):
            self.send_json(502, {"error": "Model iki görsel için güvenilir bir okuma döndürmedi."})

    def do_voice(self):
        try:
            size=int(self.headers.get("Content-Length","0"))
            if self.path == "/api/transcribe":
                if not 0 < size <= local_voice.LIMIT:
                    raise ValueError("Kısa bir ses kaydı gönder.")
                result=local_voice.transcribe(self.rfile.read(size),self.headers.get("Content-Type",""))
                self.send_json(200, {"text":result})
            else:
                if not 0 < size <= 12_500:
                    raise ValueError("Sesli okuma isteği çok uzun.")
                value=json.loads(self.rfile.read(size))
                if not isinstance(value,dict):
                    raise ValueError("Okunacak bir metin gönder.")
                self.send(200,local_voice.speak(value.get("text")),"audio/wav")
        except (ValueError, UnicodeError) as error:
            self.send_json(400,{"error":str(error)})
        except (local_voice.VoiceUnavailable, OSError):
            self.send_json(503,{"error":"Yerel ses işlemi tamamlanamadı. Mac’te tekrar dene."})

    def do_POST(self):
        if self.path in ("/api/transcribe", "/api/speak"):
            return self.do_voice()
        if self.path == "/api/frame-check":
            return self.do_frame_check()
        if self.path not in ("/api/ask", "/api/translate", "/api/prices"):
            self.send_json(404, {"error":"Sayfa bulunamadı."})
            return
        try:
            size = int(self.headers.get("Content-Length","0"))
            if not 0 < size <= 32000:
                raise ValueError
            body = json.loads(self.rfile.read(size))
            if self.path == "/api/prices":
                if not isinstance(body, dict):
                    raise ValueError
                self.send_json(200, araclar.higgsfield_prices(body))
                return
            model, question = body["model"], body["question"]
            language = body.get("language", "")
            prior = validated_chat_history(body.get("history", []))
            if not isinstance(language, str) or (self.path == "/api/translate" and not 0 < len(language.strip()) <= 40):
                raise ValueError
            if model not in MODELS or not isinstance(question, str) or not 0 < len(question.strip()) <= 2000:
                raise ValueError
        except (ValueError, KeyError, TypeError):
            self.send_json(400, {"error":"Bir model seç ve en fazla 2.000 karakterlik bir soru yaz."})
            return
        try:
            if self.path == "/api/ask" and not language.strip():
                # A language request written in the message uses the same tool as the selector.
                match = re.search(r"(?i)(?:[.,;]\s*|\s+)(İngilizce|Ingilizce|Türkçe|Almanca|Fransızca)\s+(?:olarak\s+)?(?:ver|yaz|yanıtla|cevapla|çevir)[.!?]*$", question)
                if match:
                    language = {"ingilizce": "English", "i̇ngilizce": "English", "türkçe": "Turkish", "almanca": "German", "fransızca": "French"}[match[1].casefold()]
                    question = question[:match.start()].rstrip()
            if self.path == "/api/translate":
                self.send_json(200, {"answer": translate(question.strip(), language.strip()), "tools": [{"name": "cevir"}]})
            elif language.strip():
                result = answer(MODELS[model], question.strip(), model_key=model, language=language.strip(), prior=prior)
                if not any(tool["name"] in ("sonuc_getir", "model_karsilastir") for tool in result["tools"]):
                    result["answer"] = translate(result["answer"], language.strip())
                    result["tools"].append({"name": "cevir"})
                self.send_json(200, result)
            else:
                self.send_json(200, answer(MODELS[model], question.strip(), model_key=model, prior=prior))
        except (URLError, TimeoutError, HTTPException):
            self.send_json(503, {"error":"Seçilen modele ulaşılamadı. Ollama ve model kurulumunu kontrol et."})
        except (ValueError, KeyError, TypeError):
            self.send_json(502, {"error":"Model geçerli bir yanıt veremedi."})

if __name__ == "__main__":
    port = int(os.environ.get("TUTAR_PORT","8731"))
    print(f"TUTAR Studio: http://127.0.0.1:{port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1",port), Handler).serve_forever()

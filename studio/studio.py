"""Serve the local TUTAR interface and execute validated benchmark calls."""
import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

import araclar
import benchmark_answers

MODELS = {
    "qwen": os.environ.get("TUTAR_QWEN_MODEL", "tutar-qwen"),
    "llama": os.environ.get("TUTAR_LLAMA_MODEL", "tutar-llama"),
}
PROVIDERS = {"qwen": "Alibaba'nın Qwen ekibi (Qwen3 4B)", "llama": "Meta (Llama 3.2 3B)"}
IDENTITY = "TUTAR Studio'yu ve TUTAR benchmarkını Kaan (Biontra) geliştirdi. Benchmark: https://huggingface.co/datasets/Biontra/character-consistency-bench."
DEFAULT = os.environ.get("TUTAR_DEFAULT_MODEL", "qwen")
TRANSLATION_MODEL = os.environ.get("TUTAR_TRANSLATION_MODEL", "qwen3:4b-instruct")
SYSTEM = (
    "Sen TUTAR benchmark asistanısın. Video üreten kullanıcılara TUTAR sonuçlarını "
    "anlamalarında yardım edersin. Sayı gerektiğinde araç çağırırsın, sayı uydurmazsın. "
    "Sonuçları deneyin sınırlarıyla anlatırsın. Gizli soru setini ve cevap anahtarını "
    "paylaşmazsın; kapsam dışı istekleri kibarca reddedersin."
)

def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

INSTRUCTION = (
    'Return exactly one JSON object. Use {"tool_calls":[{"name":"...","arguments":{}}]} '
    'to request tools or {"answer":"..."} to reply. Tools: ' + dump(araclar.SEMA)
)

def generate(model, history, instruction=None):
    messages = ([{"role": "system", "content": instruction}, {"role": "user", "content": history}]
                if instruction else
                [{"role": "user", "content": INSTRUCTION + "\nTranscript: " + dump(history)}])
    request = Request(
        "http://127.0.0.1:11434/api/chat",
        data=dump({"model": model, "messages": messages, "stream": False, "format": "json",
                   **({"think": False} if instruction else {}), "options": {"temperature": 0, "num_predict": 1024 if instruction else 160}}).encode(),
        headers={"Content-Type":"application/json"},
    )
    with urlopen(request, timeout=120) as response:
        return json.loads(response.read())["message"]["content"]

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


def answer(model, question, infer=generate, model_key=None, language=None):
    normalized = " ".join(re.sub(r"[^\w\s]", " ", question.casefold()).split())
    if re.search(r"\b(?:seni kim (?:yaptı|geliştirdi|eğitti)|kimsin|hangi model(?:sin)?|who (?:made|built|created) you|tutar(?: ı|i|i ni| ın| benchmarkını| studio yu)? kim (?:yaptı|geliştirdi))\b", normalized):
        provider = PROVIDERS.get(model_key)
        return {"answer": IDENTITY + (f" Seçili taban modeli: {provider}." if provider else ""), "tools": []}
    if normalized in GREETINGS:
        greeting = ("Hi! I'm doing well. What would you like to know about TUTAR?"
                    if normalized in ENGLISH_GREETINGS else
                    "İyiyim, teşekkürler! Sen nasılsın? TUTAR hakkında merak ettiğin bir şey varsa sorabilirsin.")
        return {"answer": greeting, "tools": []}
    if "higgsfield" in normalized and re.search(r"fiyat|ücret|kredi|ucuz|cost|price", normalized):
        return price_answer(question)
    verified = benchmark_answers.resolve(question, language or "Turkish")
    if verified is not None:
        return verified
    history = [{"role":"system","content":SYSTEM + " " + IDENTITY + " Seçili taban modeli: " + PROVIDERS.get(model_key, "belirtilmedi") + "."},{"role":"user","content":question}]
    used = []
    for _ in range(3):
        result = json.loads(infer(model, history))
        if isinstance(result, dict) and set(result) == {"answer"} and isinstance(result["answer"], str) and result["answer"].strip():
            final = result["answer"]
            for key, name in araclar.MODEL_NAMES.items():
                final = final.replace(key, name)
            return {"answer": benchmark_answers.guard_model_reply(final, used), "tools": used}
        calls = result.get("tool_calls") if isinstance(result, dict) else None
        if not isinstance(calls, list) or not 1 <= len(calls) <= 4:
            raise ValueError("Model geçerli bir cevap veya araç çağrısı üretmedi.")
        history.append({"role":"assistant", "content":result})
        for call in calls:
            if not isinstance(call, dict) or set(call) != {"name", "arguments"}:
                raise ValueError("Modelin araç çağrısı geçersiz.")
            name = call["name"]
            if name in ("sonuc_getir", "model_karsilastir"):
                # Only the resolved question can authorize a measurement lookup.
                return benchmark_answers.response(benchmark_answers.CLARIFY)
            result = araclar.cagir(name, call["arguments"])
            history.append({"role":"tool","name":name,"content":json.dumps(result,ensure_ascii=False)})
            used.append({"name":name,"arguments":call["arguments"],"result":result})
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
                with urlopen("http://127.0.0.1:11434/api/tags", timeout=3) as response:
                    available = {item["name"].removesuffix(":latest") for item in json.loads(response.read())["models"]}
            except (URLError, TimeoutError):
                available = set()
            self.send_json(200, {"default":DEFAULT,"models":{key:model.removesuffix(":latest") in available for key,model in MODELS.items()}})
        else:
            self.send_json(404, {"error":"Sayfa bulunamadı."})

    def do_POST(self):
        if self.path not in ("/api/ask", "/api/translate", "/api/prices"):
            self.send_json(404, {"error":"Sayfa bulunamadı."})
            return
        try:
            size = int(self.headers.get("Content-Length","0"))
            if not 0 < size <= 12000:
                raise ValueError
            body = json.loads(self.rfile.read(size))
            if self.path == "/api/prices":
                if not isinstance(body, dict):
                    raise ValueError
                self.send_json(200, araclar.higgsfield_prices(body))
                return
            model, question = body["model"], body["question"]
            language = body.get("language", "")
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
                result = answer(MODELS[model], question.strip(), model_key=model, language=language.strip())
                if not any(tool["name"] in ("sonuc_getir", "model_karsilastir") for tool in result["tools"]):
                    result["answer"] = translate(result["answer"], language.strip())
                    result["tools"].append({"name": "cevir"})
                self.send_json(200, result)
            else:
                self.send_json(200, answer(MODELS[model], question.strip(), model_key=model))
        except (URLError, TimeoutError):
            self.send_json(503, {"error":"Seçilen modele ulaşılamadı. Ollama ve model kurulumunu kontrol et."})
        except (ValueError, KeyError):
            self.send_json(502, {"error":"Model geçerli bir yanıt veremedi."})

if __name__ == "__main__":
    port = int(os.environ.get("TUTAR_PORT","8731"))
    print(f"TUTAR Studio: http://127.0.0.1:{port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1",port), Handler).serve_forever()

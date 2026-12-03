"""Serve the local TUTAR interface and execute validated benchmark calls."""
import json
import os
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

import araclar

MODELS = {
    "qwen": os.environ.get("TUTAR_QWEN_MODEL", "tutar-qwen"),
    "llama": os.environ.get("TUTAR_LLAMA_MODEL", "tutar-llama"),
}
DEFAULT = os.environ.get("TUTAR_DEFAULT_MODEL", "qwen")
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

def generate(model, history):
    request = Request(
        "http://127.0.0.1:11434/api/chat",
        data=dump({"model": model, "messages": [
            {"role":"user", "content":INSTRUCTION + "\nTranscript: " + dump(history)}
        ], "stream":False, "format":"json", "options":{"temperature":0, "num_predict":160}}).encode(),
        headers={"Content-Type":"application/json"},
    )
    with urlopen(request, timeout=120) as response:
        return json.loads(response.read())["message"]["content"]

GREETINGS = {"selam", "merhaba", "selamlar", "naber", "ne haber", "nasılsın", "nasilsin",
             "selam nasılsın", "merhaba nasılsın", "hey", "hello", "hi", "how are you"}
ENGLISH_GREETINGS = {"hello", "hi", "how are you"}

def answer(model, question, infer=generate):
    normalized = " ".join(re.sub(r"[^\w\s]", " ", question.casefold()).split())
    if normalized in GREETINGS:
        greeting = ("Hi! I'm doing well. What would you like to know about TUTAR?"
                    if normalized in ENGLISH_GREETINGS else
                    "İyiyim, teşekkürler! Sen nasılsın? TUTAR hakkında merak ettiğin bir şey varsa sorabilirsin.")
        return {"answer": greeting, "tools": []}
    history = [{"role":"system","content":SYSTEM},{"role":"user","content":question}]
    used = []
    for _ in range(3):
        result = json.loads(infer(model, history))
        if isinstance(result, dict) and set(result) == {"answer"} and isinstance(result["answer"], str) and result["answer"].strip():
            return {"answer": result["answer"], "tools": used}
        calls = result.get("tool_calls") if isinstance(result, dict) else None
        if not isinstance(calls, list) or not 1 <= len(calls) <= 4:
            raise ValueError("Model geçerli bir cevap veya araç çağrısı üretmedi.")
        history.append({"role":"assistant", "content":result})
        for call in calls:
            if not isinstance(call, dict) or set(call) != {"name", "arguments"}:
                raise ValueError("Modelin araç çağrısı geçersiz.")
            name = call["name"]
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
        if self.path != "/api/ask":
            self.send_json(404, {"error":"Sayfa bulunamadı."})
            return
        try:
            size = int(self.headers.get("Content-Length","0"))
            if not 0 < size <= 12000:
                raise ValueError
            body = json.loads(self.rfile.read(size))
            model, question = body["model"], body["question"]
            if model not in MODELS or not isinstance(question, str) or not 0 < len(question.strip()) <= 2000:
                raise ValueError
        except (ValueError, KeyError, TypeError):
            self.send_json(400, {"error":"Bir model seç ve en fazla 2.000 karakterlik bir soru yaz."})
            return
        try:
            self.send_json(200, answer(MODELS[model], question.strip()))
        except (URLError, TimeoutError):
            self.send_json(503, {"error":"Seçilen modele ulaşılamadı. Ollama ve model kurulumunu kontrol et."})
        except (ValueError, KeyError):
            self.send_json(502, {"error":"Model geçerli bir yanıt veremedi."})

if __name__ == "__main__":
    port = int(os.environ.get("TUTAR_PORT","8731"))
    print(f"TUTAR Studio: http://127.0.0.1:{port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1",port), Handler).serve_forever()

#!/usr/bin/env python3
"""Compare non-biometric styling details via a local vision service."""
import base64
import io
import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener, urlopen

MODEL = 'qwen3-vl:2b-instruct'
FIELDS = ('sac', 'kiyafet', 'aksesuar')
STATES = ('korundu', 'degisti', 'gorulmuyor')
COLORS = dict(pink="pembe", white="beyaz", blue="mavi", red="kırmızı", black="siyah",
              brown="kahverengi", gray="gri", green="yeşil", yellow="sarı", orange="turuncu",
              purple="mor", blonde="sarı", cyan="camgöbeği", beige="bej", hidden=None)
PROMPT = ("Describe only what is visibly inside the image; do not infer anything cropped out. "
          "In order, give the main hair color, main shirt color, and color of the {accessory}. "
          "Use the word hidden for each item not visible. "
          "Answer with three comma-separated English words, nothing else.")

def read_image(file):
    from PIL import Image, ImageOps
    if isinstance(file, bytes):
        file = io.BytesIO(file)
        size = file.getbuffer().nbytes
    else:
        size = file.stat().st_size
    if size > 12_000_000:
        raise ValueError('Görsel dosyası 12 MB sınırını aşıyor.')
    with Image.open(file, formats=('JPEG','PNG','WEBP')) as source:
        if source.width * source.height > 16_000_000:
            raise ValueError('Görsel boyutu 16 megapiksel sınırını aşıyor.')
        image = ImageOps.exif_transpose(source).convert('RGB')
        image.thumbnail((384,640))
    return image

def encode_image(file):
    out = io.BytesIO()
    read_image(file).save(out, format="JPEG", quality=92)
    return base64.b64encode(out.getvalue()).decode("ascii")


def parse_colors(content):
    answer = content.casefold().strip().removesuffix('.')
    words = [color.replace('grey','gray').replace('blond','blonde') if color in ('grey','blond') else color
             for color in re.split(r'[\s,;]+', answer)]
    if len(words) != 3 or any(color not in COLORS for color in words):
        raise ValueError('Görsel model üç güvenilir renk gözlemi döndürmedi.')
    return [COLORS[color] for color in words]


def color_comparison(left, right):
    out = {}
    for field, a, b in zip(FIELDS, left, right, strict=True):
        if a is None or b is None:
            state = 'gorulmuyor'
        else:
            state = 'korundu' if a == b else 'degisti'
        out[field] = {'durum': state, 'kanit': f"Referans: {a or 'seçilemiyor'}. Kare: {b or 'seçilemiyor'}."}
    return validate(out)


def validate(value):
    if not isinstance(value, dict) or set(value) != set(FIELDS):
        raise ValueError('Model beklenen üç görsel kontrolü vermedi.')
    for row in value.values():
        if (not isinstance(row, dict) or set(row) != {'durum','kanit'}
            or row['durum'] not in STATES or not isinstance(row['kanit'], str)
            or not row['kanit'].strip() or len(row['kanit']) > 500):
            raise ValueError('Model geçerli bir durum ve görsel kanıt vermedi.')
    return value

def observe(image, detail):
    request = Request('http://127.0.0.1:11434/api/chat', data=json.dumps({
        'model': MODEL, 'stream': False, 'keep_alive': '60s',
        'messages': [{'role': 'user', 'content': PROMPT.format(accessory=detail),
                      'images': [encode_image(image)]}],
        'options': {'temperature': 0, 'seed': 42, 'num_ctx': 2048, 'num_predict': 55},
    }).encode(), headers={'Content-Type': 'application/json'})
    with urlopen(request, timeout=70) as response:
        raw = json.load(response)
    return parse_colors(raw.get('message', {}).get('content', ''))


class UnsupportedAdapterAccessory(ValueError):
    """An accessory outside the configured adapter’s scope."""


class _BlockRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _adapter_settings():
    endpoint = os.environ.get('TUTAR_FRAME_ADAPTER_URL', '').strip()
    label = os.environ.get('TUTAR_FRAME_ADAPTER_MODEL', '').strip()
    if not endpoint and not label:
        return None
    if not endpoint or not label or len(label) > 120 or any(ord(ch) < 32 for ch in label):
        raise ValueError('Adaptör için yerel adres ve model etiketi birlikte ayarlanmalı.')
    address = urlsplit(endpoint)
    if (address.scheme != 'http' or address.hostname not in ('127.0.0.1', '::1')
        or address.port is None or not address.path.startswith('/') or address.username is not None
        or address.password is not None or address.query or address.fragment
        or any(ch.isspace() or ord(ch) < 32 for ch in endpoint)):
        raise ValueError('Görsel adaptör sadece yerel (loopback) HTTP adresini kullanabilir.')
    return endpoint, label


def _compare_adapter(endpoint, reference, frame, accessory):
    request = Request(endpoint, data=json.dumps({
        'reference': encode_image(reference), 'frame': encode_image(frame), 'accessory': accessory,
    }).encode(), headers={'Content-Type': 'application/json'}, method='POST')
    # Private images must never follow a redirect or pass through an external proxy.
    opener = build_opener(ProxyHandler({}), _BlockRedirects())
    try:
        with opener.open(request, timeout=120) as response:
            raw = response.read(65_537)
    except HTTPError as error:
        error.close()
        if error.code == 400:
            raise UnsupportedAdapterAccessory(
                'Bu deneysel model yalnızca boyun aksesuarlarını karşılaştırıyor.'
            ) from None
        if error.code == 422:
            raise ValueError('Model iki görsel için güvenilir bir okuma döndürmedi.') from None
        raise URLError(f"Görsel adaptör HTTP {error.code} döndürdü.") from None
    if len(raw) > 65_536:
        raise ValueError('Görsel adaptörün yanıtı çok büyük.')
    payload = json.loads(raw)
    if not isinstance(payload, dict) or 'result' not in payload:
        raise ValueError('Görsel adaptör doğrulanabilir bir sonuç döndürmedi.')
    return validate(payload['result'])


def compare_with_model(reference, frame, accessory=""):
    settings = _adapter_settings()
    accessory = accessory.strip()[:100]
    if settings:
        endpoint, label = settings
        return {'mode': 'adapter', 'model': label,
                'result': _compare_adapter(endpoint, reference, frame, accessory)}
    detail = accessory or 'most prominent visible accessory'
    return {'mode': 'color-baseline', 'model': MODEL,
            'result': color_comparison(observe(reference, detail), observe(frame, detail))}


def compare(reference, frame, accessory=""):
    return compare_with_model(reference, frame, accessory)['result']

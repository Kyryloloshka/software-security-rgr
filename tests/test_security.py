# -*- coding: utf-8 -*-
"""Регресійні тести захищеності (РГР, варіант 4).

Кожен тест кодує безпечну поведінку підтвердженої вразливості: він НЕ проходить
на вразливому коді (стенд baseline) і проходить на виправленому (стенд fixed).
Ціль обирається змінною TARGET_BASE (типово baseline на 127.0.0.1:5050).

Запуск:
    TARGET_BASE=http://127.0.0.1:5050 pytest -q   # очікувано провали
    TARGET_BASE=http://127.0.0.1:5051 pytest -q   # очікувано успіх
"""
import datetime
import os
import warnings

import jwt
import requests

warnings.filterwarnings("ignore")

BASE = os.environ.get("TARGET_BASE", "http://127.0.0.1:5050")
WEAK_HMAC = "secret"  # ключ, зашитий у вразливій версії


def _login_token():
    r = requests.post(BASE + "/login", json={"username": "admin", "password": "admin123"}, timeout=10)
    assert r.status_code == 200, "легітимний вхід admin має працювати (функційна регресія)"
    return r.headers["Authorization"]


def _forged_token(key, iss="we45"):
    now = datetime.datetime.utcnow()
    payload = {"user": "attacker", "exp": now + datetime.timedelta(minutes=60),
               "nbf": now, "iss": iss, "iat": now}
    tok = jwt.encode(payload, key, algorithm="HS256")
    return tok if isinstance(tok, str) else tok.decode()


def test_v1_jwt_signature_enforced():
    """V1 CWE-347: токен із НЕВІРНИМ підписом не повинен давати доступ до /get."""
    bogus = _forged_token("totally-wrong-key")
    r = requests.get(BASE + "/get/2", headers={"Authorization": bogus}, timeout=10)
    assert r.status_code == 403, "недійсний підпис має відхилятися (403), отримано %d" % r.status_code
    assert "cc_num" not in r.text


def test_v2_token_forgery_rejected():
    """V2 CWE-321: токен, підписаний відомим слабким ключем 'secret', має
    відхилятися суворою перевіркою /fetch/customer."""
    tok = _forged_token(WEAK_HMAC)
    r = requests.post(BASE + "/fetch/customer", json={"id": 1},
                      headers={"Authorization": tok}, timeout=10)
    assert r.status_code == 403, "підроблений ключем 'secret' токен має відхилятися, отримано %d" % r.status_code


def test_v4_sql_injection_blocked():
    """V4 CWE-89: тавтологія в пошуку не повинна повертати всі записи."""
    tok = _login_token()
    r = requests.post(BASE + "/search", json={"search": "zzz' OR '1'='1"},
                      headers={"Authorization": tok}, timeout=10)
    assert r.status_code == 200
    rows = r.json()
    assert isinstance(rows, list) and len(rows) == 0, \
        "ін'єкція тавтології повернула %d рядків (очікувано 0)" % len(rows)


def test_v5_ssti_not_evaluated():
    """V5 CWE-94: вираз шаблону в URL не повинен обчислюватися сервером."""
    r = requests.get(BASE + "/zz/{{7*7}}", timeout=10)
    assert "49" not in r.text, "вираз {{7*7}} було обчислено до 49 (SSTI активна)"


def test_v6_yaml_safe_load():
    """V6 CWE-502: YAML-пейлоад з конструктором Python не повинен виконуватися."""
    marker = "RGR-YAML-RCE-PROOF"
    doc = "!!python/object/apply:subprocess.check_output\n- ['echo','%s']\n" % marker
    files = {"file": ("payload.yaml", doc, "application/x-yaml")}
    r = requests.post(BASE + "/yaml_hammer", files=files, timeout=15)
    assert marker not in r.text, "YAML-пейлоад виконав команду ОС (десеріалізація небезпечна)"


def test_functional_login_and_search():
    """Функційна регресія: легітимний вхід і пошук наявного користувача працюють."""
    tok = _login_token()
    # беремо наявного користувача через /fetch і шукаємо його за username
    who = requests.post(BASE + "/fetch/customer", json={"id": 1},
                        headers={"Authorization": tok}, timeout=10)
    assert who.status_code == 200
    uname = who.json()["username"]
    r = requests.post(BASE + "/search", json={"search": uname},
                      headers={"Authorization": tok}, timeout=10)
    assert r.status_code == 200
    rows = r.json()
    assert any(uname == row[2] for row in rows), "пошук наявного користувача має повертати його запис"

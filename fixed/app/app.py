# -*- coding: utf-8 -*-
"""Виправлена версія навчального застосунку (РГР, варіант 4).

Кожне виправлення позначено коментарем "ВИПРАВЛЕНО Vn (CWE-xxx)" і відповідає
підтвердженій вразливості зі звіту. Поведінка легітимних маршрутів збережена;
змінено лише небезпечні місця. Невикористаний маршрут завантаження .docx
(/xxe_uploader, поверхня XXE) прибрано як зайву поверхню атаки.
"""
from flask import session, Flask, jsonify, request, Response, render_template, url_for, escape
from flask_sqlalchemy import SQLAlchemy
import jwt
from jwt.exceptions import DecodeError, MissingRequiredClaimError, InvalidTokenError
import json
import datetime
import os
import random
import base64

from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import text
from faker import Faker
import yaml

from tornado.wsgi import WSGIContainer
from tornado.httpserver import HTTPServer
from tornado.ioloop import IOLoop

app_port = os.environ.get('APP_PORT', 5050)

app = Flask(__name__, template_folder='templates')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///test.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# ВИПРАВЛЕНО V2/V3 (CWE-798/CWE-321): секрети більше не зашиті в коді. Ключі
# беруться зі змінних середовища. Якщо їх не задано, генерується випадковий
# ключ на час роботи процесу — у коді немає передбачуваного значення, яке міг
# би знати зловмисник.
def _secret(name):
    val = os.environ.get(name)
    if not val:
        val = base64.b64encode(os.urandom(32)).decode('ascii')
    return val

app.secret_key = _secret('FLASK_SECRET_KEY')
app.config['JWT_SIGNING_KEY'] = _secret('JWT_SIGNING_KEY')

db = SQLAlchemy(app)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True)
    password = db.Column(db.String(200))

    def __repr__(self):
        return "<User {0}>".format(self.username)


class Customer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(80))
    last_name = db.Column(db.String(80))
    email = db.Column(db.String(80))
    ccn = db.Column(db.String(80), nullable=True)
    username = db.Column(db.String(80))
    password = db.Column(db.String(200))

    def __repr__(self):
        return "<User {0} {1}>".format(self.first_name, self.last_name)


@app.before_first_request
def setup_users():
    db.create_all()
    if not User.query.first():
        user = User()
        user.username = 'admin'
        # ВИПРАВЛЕНО V7 (CWE-916): пароль зберігається як стійкий геш (PBKDF2),
        # а не у відкритому вигляді / MD5.
        user.password = generate_password_hash('admin123')
        db.session.add(user)
        db.session.commit()
    if not Customer.query.first():
        for i in range(0, 5):
            fake = Faker()
            cust = Customer()
            cust.first_name = fake.first_name()
            cust.last_name = fake.last_name()
            cust.email = fake.simple_profile(sex=None)['mail']
            cust.username = fake.simple_profile(sex=None)['username']
            cust.password = str(base64.b64encode(os.urandom(16)))
            cust.ccn = fake.credit_card_number(card_type=None)
            db.session.add(cust)
            db.session.commit()


def get_exp_date():
    return datetime.datetime.utcnow() + datetime.timedelta(minutes=240)


def verify_jwt(token):
    """ВИПРАВЛЕНО V1 (CWE-347): єдина функція перевірки токена. Підпис і
    стандартні твердження (exp, nbf, iss) перевіряються ЗАВЖДИ. Окремої
    insecure_verify із verify=False більше немає."""
    try:
        decoded = jwt.decode(token, app.config['JWT_SIGNING_KEY'],
                             issuer='we45', leeway=10, algorithms=['HS256'])
        return decoded
    except (DecodeError, MissingRequiredClaimError, InvalidTokenError):
        return None


@app.errorhandler(404)
def pnf(e):
    # ВИПРАВЛЕНО V5 (CWE-94/CWE-79): дані користувача (URL) НЕ підставляються у
    # шаблон як код. render_template_string прибрано; URL екрановано як текст.
    body = (u"<html><head><title>Error</title></head><body>"
            u"<h1>Oops that page doesn't exist!!</h1><h3>%s</h3>"
            u"</body></html>") % escape(request.url)
    return body, 404


def has_no_empty_params(rule):
    default = rule.defaults if rule.defaults is not None else ()
    arguments = rule.arguments if rule.arguments is not None else ()
    return len(default) >= len(arguments)


@app.route('/', methods=['GET'])
def sitemap():
    links = []
    for rule in app.url_map.iter_rules():
        if ("GET" in rule.methods or "POST" in rule.methods) and has_no_empty_params(rule):
            if 'static' not in rule.endpoint:
                url = url_for(rule.endpoint, **(rule.defaults or {}))
                links.append((url, rule.endpoint, ','.join(rule.methods)))
    return render_template('index.html', urls=links)


@app.route('/register/user', methods=['POST'])
def reg_customer():
    try:
        content = request.json
        if content:
            username = content['username']
            password = content['password']
            # ВИПРАВЛЕНО V7 (CWE-916): стійкий геш замість MD5.
            hash_pass = generate_password_hash(password)
            new_user = User(username=username, password=hash_pass)
            db.session.add(new_user)
            db.session.commit()
            return jsonify({'Created': 'User: {0} has been created'.format(username)}), 200
    except Exception:
        return jsonify({'Error': 'Unable to create user'}), 400


@app.route('/login', methods=['POST'])
def login():
    try:
        content = request.json
        username = content['username']
        password = content['password']
        auth_user = User.query.filter_by(username=username).first()
        # ВИПРАВЛЕНО V7 (CWE-916): порівняння за стійким гешем, сталий час.
        if auth_user and check_password_hash(auth_user.password, password):
            auth_token = jwt.encode(
                {'user': username, 'exp': get_exp_date(),
                 'nbf': datetime.datetime.utcnow(), 'iss': 'we45',
                 'iat': datetime.datetime.utcnow()},
                app.config['JWT_SIGNING_KEY'], algorithm='HS256')
            if isinstance(auth_token, bytes):
                auth_token = auth_token.decode('ascii')
            resp = Response(json.dumps({'Authenticated': True, "User": username}))
            resp.headers['Authorization'] = auth_token
            resp.status_code = 200
            resp.mimetype = 'application/json'
            return resp
        return jsonify({'Error': 'No User here...'}), 404
    except Exception:
        return jsonify({'Error': 'Unable to recognize Input'}), 404


@app.route('/fetch/customer', methods=['POST'])
def fetch_customer():
    token = request.headers.get('Authorization')
    if not token or not verify_jwt(token):
        return jsonify({'Error': 'Invalid Token'}), 403
    content = request.json
    if not content:
        return jsonify({'Error': 'Invalid Request'}), 400
    customer_record = Customer.query.get(content['id'])
    if not customer_record:
        return jsonify({'Error': 'No Customer Found'}), 404
    return jsonify({'id': customer_record.id, 'firstname': customer_record.first_name,
                    'lastname': customer_record.last_name, 'email': customer_record.email,
                    'cc_num': customer_record.ccn, 'username': customer_record.username}), 200


@app.route('/get/<cust_id>', methods=['GET'])
def get_customer(cust_id):
    token = request.headers.get('Authorization')
    # ВИПРАВЛЕНО V1 (CWE-347): перевірка підпису через verify_jwt замість
    # insecure_verify (verify=False). Недійсний підпис відхиляється.
    if not token or not verify_jwt(token):
        return jsonify({'Error': 'Invalid Token'}), 403
    customer_record = Customer.query.get(cust_id)
    if not customer_record:
        return jsonify({'Error': 'No Customer Found'}), 404
    return jsonify({'id': customer_record.id, 'firstname': customer_record.first_name,
                    'lastname': customer_record.last_name, 'email': customer_record.email,
                    'cc_num': customer_record.ccn, 'username': customer_record.username}), 200


@app.route('/search', methods=['POST'])
def search_customer():
    token = request.headers.get('Authorization')
    if not token or not verify_jwt(token):
        return jsonify({'Error': 'Invalid Token'}), 403
    content = request.json
    if not content:
        return jsonify({'Error': 'Invalid Request'}), 400
    search_term = content['search']
    # ВИПРАВЛЕНО V4 (CWE-89): параметризований запит із прив'язкою значення
    # замість конкатенації рядка.
    q = text("SELECT first_name, last_name, username FROM customer WHERE username = :u")
    results = [list(row) for row in db.engine.execute(q, u=search_term)]
    return jsonify(results), 200


@app.route("/yaml")
def yaml_upload():
    return render_template('yaml_test.html')


@app.route("/yaml_hammer", methods=['POST'])
def yaml_hammer():
    ydata = None
    if request.method == "POST":
        f = request.files['file']
        rand = random.randint(1, 100)
        fname = str(rand) + secure_filename(f.filename)
        file_path = os.path.join(os.getcwd(), 'Files', fname)
        f.save(file_path)
        with open(file_path, 'r') as yfile:
            y = yfile.read()
        # ВИПРАВЛЕНО V6 (CWE-502): safe_load не інстанціює довільні типи Python,
        # тому конструктори на кшталт !!python/object відхиляються.
        try:
            ydata = yaml.safe_load(y)
        except yaml.YAMLError:
            return jsonify({'Error': 'Invalid YAML'}), 400
    return render_template('view.html', name=json.dumps(ydata))


if __name__ == "__main__":
    http_server = HTTPServer(WSGIContainer(app))
    http_server.listen(app_port)
    IOLoop.instance().start()

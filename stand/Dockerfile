# Збірка навчальної цілі аудиту (Vulnerable Flask App, варіант 4).
# Базовий образ і версії залежностей відтворюють стан, у якому вразливості
# керування сесіями (непідтверджений підпис JWT, слабкий ключ) є відтворюваними:
# PyJWT 1.5.2 ще дозволяє verify=False.
FROM python:2.7.14-jessie

WORKDIR /apps/
COPY app/ /apps/

# Встановлюємо лише залежності, які справді імпортує app.py. Прибрано важкі й
# нерелевантні пакети (MySQL-python, grequests, gevent, zapv2) — вони не
# впливають на поведінку вразливих маршрутів і не встановлюються на сучасних
# індексах. Решту версій збережено з оригіналу.
RUN pip install -U "pip<21" "setuptools<45" \
 && pip install \
      Flask==0.12.2 Flask-SQLAlchemy==2.2 SQLAlchemy==1.1.11 \
      Werkzeug==0.14.1 Jinja2==2.9.6 MarkupSafe==1.0 itsdangerous==0.24 click==6.7 \
      PyJWT==1.5.2 Faker==0.7.17 python-docx==0.8.5 PyYAML==3.12 \
      tornado==4.5.1 lxml==4.2.1 python-dateutil==2.6.0 six==1.10.0

EXPOSE 5050
ENTRYPOINT ["python"]
CMD ["app.py"]

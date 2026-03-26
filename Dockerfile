FROM python:3.12.1-alpine3.19

WORKDIR /app

RUN apk add --no-cache curl

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY tests/tavern/requirements.txt /app/tests/tavern/requirements.txt
RUN pip install --no-cache-dir -r /app/tests/tavern/requirements.txt

COPY src /app/src
COPY tests/tavern /app/tests/tavern

EXPOSE 80

RUN chmod +x /app/src/start.sh

ENTRYPOINT ["/app/src/start.sh"]

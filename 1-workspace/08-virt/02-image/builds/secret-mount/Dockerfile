# ビルドの秘密のマウント（BuildKit が要る）：その RUN のあいだだけ /run/secrets/tok に見える
FROM python:3.14-slim
RUN --mount=type=secret,id=tok sh -c 'echo "token の長さ: $(wc -c < /run/secrets/tok)"'
RUN useradd --uid 10001 --no-create-home app
COPY app.py /app/app.py
USER 10001
CMD ["python", "/app/app.py"]

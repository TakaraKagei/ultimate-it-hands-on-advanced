# 秘密のファイルを入れて、使ったあと消した（つもり）
FROM python:3.14-slim
COPY secret.env /app/secret.env
RUN . /app/secret.env && echo "token の長さ: ${#API_TOKEN}" && rm /app/secret.env
COPY app.py /app/app.py
CMD ["python", "/app/app.py"]

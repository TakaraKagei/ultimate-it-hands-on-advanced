# 秘密をビルドの引数で渡した
FROM python:3.14-slim
ARG API_TOKEN
RUN echo "token の長さ: ${#API_TOKEN}" > /tmp/len.txt
COPY app.py /app/app.py
CMD ["python", "/app/app.py"]

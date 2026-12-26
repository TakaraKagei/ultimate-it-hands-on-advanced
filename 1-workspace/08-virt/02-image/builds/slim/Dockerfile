# 小さい土台・root でない利用者・exec の形
FROM python:3.14-slim
RUN useradd --uid 10001 --no-create-home app
COPY app.py /app/app.py
USER 10001
CMD ["python", "/app/app.py"]

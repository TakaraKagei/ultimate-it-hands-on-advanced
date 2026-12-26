# 秘密は前の段だけで使い、できたものだけを次の段に写す
FROM python:3.14-slim AS build
COPY secret.env /tmp/secret.env
RUN . /tmp/secret.env && echo "built with a token" > /tmp/artifact.txt

FROM python:3.14-slim
RUN useradd --uid 10001 --no-create-home app
COPY --from=build /tmp/artifact.txt /app/artifact.txt
COPY app.py /app/app.py
USER 10001
CMD ["python", "/app/app.py"]

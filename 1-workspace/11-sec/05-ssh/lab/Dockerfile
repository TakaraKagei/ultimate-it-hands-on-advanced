# 11-05 の練習用の SSH サーバー（踏み台と、社内のサーバーに同じものを使う）
FROM alpine:3.23
RUN apk add --no-cache openssh-server \
 && adduser -D -s /bin/sh deploy && adduser -D -s /bin/sh jump \
 && sed -i -e 's/^deploy:!/deploy:*/' -e 's/^jump:!/jump:*/' /etc/shadow \
 && mkdir -p /etc/ssh/lab
COPY sshd_config /etc/ssh/sshd_config
# 設定のファイルは、起動の前に docker cp で入れる。持ち主を root にしてから sshd を動かす
CMD ["sh", "-c", "chown -R root:root /etc/ssh/lab && chmod -R go-w /etc/ssh/lab && exec /usr/sbin/sshd -D -e"]

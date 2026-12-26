#!/bin/sh
# 練習用の証明書を作る（Linux の実験室の中で動かす）。秘密鍵は certs/ にだけ置き、Git には入れない（.gitignore）。
#   sh tools/make_ca.sh
# 作るもの：
#   ca.crt            店のための認証局（CA）
#   server.crt        注文の API のサーバー（orders.shop.test・127.0.0.1）
#   store-001.crt     駅前店の端末（期限内）
#   store-002.crt     公園店の端末（期限切れ）
#   store-009.crt     閉店した店の端末（CA は正しいが、今は許可していない）
#   rogue-ca.crt / rogue.crt   知らない認証局と、それが出した端末の証明書
#   fake.crt          にせのサーバー（自分で自分に署名）
set -e
mkdir -p certs && cd certs
rm -f ./*.crt ./*.key ./*.csr ./*.srl
EC="-newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes"

openssl req -x509 $EC -keyout ca.key -out ca.crt -days 3650 -subj "/O=Cafe Shop/CN=Cafe Shop Root CA" 2>/dev/null
openssl req -x509 $EC -keyout rogue-ca.key -out rogue-ca.crt -days 3650 -subj "/O=Unknown/CN=Unknown CA" 2>/dev/null

issue() {  # issue 名前 subject CA の名前 追加の引数...
  name=$1; subj=$2; ca=$3; shift 3
  openssl req -x509 $EC -keyout "$name.key" -out "$name.crt" -subj "$subj" \
    -CA "$ca.crt" -CAkey "$ca.key" "$@" 2>/dev/null
}
issue server "/O=Cafe Shop/CN=orders.shop.test" ca -days 90 \
  -addext "subjectAltName=DNS:orders.shop.test,IP:127.0.0.1" -addext "extendedKeyUsage=serverAuth"
issue store-001 "/O=Cafe Shop/OU=stores/CN=store-001" ca -days 90 -addext "extendedKeyUsage=clientAuth"
issue store-002 "/O=Cafe Shop/OU=stores/CN=store-002" ca \
  -not_before 20260101000000Z -not_after 20260401000000Z -addext "extendedKeyUsage=clientAuth"
issue store-009 "/O=Cafe Shop/OU=stores/CN=store-009" ca -days 90 -addext "extendedKeyUsage=clientAuth"
issue rogue "/O=Cafe Shop/OU=stores/CN=store-001" rogue-ca -days 90 -addext "extendedKeyUsage=clientAuth"
openssl req -x509 $EC -keyout fake.key -out fake.crt -days 90 -subj "/O=Cafe Shop/CN=orders.shop.test" \
  -addext "subjectAltName=DNS:orders.shop.test,IP:127.0.0.1" 2>/dev/null
ls
echo "certs/ に証明書を作りました"

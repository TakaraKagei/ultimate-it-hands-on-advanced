#!/bin/sh
# 練習用：同じネットワークの中からの、複製の接続を許す（ポートは外に開けない）
echo "host replication all all trust" >> "$PGDATA/pg_hba.conf"

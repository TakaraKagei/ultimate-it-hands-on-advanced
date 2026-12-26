# 年末セールに向けた Kubernetes の設定（山田）

年末セールで、注文の API へのアクセスが平日の 3 倍になります。Kubernetes に移したので、次のように設定しました。値は `review/values-yamada.yaml` です。

1. HPA を入れたので、アクセスが増えれば自動で台数が増えます。CPU の requests は、決めるのが難しいので書いていません（limits も書かなければ、好きなだけ使えます）。
2. 安心のため、Deployment にも `replicas: 3` を書きました。HPA と両方あれば、どちらかが効きます。
3. セール中に `helm upgrade` で値を少し変えることがあります。台数は HPA が覚えているので、変わりません。
4. あいさつの文（GREETING）は ConfigMap にしました。ConfigMap を変えれば、すぐに全部の Pod に反映されます。
5. DB のパスワードは values に書きました。Kubernetes の Secret は暗号化されていると聞いたので、Secret にしなくても、Helm で入れれば同じです。
6. イメージは `latest` にしました。毎回いちばん新しいものが動くので、版をそろえる手間がいりません。
7. 準備ができたかの確かめ（readinessProbe）は、起動が速いので付けていません。
8. 入口は Ingress（ingress-nginx）にします。いちばん情報が多いので安心です。
9. 失敗したら `helm rollback` で戻せるので、本番に入れる前の `helm template` での確認はいりません。

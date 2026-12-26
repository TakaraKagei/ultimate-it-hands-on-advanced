/* 後輩の山田さんが書いたベンチマーク（A01-COMP-002-R1 で調べる対象）
 *
 * 山田さんの報告：「会員を80万人に増やしても、会員データを読む速さは変わりません。
 * 1人分128バイトの配列を、1万人分から80万人分まで大きくして測りましたが、
 * どれも1人あたりほぼ0ナノ秒でした。キャッシュのことは気にしなくて大丈夫です」
 *
 *   cc -O2 -o member_bench review/member_bench.c && ./member_bench
 *
 * 本番の使い方：アプリから届く会員番号は、ばらばら。番号の会員のポイントを1人ずつ読む。
 */
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

typedef struct {
    long id;
    long points;
    char name[112];   /* 1人分で128バイト */
} Member;

static double now_ns(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1e9 + t.tv_nsec;
}

int main(void) {
    long counts[] = {10000, 100000, 800000};
    for (int c = 0; c < 3; c++) {
        long n = counts[c];
        Member *m = calloc(n, sizeof(Member));
        for (long i = 0; i < n; i++) {
            m[i].id = i;
            m[i].points = i % 500;
        }
        long reads = 10000000;
        long total = 0;
        double t0 = now_ns();
        for (long k = 0; k < reads; k++) {
            total += m[k % n].points;      /* 会員を1人ずつ読む */
        }
        double t1 = now_ns();
        printf("%7ld人  1人あたり %.3f ns\n", n, (t1 - t0) / reads);
        free(m);
    }
    return 0;
}

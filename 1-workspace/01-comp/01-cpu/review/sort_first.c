/* 後輩の山田さんが書いたベンチマーク（A01-COMP-001-R1 で調べる対象）
 *
 * 山田さんの報告：「売上の明細を集計する前に、金額を並べ替えておくと、10倍速くなります。
 * 分岐予測が当たるようになるからです。本番の集計にも入れましょう」
 *
 *   cc -O2 -o sort_first review/sort_first.c && ./sort_first
 *
 * 本番の集計について：
 *   - 明細は、集計のたびに新しく届く（並べ替えは、毎回必要）
 *   - 本番の集計の関数は、下の total() から __asm__ の行を除いたもので、-O2 でコンパイルしている
 */
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

#define N 100000
#define REPS 2000

static double now_ns(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1e9 + t.tv_nsec;
}

static int cmp(const void *a, const void *b) {
    return *(const unsigned char *)a - *(const unsigned char *)b;
}

static long total(const unsigned char *v) {
    long s = 0;
    for (long i = 0; i < N; i++) {
        if (v[i] >= 128) {
            s += v[i];
            __asm__ volatile("");
        }
    }
    return s;
}

int main(void) {
    static unsigned char fresh[N], work[N];
    srand(1);
    double plain = 0, sorted = 0;
    for (int r = 0; r < REPS; r++) {
        for (int i = 0; i < N; i++) fresh[i] = rand() & 255;   /* 新しい明細が届く */

        double t0 = now_ns();
        total(fresh);
        plain += now_ns() - t0;

        for (int i = 0; i < N; i++) work[i] = fresh[i];
        qsort(work, N, 1, cmp);
        t0 = now_ns();
        total(work);
        sorted += now_ns() - t0;
    }
    printf("そのまま     %.3f ns/件\n", plain / ((double)REPS * N));
    printf("並べ替えて   %.3f ns/件\n", sorted / ((double)REPS * N));
    printf("速くなった倍率 %.1f 倍\n", plain / sorted);
    return 0;
}

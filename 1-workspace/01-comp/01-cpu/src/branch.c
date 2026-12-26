/* 分岐予測を測る（01章01。最初からあるファイル）
 *
 *   cc -O1 -o branch src/branch.c
 *   ./branch sorted 100000      # 並べた数で「128以上なら足す」
 *   ./branch random 100000      # ばらばらの数で、同じ計算
 *   ./branch period 8 100000    # 長さ8の「足す・足さない」の型をくり返す
 *
 * 出力は2行。1個あたりの時間（ナノ秒）。
 *   branchy  …  必ず分岐する書き方（コンパイラが分岐を消せない）
 *   plain    …  ふつうの書き方（コンパイラが、分岐を消すかどうかを決める）
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static double now_ns(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1e9 + t.tv_nsec;
}

static int cmp(const void *a, const void *b) {
    return *(const unsigned char *)a - *(const unsigned char *)b;
}

int main(int argc, char **argv) {
    if (argc < 3) {
        fprintf(stderr, "使い方: %s sorted|random N  または  %s period P N\n", argv[0], argv[0]);
        return 1;
    }
    int period = 0;
    long n;
    if (strcmp(argv[1], "period") == 0) {
        period = atoi(argv[2]);
        n = atol(argv[3]);
    } else {
        n = atol(argv[2]);
    }
    unsigned char *v = malloc(n);
    srand(42);
    if (period > 0) {
        unsigned char *pat = malloc(period);
        for (int i = 0; i < period; i++) pat[i] = (rand() & 1) ? 200 : 50;
        for (long i = 0; i < n; i++) v[i] = pat[i % period];
        free(pat);
    } else {
        for (long i = 0; i < n; i++) v[i] = rand() & 255;
        if (strcmp(argv[1], "sorted") == 0) qsort(v, n, 1, cmp);
    }
    long reps = 200000000 / n + 1;
    volatile long sink = 0;
    double t0 = now_ns();
    for (long r = 0; r < reps; r++) {
        long s = 0;
        for (long i = 0; i < n; i++) {
            if (v[i] >= 128) {
                s += v[i];
                __asm__ volatile("");   /* 何もしない命令。これがあると、分岐を消せない */
            }
        }
        sink += s;
    }
    double t1 = now_ns();
    for (long r = 0; r < reps; r++) {
        long s = 0;
        for (long i = 0; i < n; i++) {
            if (v[i] >= 128) {
                s += v[i];
            }
        }
        sink += s;
    }
    double t2 = now_ns();
    printf("branchy %.4f\n", (t1 - t0) / ((double)reps * n));
    printf("plain %.4f\n", (t2 - t1) / ((double)reps * n));
    free(v);
    return 0;
}

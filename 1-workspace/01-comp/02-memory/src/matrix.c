/* 表を読む順番で、速さが変わるか（01章02。最初からあるファイル）
 *
 *   cc -O1 -o matrix src/matrix.c
 *   ./matrix 2048
 *
 * N×N の整数の表（Cでは、1行ずつ順にメモリに並ぶ）の合計を、
 * 行の順（横に読む）と、列の順（縦に読む）で求める。
 * 出力は「row 値」「col 値」の2行。1マスあたりの時間（ナノ秒）。
 */
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static double now_ns(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1e9 + t.tv_nsec;
}

static long sum_rows(const long *a, long n) {
    long s = 0;
    for (long i = 0; i < n; i++)
        for (long j = 0; j < n; j++)
            s += a[i * n + j];      /* 隣のマスへ：住所が 8 バイトずつ進む */
    return s;
}

static long sum_cols(const long *a, long n) {
    long s = 0;
    for (long j = 0; j < n; j++)
        for (long i = 0; i < n; i++)
            s += a[i * n + j];      /* 下のマスへ：住所が n×8 バイトずつ飛ぶ */
    return s;
}

int main(int argc, char **argv) {
    long n = argc > 1 ? atol(argv[1]) : 2048;
    long *a = malloc(n * n * sizeof(long));
    for (long i = 0; i < n * n; i++) a[i] = i % 10;
    long reps = 200000000 / (n * n) + 1;
    volatile long sink = 0;
    double warm = now_ns();
    while (now_ns() - warm < 3e8) sink += sum_rows(a, n);
    double t0 = now_ns();
    for (long r = 0; r < reps; r++) sink += sum_rows(a, n);
    double t1 = now_ns();
    for (long r = 0; r < reps; r++) sink += sum_cols(a, n);
    double t2 = now_ns();
    printf("row %.3f\n", (t1 - t0) / ((double)reps * n * n));
    printf("col %.3f\n", (t2 - t1) / ((double)reps * n * n));
    free(a);
    return 0;
}

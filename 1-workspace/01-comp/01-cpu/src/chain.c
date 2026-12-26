/* 計算の「待ち」を測る（01章01。最初からあるファイル）
 *
 *   cc -O1 -o chain src/chain.c
 *   ./chain 100000
 *
 * 同じ数の足し算を、足す先（acc）を1つ・2つ・4つ・8つに分けて行い、
 * 足し算1回あたりの時間（ナノ秒）を「accK 値」の形で出す。
 * 1つだと、前の足し算の答えが出るまで、次の足し算を始められない。
 */
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static double now_ns(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1e9 + t.tv_nsec;
}

static double sum1(const double *x, long n) {
    double a = 0;
    for (long i = 0; i < n; i++) a += x[i];
    return a;
}

static double sum2(const double *x, long n) {
    double a = 0, b = 0;
    for (long i = 0; i < n; i += 2) {
        a += x[i];
        b += x[i + 1];
    }
    return a + b;
}

static double sum4(const double *x, long n) {
    double a = 0, b = 0, c = 0, d = 0;
    for (long i = 0; i < n; i += 4) {
        a += x[i];
        b += x[i + 1];
        c += x[i + 2];
        d += x[i + 3];
    }
    return a + b + c + d;
}

static double sum8(const double *x, long n) {
    double a = 0, b = 0, c = 0, d = 0, e = 0, f = 0, g = 0, h = 0;
    for (long i = 0; i < n; i += 8) {
        a += x[i];
        b += x[i + 1];
        c += x[i + 2];
        d += x[i + 3];
        e += x[i + 4];
        f += x[i + 5];
        g += x[i + 6];
        h += x[i + 7];
    }
    return a + b + c + d + e + f + g + h;
}

int main(int argc, char **argv) {
    long n = argc > 1 ? atol(argv[1]) : 100000;
    n -= n % 8;
    double *x = malloc(n * sizeof(double));
    for (long i = 0; i < n; i++) x[i] = 1.0 + (i % 7) * 1e-3;
    long reps = 100000000 / n + 1;
    double (*fns[4])(const double *, long) = {sum1, sum2, sum4, sum8};
    int ks[4] = {1, 2, 4, 8};
    volatile double sink = 0;
    for (int k = 0; k < 4; k++) {
        double t0 = now_ns();
        for (long r = 0; r < reps; r++) sink += fns[k](x, n);
        printf("acc%d %.4f\n", ks[k], (now_ns() - t0) / ((double)reps * n));
    }
    free(x);
    return 0;
}

/* メモリを読む時間を測る：ポインタをたどる（01章02。最初からあるファイル）
 *
 *   cc -O2 -o chase src/chase.c
 *   ./chase 65536          # 64KB の範囲を、ばらばらの順にたどる
 *   ./chase 65536 seq      # 同じ範囲を、前から順にたどる
 *
 * 範囲を 128 バイトずつの「区画」に分け、各区画に「次に読む区画の番号」を書いておく。
 * 次の番号は、読んでみるまで分からない。だから、1回読み終わるまで、次を読み始められない。
 * 出力は「ns_per_load 値」の1行。1回読むのにかかった時間（ナノ秒）。
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define SLOT 128   /* 区画の大きさ（バイト）。この教材のMacのキャッシュラインの大きさに合わせた */

static double now_ns(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1e9 + t.tv_nsec;
}

/* 0〜n-1 を、1つの大きな輪になるようにならべる（Sattolo のアルゴリズム） */
static void make_cycle(size_t *order, size_t n) {
    for (size_t i = 0; i < n; i++) order[i] = i;
    for (size_t i = n - 1; i > 0; i--) {
        size_t j = ((size_t)rand() << 31 ^ (size_t)rand()) % i;
        size_t t = order[i]; order[i] = order[j]; order[j] = t;
    }
}

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "使い方: %s 範囲のバイト数 [seq]\n", argv[0]);
        return 1;
    }
    size_t bytes = strtoull(argv[1], NULL, 10);
    int seq = argc > 2 && strcmp(argv[2], "seq") == 0;
    size_t n = bytes / SLOT;
    if (n < 2) n = 2;
    char *mem = aligned_alloc(SLOT, n * SLOT);
    size_t *order = malloc(n * sizeof(size_t));
    srand(7);
    if (seq) {
        for (size_t i = 0; i < n; i++) order[i] = i;
    } else {
        make_cycle(order, n);   /* order[i] の次に読むのは order[i] の値の区画 */
    }
    /* 区画 i の先頭に、次の区画の住所を書く */
    for (size_t i = 0; i < n; i++) {
        size_t next = seq ? (i + 1) % n : order[i];
        *(char **)(mem + i * SLOT) = mem + next * SLOT;
    }
    free(order);

    long loads = 20000000;
    char *p = mem;
    /* 0.3秒ほど空回りして温める（はじめは、CPUが遅いことがある） */
    double warm = now_ns();
    while (now_ns() - warm < 3e8) {
        for (int k = 0; k < 100000; k++) p = *(char **)p;
    }
    double t0 = now_ns();
    for (long i = 0; i < loads; i++) p = *(char **)p;
    double t1 = now_ns();
    printf("ns_per_load %.3f\n", (t1 - t0) / loads);
    if (p == NULL) puts("");   /* p を使って、ループが消されないようにする */
    free(mem);
    return 0;
}

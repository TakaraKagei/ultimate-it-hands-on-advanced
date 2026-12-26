"""裏で重い処理を、ときどき動かす（全部のCPUで、忙しい時間と休む時間をでたらめに繰り返す）。"""
import multiprocessing as mp, os, random, time, sys
def worker(seed, until):
    rng = random.Random(seed)
    while time.time() < until:
        end = time.time() + rng.uniform(0.05, 0.4)
        x = 0
        while time.time() < end: x += 1
        time.sleep(rng.uniform(0.05, 0.4))
if __name__ == "__main__":
    until = time.time() + float(sys.argv[1])
    ps = [mp.Process(target=worker, args=(i, until)) for i in range(os.cpu_count())]
    for p in ps: p.start()
    for p in ps: p.join()

"""文字単位の小さな言語モデル（14章13。最初からあるファイル）。

前の ctx 文字から、次の1文字を当てます。層を部品（Embedding・Linear・Tanh）として並べ、
部品ごとに forward（前へ）と backward（後ろへ）を持たせています（14章03・04と同じ考え方）。

    import lm
    vocab = lm.Vocab([text1, text2])
    X, y = lm.windows(vocab.encode(text1), ctx=8)
    model = lm.LM(len(vocab), ctx=8)
    lm.train(model, X, y, steps=3000, rng=np.random.default_rng(0))
    print(lm.evaluate(model, X, y))                  # 平均の損失（交差エントロピー）

部品の決まり：
    forward(x) → 出力、backward(g) → 入力への勾配（自分の勾配は self.grads に入れる）
    params：学習する配列のリスト、grads：その勾配のリスト（同じ順番）
    trainable：False なら、学習しない（固定する）
"""

import numpy as np


class Vocab:
    def __init__(self, texts):
        chars = sorted(set("".join(texts)))
        self.itos = ["<unk>"] + chars
        self.stoi = {c: i for i, c in enumerate(self.itos)}

    def __len__(self):
        return len(self.itos)

    def encode(self, text):
        return np.array([self.stoi.get(c, 0) for c in text])

    def decode(self, ids):
        return "".join(self.itos[i] for i in ids)


def windows(ids, ctx):
    """ids から、(前の ctx 文字, 次の1文字) の組を全部作る。"""
    idx = np.arange(len(ids) - ctx)[:, None] + np.arange(ctx)[None, :]
    return ids[idx], ids[ctx:]


class Embedding:
    def __init__(self, vocab, dim, rng):
        self.W = rng.normal(0, 0.1, (vocab, dim))
        self.params, self.grads, self.trainable = [self.W], [np.zeros_like(self.W)], True

    def forward(self, idx):
        self.idx = idx
        return self.W[idx].reshape(len(idx), -1)

    def backward(self, g):
        gW = np.zeros_like(self.W)
        np.add.at(gW, self.idx, g.reshape(*self.idx.shape, -1))
        self.grads = [gW]
        return None


class Linear:
    def __init__(self, n_in, n_out, rng):
        self.W = rng.normal(0, 1 / np.sqrt(n_in), (n_in, n_out))
        self.b = np.zeros(n_out)
        self.params, self.grads, self.trainable = [self.W, self.b], [np.zeros_like(self.W), np.zeros_like(self.b)], True

    def forward(self, x):
        self.x = x
        return x @ self.W + self.b

    def backward(self, g):
        self.grads = [self.x.T @ g, g.sum(0)]
        return g @ self.W.T


class Tanh:
    params, grads, trainable = [], [], False

    def forward(self, x):
        self.y = np.tanh(x)
        return self.y

    def backward(self, g):
        return g * (1 - self.y ** 2)


class LM:
    def __init__(self, vocab, ctx=8, dim=16, hidden=128, seed=0):
        rng = np.random.default_rng(seed)
        self.vocab, self.ctx = vocab, ctx
        self.layers = [Embedding(vocab, dim, rng), Linear(ctx * dim, hidden, rng), Tanh(),
                       Linear(hidden, hidden, rng), Tanh(), Linear(hidden, vocab, rng)]

    def forward(self, idx):
        h = idx
        for layer in self.layers:
            h = layer.forward(h)
        return h

    def loss(self, idx, y):
        """平均の交差エントロピーと、logits への勾配を返す。"""
        z = self.forward(idx)
        z = z - z.max(1, keepdims=True)
        p = np.exp(z)
        p /= p.sum(1, keepdims=True)
        loss = float(-np.log(p[np.arange(len(y)), y] + 1e-12).mean())
        p[np.arange(len(y)), y] -= 1
        return loss, p / len(y)

    def backward(self, g):
        for layer in reversed(self.layers):
            g = layer.backward(g)

    def trainable(self):
        """学習する (配列, 部品, 番号) のリスト。"""
        return [(p, layer, i) for layer in self.layers if layer.trainable for i, p in enumerate(layer.params)]

    def n_trainable(self):
        return int(sum(p.size for p, _, _ in self.trainable()))


class Adam:
    def __init__(self, lr=1e-3):
        self.lr, self.m, self.v, self.t = lr, {}, {}, 0

    def step(self, model):
        self.t += 1
        for p, layer, i in model.trainable():
            g = layer.grads[i]
            k = id(p)
            self.m[k] = 0.9 * self.m.get(k, 0) + 0.1 * g
            self.v[k] = 0.999 * self.v.get(k, 0) + 0.001 * g * g
            mh = self.m[k] / (1 - 0.9 ** self.t)
            vh = self.v[k] / (1 - 0.999 ** self.t)
            p -= self.lr * mh / (np.sqrt(vh) + 1e-8)


def train(model, X, y, steps, rng, lr=1e-3, batch=128, opt=None):
    """ランダムに選んだ batch 組で、steps 回学習する。損失のリストを返す。"""
    opt = opt or Adam(lr)
    losses = []
    for _ in range(steps):
        i = rng.integers(0, len(X), batch)
        loss, g = model.loss(X[i], y[i])
        model.backward(g)
        opt.step(model)
        losses.append(loss)
    return losses


def evaluate(model, X, y, batch=2048):
    total = 0.0
    for s in range(0, len(X), batch):
        loss, _ = model.loss(X[s:s + batch], y[s:s + batch])
        total += loss * len(X[s:s + batch])
    return total / len(X)


def generate(model, vocab, prompt, n, rng, temperature=0.8):
    ids = list(vocab.encode(prompt))
    for _ in range(n):
        ctx = np.array([([0] * model.ctx + ids)[-model.ctx:]])
        z = model.forward(ctx)[0] / temperature
        p = np.exp(z - z.max())
        ids.append(int(rng.choice(len(p), p=p / p.sum())))
    return vocab.decode(ids)

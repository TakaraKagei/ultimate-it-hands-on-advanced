"""小さな GPT を学習させ、文を作る（A01-AIML-008-H2 の模範解答）。"""

import numpy as np

import gpt


def get_batch(data: np.ndarray, ctx: int, batch: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """data（番号の1次元配列）から、長さ ctx の切り出しを batch 個取る。y は x を1つ右へずらしたもの。"""
    starts = rng.integers(0, len(data) - ctx, batch)
    x = np.stack([data[s:s + ctx] for s in starts])
    y = np.stack([data[s + 1:s + ctx + 1] for s in starts])
    return x, y


class Adam:
    """勾配の向きの平均と大きさの平均を覚えておき、パラメータごとに歩幅を調整する更新方法。"""

    def __init__(self, params: dict, lr: float = 3e-3, betas: tuple = (0.9, 0.99), eps: float = 1e-8):
        self.params, self.lr, self.betas, self.eps, self.t = params, lr, betas, eps, 0
        self.m = {k: np.zeros_like(p.data) for k, p in params.items()}
        self.v = {k: np.zeros_like(p.data) for k, p in params.items()}

    def zero_grad(self) -> None:
        for p in self.params.values():
            p.grad[...] = 0.0

    def step(self) -> None:
        self.t += 1
        b1, b2 = self.betas
        for k, p in self.params.items():
            self.m[k] = b1 * self.m[k] + (1 - b1) * p.grad
            self.v[k] = b2 * self.v[k] + (1 - b2) * p.grad**2
            m_hat = self.m[k] / (1 - b1**self.t)
            v_hat = self.v[k] / (1 - b2**self.t)
            p.data -= self.lr * m_hat / (np.sqrt(v_hat) + self.eps)


def evaluate(P: dict, cfg: dict, data: np.ndarray, batches: int = 8, batch: int = 32, seed: int = 123) -> float:
    rng = np.random.default_rng(seed)
    return float(np.mean([gpt.loss(P, cfg, *get_batch(data, cfg["ctx"], batch, rng)).data for _ in range(batches)]))


def train(data: np.ndarray, cfg: dict, *, steps: int, batch: int = 32, lr: float = 3e-3, seed: int = 0,
          eval_data: np.ndarray | None = None, eval_every: int = 100) -> tuple[dict, list[dict]]:
    """学習して、(パラメータ, 記録のリスト) を返す。記録は eval_every 回ごとの {step, train, eval}。"""
    rng = np.random.default_rng(seed)
    P = gpt.init(cfg, seed)
    opt = Adam(P, lr)
    history, recent = [], []
    for step in range(1, steps + 1):
        x, y = get_batch(data, cfg["ctx"], batch, rng)
        opt.zero_grad()
        L = gpt.loss(P, cfg, x, y)
        L.backward()
        opt.step()
        recent.append(float(L.data))
        if step % eval_every == 0 or step == steps:
            rec = {"step": step, "train": float(np.mean(recent))}
            if eval_data is not None:
                rec["eval"] = evaluate(P, cfg, eval_data)
            history.append(rec)
            recent = []
    return P, history


def generate(P: dict, cfg: dict, ids: list[int], n: int, rng: np.random.Generator) -> list[int]:
    """ids の続きを n トークン作り、ids と合わせたリストを返す。読むのは最後の ctx トークンだけ。"""
    ids = list(ids)
    for _ in range(n):
        x = np.array([ids[-cfg["ctx"]:]])
        logits, _ = gpt.forward(P, cfg, x)
        z = logits.data[0, -1]
        p = np.exp(z - z.max())
        ids.append(int(rng.choice(len(p), p=p / p.sum())))
    return ids

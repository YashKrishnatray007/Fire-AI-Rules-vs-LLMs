import random
import time

from .quality import KINDS, clean, detect, inject, train
from .snapshot import load


def data():
    counts, raw = load()
    model = train(clean(raw[:3000]), raw[:3000])
    held = clean(raw[6000:])
    random.Random(73).shuffle(held)
    batches = [held[i : i + 100] for i in range(0, 2500, 100)]
    assert len(raw) == 9000 and all(len(b) == 100 for b in batches)
    return counts, raw, model, batches


def benchmark(model, batches, family):
    result = {}
    baseline = [detect(b, model, family) for b in batches]
    for kind in KINDS:
        hits = total = 0
        seconds = 0
        example = ""
        for j, b in enumerate(batches):
            dirty, ids = inject(b, kind, 0.1, j)
            assert ids == {i for i, row in enumerate(dirty) if row != b[i]}, kind
            start = time.perf_counter()
            found = detect(dirty, model, family)[kind]
            seconds += time.perf_counter() - start
            hits += len(ids & found.keys())
            total += len(ids)
            if found:
                example = next(iter(found.values()))
        fp = sum(len(a[kind]) for a in baseline)
        n = sum(map(len, batches))
        result[kind] = (hits / total, fp / n, n / seconds, example)
    return result


def mixed(model, batches):
    # Pool independent fault blocks in one stream. Time the entire detector including clean traffic.
    stream = []
    for i, b in enumerate(batches):
        kind = KINDS[i % len(KINDS)]
        dirty, ids = inject(b, kind, 0.1, 100 + i)
        assert ids == {i for i, row in enumerate(dirty) if row != b[i]}
        stream.extend([(dirty, kind, ids), (b, None, set())])
    start = time.perf_counter()
    hits = total = alerts = clean_alerts = 0
    for b, k, ids in stream:
        flags = detect(b, model, "hybrid")
        if k:
            hits += len(ids & flags[k].keys())
            total += len(ids)
        else:
            clean_alerts += len(set().union(*flags.values()))
        alerts += len(set().union(*flags.values()))
    elapsed = time.perf_counter() - start
    return hits, total, alerts, clean_alerts, len(stream) * 100 / elapsed

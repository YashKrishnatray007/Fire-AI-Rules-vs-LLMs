"""Broader descriptor substitutions and sensitivity to batch prevalence."""

from random import Random

from .quality import detect, inject


def stress(model, batches):
    lines = [
        "## Sensitivity checks",
        "",
        "These tests reuse the evaluation batches and are exploratory. They measure sensitivity to new error patterns. They are not independent estimates of deployment accuracy.",
        "",
        "|Fault pattern|Rate|Changed|Caught|Recall|Unchanged rows flagged|Precision proxy|",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for fault in ["category", "nulls", "zip", "pii"]:
        for rate in [0.01, 0.05, 0.2]:
            tp = fp = n = 0
            for j, batch in enumerate(batches):
                dirty, ids = inject(batch, fault, rate, 203 + j)
                if fault == "category":
                    rng = Random(j)
                    for i in sorted(ids):
                        # A descriptor from a different complaint may still be valid.
                        choices = [
                            r["descriptor"]
                            for r in batch
                            if r["complaint_type"] != batch[i]["complaint_type"]
                            and r["descriptor"] != batch[i]["descriptor"]
                        ]
                        dirty[i]["descriptor"] = rng.choice(choices)
                if fault == "pii":
                    for index, i in enumerate(sorted(ids)):
                        dirty[i]["resolution_description"] = (
                            batch[i]["resolution_description"]
                            + " "
                            + [
                                "(212) 555-0157",
                                "My name is Sam Rivera",
                                "Please ask for Taylor Reed at reception.",
                                "user+test@example.org",
                            ][index % 4]
                        )
                assert ids == {i for i, row in enumerate(dirty) if row != batch[i]}
                flags = detect(dirty, model, "hybrid")[fault].keys()
                tp += len(ids & flags)
                fp += len(flags - ids)
                n += len(ids)
            precision = f"{tp / (tp + fp):.1%}" if tp + fp else "—"
            lines.append(f"|{fault}|{rate:.0%}|{n}|{tp}|{tp / n:.1%}|{fp}|{precision}|")
    return lines + [
        "",
        "The broader descriptor experiment borrows a different descriptor from a different category. Some substitutions can be valid. Precision treats unchanged rows as clean. Counts are proxies for operational triage. A single missing descriptor should rarely trigger a batch spike. Personal names without an attribution pattern can evade detection.",
        "",
    ]

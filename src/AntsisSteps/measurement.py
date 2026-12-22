"""Numerical evaluation, independent of VISA transport and report formatting."""
import json
from statistics import mean


def summarize(samples, nominal, low, high):
    values = list(samples)
    result = {
        "sample_count": len(values),
        "sample_values": json.dumps(values, separators=(",", ":")),
        "nominal_value": nominal,
        "average": "", "minimum": "", "maximum": "",
        "deviation_pct": "", "out_of_limit_count": 0,
    }
    if values:
        avg = float(mean(values))
        result.update(
            average=avg, minimum=min(values), maximum=max(values),
            deviation_pct=round((avg - nominal) / nominal * 100, 6),
            out_of_limit_count=sum(not low <= v <= high for v in values),
        )
    return result

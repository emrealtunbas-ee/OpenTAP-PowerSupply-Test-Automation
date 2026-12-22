"""Self-contained, offline HTML report with annotated voltage trend plots."""
from html import escape
import json
import math


def esc(value):
    return escape(str(value), quote=True)


def fmt(value, digits=3):
    if value == "" or value is None:
        return "—"
    try:
        number = float(value)
        return f"{number:.{digits}f}" if math.isfinite(number) else "—"
    except (ValueError, TypeError):
        return esc(value)


def trend_chart(row):
    samples = json.loads(row.get("sample_values") or "[]")
    if not samples:
        return '<div class="empty">No measurements acquired.</div>'
    try:
        low, high, nominal = map(float, (row["lower_limit"], row["upper_limit"], row["nominal_value"]))
    except (TypeError, ValueError):
        return '<div class="empty">Invalid measurement limits.</div>'
    vals = [low, high, nominal, *samples]
    if not all(math.isfinite(v) for v in vals) or high < low:
        return '<div class="empty">Invalid measurement limits.</div>'
    mn, mx = min(vals), max(vals)
    gap = max((mx - mn) * 0.15, 0.015)
    mn, mx = mn-gap, mx+gap
    if not math.isfinite(mx-mn) or mx <= mn:
        return '<div class="empty">Values exceed displayable range. See CSV.</div>'
    left, right, top, bottom = 76, 692, 24, 203
    x = lambda i: left+(right-left)*i/max(1,len(samples)-1) if len(samples)>1 else (left+right)/2
    y = lambda v: bottom-(bottom-top)*(v-mn)/(mx-mn)
    svg = [f'<svg viewBox="0 0 720 258" role="img" aria-label="{esc(row["step"])} voltage by sample with limits">']
    svg.append(f'<rect x="{left}" y="{y(high):.2f}" width="{right-left}" height="{max(0,y(low)-y(high)):.2f}" fill="#d1fae5"/>')
    for i in range(5):
        val = mn+(mx-mn)*i/4
        ypos = y(val)
        svg.append(f'<line x1="{left}" x2="{right}" y1="{ypos:.2f}" y2="{ypos:.2f}" stroke="#dce3e9"/>')
        svg.append(f'<text x="{left-8}" y="{ypos+4:.2f}" text-anchor="end" font-size="11">{val:.3f}</text>')
    for val,color in ((low,"#16834c"),(high,"#16834c"),(nominal,"#64748b")):
        svg.append(f'<line x1="{left}" x2="{right}" y1="{y(val):.2f}" y2="{y(val):.2f}" stroke="{color}" stroke-dasharray="5 4"/>')
    svg.append(f'<line x1="{left}" x2="{right}" y1="{bottom}" y2="{bottom}" stroke="#64748b"/>')
    if len(samples)>1:
        points=" ".join(f"{x(i):.2f},{y(v):.2f}" for i,v in enumerate(samples))
        svg.append(f'<polyline points="{points}" fill="none" stroke="#2563eb" stroke-width="2"/>')
    for i,v in enumerate(samples):
        color="#16834c" if low <= v <= high else "#dc2626"
        svg.append(f'<circle cx="{x(i):.2f}" cy="{y(v):.2f}" r="4" fill="{color}"><title>Sample {i+1}: {v:.3f} V</title></circle>')
    ticks = sorted(set([0,len(samples)-1,*[round((len(samples)-1)*i/4) for i in range(1,4)]]))
    for i in ticks:
        svg.append(f'<text x="{x(i):.2f}" y="{bottom+17}" font-size="11" text-anchor="middle">{i+1}</text>')
    svg.append(f'<text x="{(left+right)/2}" y="248" text-anchor="middle" font-size="12">Sample index</text><text x="13" y="14" font-size="12">Volts</text></svg>')
    return "".join(svg)


def render_html(rows, scenario, overall, serial, run_id, requested_samples, settling, retry_limit):
    measurements = [r for r in rows if r["step"] in ("Measure 5 V","Measure 3.3 V")]
    sections=[]
    for row in measurements:
        result=esc(row["step_result"])
        cards=[("Average (V)",fmt(row.get("average",""))),("Minimum (V)",fmt(row.get("minimum",""))),
               ("Maximum (V)",fmt(row.get("maximum",""))),("Deviation (%)",fmt(row.get("deviation_pct",""))),
               ("Samples",esc(row.get("sample_count",0))),("Outside limits",esc(row.get("out_of_limit_count",0)))]
        metrics="".join(f'<div><small>{label}</small><strong>{value}</strong></div>' for label,value in cards)
        sections.append(f'<section><h2>{esc(row["step"])} <span class="status {result}">{result}</span></h2>'
                        f'<p>Nominal: {fmt(row.get("nominal_value",""))} V · Acceptance: {fmt(row["lower_limit"])}–{fmt(row["upper_limit"])} V</p>'
                        f'<div class="metrics">{metrics}</div>{trend_chart(row)}'
                        '<p class="legend"><span class="band"></span> Acceptance band · <span class="green"></span> In limit · '
                        '<span class="red"></span> Out of limit · dashed gray: nominal</p></section>')
    steps="".join(f'<tr><td>{esc(r["step"])}</td><td>{esc(r["measured_value"])} {esc(r["unit"])}</td>'
                  f'<td class="{esc(r["step_result"])}">{esc(r["step_result"])}</td><td>{esc(r.get("retry_count",0))}</td>'
                  f'<td>{esc(r["error_message"])}{(" | "+esc(r.get("retry_details",""))) if r.get("retry_details") else ""}</td></tr>' for r in rows)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>OpenTAP | {esc(serial)} | {esc(scenario)}</title>
<style>
*{{box-sizing:border-box}} body{{margin:0;background:#f3f6fa;color:#172b43;font:15px/1.5 'Segoe UI',sans-serif}}
main{{max-width:1110px;padding:24px;margin:auto}} header{{background:#102c48;color:white;padding:28px;border-radius:12px}}
h1{{font-size:27px;margin:0 0 8px}} h2{{font-size:20px;margin:0 0 12px}} p{{margin:8px 0}} .meta{{color:#d0e5f6;overflow-wrap:anywhere}}
section{{background:white;border:1px solid #dae4ee;border-radius:12px;padding:20px;margin:16px 0}} .status{{display:inline-block;padding:5px 12px;border-radius:8px;font-size:14px;font-weight:bold;background:#f1f5f9}}
.PASS{{color:#087546;background:#e7f8ef}} .FAIL{{color:#a91f1f;background:#ffebeb}} .ERROR{{color:#9a3412;background:#fff1e1}} .NOT_RUN{{color:#64748b}}
.metrics{{display:grid;grid-template-columns:repeat(auto-fit,minmax(125px,1fr));gap:8px;margin:16px 0}} .metrics div{{background:#f5f8fc;border-radius:6px;padding:12px}} small{{display:block;color:#52677f}} strong{{font-size:20px}}
svg{{width:100%;max-height:320px}} svg text{{fill:#334155;font-family:inherit}} .legend{{font-size:13px;color:#52677f}} .legend span{{display:inline-block;width:12px;height:12px;border-radius:2px}} .band{{background:#d1fae5}} .green{{background:#16834c}} .red{{background:#dc2626}}
table{{width:100%;border-collapse:collapse;font-size:13px}} td,th{{text-align:left;vertical-align:top;padding:9px;border-bottom:1px solid #e1e8ef;overflow-wrap:anywhere}} th{{background:#eaf1f7}} .scroll{{overflow-x:auto}} .empty{{padding:24px;background:#f3f6fa;color:#52677f}}
footer{{font-size:12px;color:#52677f;margin:20px 0}}
</style></head><body><main>
<header><h1>Power supply test report <span class="status {esc(overall)}">{esc(overall)}</span></h1><p class="meta">DUT: {esc(serial)} · Scenario: {esc(scenario)} · Run: {esc(run_id)}</p>
<p class="meta">Requested samples per rail: {esc(requested_samples)} · Settling: {esc(settling)} s · Additional query attempts: {esc(retry_limit)}</p></header>
{"".join(sections)}
<section><h2>Execution and shutdown</h2><div class="scroll"><table><thead><tr><th>Operation</th><th>Value / unit</th><th>Verdict</th><th>Retries</th><th>Details</th></tr></thead><tbody>{steps}</tbody></table></div></section>
<footer>Simulated DUT · Acceptance requires every acquired sample to be within its rail limits; an incomplete measurement is ERROR. Deviation is signed relative to nominal. Report generated from the actual measurement records.</footer>
</main></body></html>"""

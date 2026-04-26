from __future__ import annotations

from html import escape
from pathlib import Path

from .contracts import DemoSummary


def _format_percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def _format_float(value: float) -> str:
    return f"{value:.3f}"


def write_demo_report(destination: Path, summary: DemoSummary) -> None:
    blockers_html = "".join(
        f"<li>{escape(blocker)}</li>" for blocker in summary.production_blockers
    ) or "<li>No production blockers recorded.</li>"
    per_class_rows = "".join(
        (
            "<tr>"
            f"<td>{escape(category)}</td>"
            f"<td>{_format_percent(score)}</td>"
            "</tr>"
        )
        for category, score in summary.per_class_accuracy.items()
    )
    prediction_rows = "".join(
        (
            "<tr>"
            f"<td>{escape(str(item['file']))}</td>"
            f"<td>{escape(str(item['expected']))}</td>"
            f"<td>{escape(str(item['predicted']))}</td>"
            f"<td>{_format_percent(float(item['confidence']))}</td>"
            f"<td>{'match' if bool(item['correct']) else 'mismatch'}</td>"
            "</tr>"
        )
        for item in summary.sample_predictions
    )
    split_rows = "".join(
        (
            "<tr>"
            f"<td>{escape(category)}</td>"
            f"<td>{counts['train']}</td>"
            f"<td>{counts['validation']}</td>"
            f"<td>{counts['test']}</td>"
            "</tr>"
        )
        for category, counts in summary.split_counts.items()
    )
    readiness_class = "ready" if summary.production_ready else "blocked"
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>WeterAIlocal Demo Report</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 0; background: #0f172a; color: #e2e8f0; }}
    .page {{ max-width: 1120px; margin: 0 auto; padding: 32px 20px 48px; }}
    .hero {{ display: flex; justify-content: space-between; gap: 16px; flex-wrap: wrap; margin-bottom: 24px; }}
    .title h1 {{ margin: 0 0 8px; font-size: 2rem; }}
    .title p {{ margin: 0; color: #94a3b8; }}
    .badge {{ align-self: flex-start; padding: 10px 14px; border-radius: 999px; font-weight: bold; }}
    .badge.ready {{ background: #14532d; color: #dcfce7; }}
    .badge.blocked {{ background: #7f1d1d; color: #fee2e2; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 16px; margin-bottom: 24px; }}
    .card {{ background: #111827; border: 1px solid #1f2937; border-radius: 16px; padding: 18px; box-shadow: 0 10px 30px rgba(0,0,0,0.18); }}
    .label {{ display: block; color: #94a3b8; font-size: 0.85rem; margin-bottom: 6px; }}
    .value {{ font-size: 1.4rem; font-weight: bold; }}
    h2 {{ margin-top: 0; font-size: 1.15rem; }}
    .section {{ margin-bottom: 20px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.95rem; }}
    th, td {{ text-align: left; padding: 10px 12px; border-bottom: 1px solid #1f2937; }}
    th {{ color: #94a3b8; font-weight: 600; }}
    ul {{ margin: 0; padding-left: 20px; }}
    code {{ color: #bfdbfe; }}
    @media (max-width: 640px) {{
      .page {{ padding: 20px 14px 32px; }}
      .value {{ font-size: 1.2rem; }}
      th, td {{ padding: 8px; }}
    }}
  </style>
</head>
<body>
  <div class="page">
    <div class="hero">
      <div class="title">
        <h1>Rabbit Demo Report</h1>
        <p>Release <code>{escape(summary.release_id)}</code> | format <code>{escape(summary.export_format)}</code></p>
      </div>
      <div class="badge {readiness_class}">{'Production ready' if summary.production_ready else 'Blocked'}</div>
    </div>

    <div class="grid">
      <div class="card"><span class="label">Validation accuracy</span><div class="value">{_format_percent(summary.validation_accuracy)}</div></div>
      <div class="card"><span class="label">Test accuracy</span><div class="value">{_format_percent(summary.test_accuracy)}</div></div>
      <div class="card"><span class="label">Training duration</span><div class="value">{_format_float(summary.training_duration_seconds)} s</div></div>
      <div class="card"><span class="label">Throughput</span><div class="value">{_format_float(summary.train_samples_per_second)} samples/s</div></div>
      <div class="card"><span class="label">Export artifact</span><div class="value">{summary.export_artifact_size_bytes} B</div></div>
      <div class="card"><span class="label">Device</span><div class="value">{escape(summary.device_name)}</div></div>
    </div>

    <div class="grid">
      <div class="card section">
        <h2>Release metadata</h2>
        <p><strong>Model version:</strong> {escape(summary.model_version)}</p>
        <p><strong>Dataset version:</strong> {escape(summary.dataset_version)}</p>
        <p><strong>Export path:</strong> <code>{escape(summary.export_path)}</code></p>
        <p><strong>Python / Torch:</strong> {escape(summary.python_version)} / {escape(summary.torch_version)}</p>
      </div>
      <div class="card section">
        <h2>Production blockers</h2>
        <ul>{blockers_html}</ul>
      </div>
    </div>

    <div class="card section">
      <h2>Split counts</h2>
      <table>
        <thead><tr><th>Category</th><th>Train</th><th>Validation</th><th>Test</th></tr></thead>
        <tbody>{split_rows}</tbody>
      </table>
    </div>

    <div class="card section">
      <h2>Per-class accuracy</h2>
      <table>
        <thead><tr><th>Category</th><th>Accuracy</th></tr></thead>
        <tbody>{per_class_rows}</tbody>
      </table>
    </div>

    <div class="card section">
      <h2>Sample predictions</h2>
      <table>
        <thead><tr><th>File</th><th>Expected</th><th>Predicted</th><th>Confidence</th><th>Status</th></tr></thead>
        <tbody>{prediction_rows}</tbody>
      </table>
    </div>
  </div>
</body>
</html>
"""
    destination.write_text(html, encoding="utf-8")

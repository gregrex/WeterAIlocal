from __future__ import annotations

from html import escape
from pathlib import Path, PurePosixPath

from .contracts import DemoSummary


def _format_percent(value: float) -> str:
    return f"{value * 100:.1f}%"


def _format_float(value: float) -> str:
    return f"{value:.3f}"


def _metric_card(label: str, value: str, tone: str = "neutral") -> str:
    return (
        '<article class="metric-card">'
        f'<span class="metric-label">{escape(label)}</span>'
        f'<strong class="metric-value tone-{escape(tone)}">{escape(value)}</strong>'
        "</article>"
    )


def _filename(path_text: str) -> str:
    return PurePosixPath(path_text.replace("\\", "/")).name


def _progress_rows(summary: DemoSummary) -> str:
    rows = []
    for category, score in summary.per_class_accuracy.items():
        width = max(4.0, min(score * 100.0, 100.0))
        rows.append(
            "<div class='progress-row'>"
            f"<div><strong>{escape(category)}</strong><span>{_format_percent(score)}</span></div>"
            f"<div class='progress-track'><span class='progress-fill' style='width: {width:.1f}%'></span></div>"
            "</div>"
        )
    return "".join(rows)


def _prediction_rows(summary: DemoSummary) -> str:
    return "".join(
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


def _split_rows(summary: DemoSummary) -> str:
    return "".join(
        (
            "<tr>"
            f"<td>{escape(category)}</td>"
            f"<td>{summary.clean_counts.get(category, 0)}</td>"
            f"<td>{counts['train']}</td>"
            f"<td>{counts['validation']}</td>"
            f"<td>{counts['test']}</td>"
            "</tr>"
        )
        for category, counts in summary.split_counts.items()
    )


def _history_rows(summary: DemoSummary) -> str:
    return "".join(
        (
            "<tr>"
            f"<td>{int(epoch_metrics['epoch'])}</td>"
            f"<td>{_format_float(epoch_metrics['train_loss'])}</td>"
            f"<td>{_format_percent(epoch_metrics['train_accuracy'])}</td>"
            f"<td>{_format_float(epoch_metrics['validation_loss'])}</td>"
            f"<td>{_format_percent(epoch_metrics['validation_accuracy'])}</td>"
            f"<td>{_format_float(epoch_metrics['epoch_duration_seconds'])} s</td>"
            f"<td>{_format_float(epoch_metrics['epoch_train_samples_per_second'])}</td>"
            "</tr>"
        )
        for epoch_metrics in summary.history
    )


def _confusion_matrix(summary: DemoSummary) -> str:
    header = "".join(f"<th>{escape(category)}</th>" for category in summary.classes)
    rows = []
    for expected in summary.classes:
        values = "".join(
            f"<td>{summary.confusion_matrix.get(expected, {}).get(predicted, 0)}</td>"
            for predicted in summary.classes
        )
        rows.append(f"<tr><th>{escape(expected)}</th>{values}</tr>")
    return (
        "<table class='matrix-table'>"
        f"<thead><tr><th>Expected \\ Predicted</th>{header}</tr></thead>"
        f"<tbody>{''.join(rows)}</tbody>"
        "</table>"
    )


def _blockers_html(summary: DemoSummary) -> str:
    if not summary.production_blockers:
        return "<li>No production blockers recorded.</li>"
    return "".join(f"<li>{escape(blocker)}</li>" for blocker in summary.production_blockers)


def _process_status_badge(status: str) -> str:
    tones = {
        "completed": "success",
        "blocked": "danger",
        "not_enabled": "cool",
    }
    labels = {
        "completed": "Completed",
        "blocked": "Blocked",
        "not_enabled": "Not enabled",
    }
    tone = tones.get(status, "neutral")
    label = labels.get(status, status.replace("_", " ").title())
    return f"<span class='pill tone-{escape(tone)}'>{escape(label)}</span>"


def _process_rows(summary: DemoSummary, *, required: bool) -> str:
    rows = []
    for process in summary.business_processes:
        if process.required is not required:
            continue
        outputs = "<br>".join(f"<code>{escape(output)}</code>" for output in process.outputs) if process.outputs else "n/a"
        blockers = "<br>".join(escape(blocker) for blocker in process.blockers) if process.blockers else "none"
        rows.append(
            "<tr>"
            f"<td><strong>{escape(process.name)}</strong></td>"
            f"<td>{_process_status_badge(process.status)}</td>"
            f"<td>{escape(process.summary)}</td>"
            f"<td>{outputs}</td>"
            f"<td>{blockers}</td>"
            "</tr>"
        )
    return "".join(rows)


def _shared_styles() -> str:
    return """
  <style>
    :root {
      --bg: #0c1117;
      --bg-elevated: rgba(18, 25, 34, 0.88);
      --bg-panel: rgba(15, 22, 31, 0.94);
      --line: rgba(203, 187, 155, 0.18);
      --ink: #eff4fa;
      --muted: #9ca8b8;
      --accent: #d0b07a;
      --accent-strong: #f0c987;
      --accent-cool: #88b6ff;
      --success: #72d39b;
      --danger: #ff8f8f;
      --shadow: 0 24px 80px rgba(0, 0, 0, 0.35);
      --radius: 24px;
    }
    * { box-sizing: border-box; }
    html { color-scheme: dark; }
    body {
      margin: 0;
      font-family: "Segoe UI Variable", "Segoe UI", sans-serif;
      color: var(--ink);
      background:
        radial-gradient(circle at top left, rgba(136, 182, 255, 0.18), transparent 32%),
        radial-gradient(circle at top right, rgba(208, 176, 122, 0.15), transparent 30%),
        linear-gradient(180deg, #091017 0%, #0d141c 48%, #0a0f15 100%);
      min-height: 100vh;
    }
    body::before {
      content: "";
      position: fixed;
      inset: 0;
      pointer-events: none;
      background-image:
        linear-gradient(rgba(255,255,255,0.02) 1px, transparent 1px),
        linear-gradient(90deg, rgba(255,255,255,0.02) 1px, transparent 1px);
      background-size: 56px 56px;
      mask-image: linear-gradient(180deg, rgba(0,0,0,0.55), transparent 85%);
    }
    a { color: var(--accent-strong); }
    .page { max-width: 1240px; margin: 0 auto; padding: 32px 20px 72px; position: relative; z-index: 1; }
    .eyebrow {
      display: inline-flex;
      align-items: center;
      gap: 10px;
      padding: 8px 14px;
      border: 1px solid var(--line);
      border-radius: 999px;
      color: var(--accent-strong);
      letter-spacing: 0.12em;
      text-transform: uppercase;
      font-size: 0.74rem;
      background: rgba(10, 15, 21, 0.72);
    }
    .hero, .section-card {
      border: 1px solid var(--line);
      border-radius: var(--radius);
      background: linear-gradient(180deg, rgba(21, 29, 39, 0.96), rgba(10, 15, 21, 0.94));
      box-shadow: var(--shadow);
    }
    .hero {
      padding: 28px;
      overflow: hidden;
      position: relative;
      margin-bottom: 24px;
    }
    .hero::after {
      content: "";
      position: absolute;
      inset: auto -10% -40% auto;
      width: 280px;
      height: 280px;
      border-radius: 50%;
      background: radial-gradient(circle, rgba(208, 176, 122, 0.22), transparent 68%);
      filter: blur(2px);
    }
    .hero-grid, .two-column, .three-column, .metrics-grid {
      display: grid;
      gap: 18px;
    }
    .hero-grid { grid-template-columns: minmax(0, 1.4fr) minmax(280px, 0.8fr); align-items: start; }
    .metrics-grid { grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); margin-top: 24px; }
    .two-column { grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); }
    .three-column { grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); }
    h1, h2, h3 {
      font-family: Georgia, "Times New Roman", serif;
      letter-spacing: 0.01em;
      margin: 0;
    }
    h1 { font-size: clamp(2.6rem, 5vw, 4.6rem); line-height: 0.96; margin-top: 14px; max-width: 12ch; }
    h2 { font-size: 1.6rem; margin-bottom: 14px; }
    h3 { font-size: 1.1rem; margin-bottom: 10px; }
    p { color: var(--muted); line-height: 1.7; margin: 0; }
    .lead { font-size: 1.06rem; max-width: 62ch; margin-top: 18px; }
    .hero-stack { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 22px; }
    .pill, .status-badge {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      border-radius: 999px;
      padding: 10px 14px;
      font-size: 0.92rem;
      border: 1px solid var(--line);
      background: rgba(255, 255, 255, 0.03);
    }
    .status-badge.ready { color: #07140c; background: var(--success); border-color: rgba(114, 211, 155, 0.45); }
    .status-badge.blocked { color: #1c0606; background: var(--danger); border-color: rgba(255, 143, 143, 0.45); }
    .section-card { padding: 22px; margin-top: 22px; }
    .metric-card, .mini-card {
      border: 1px solid var(--line);
      border-radius: 20px;
      background: linear-gradient(180deg, rgba(255,255,255,0.04), rgba(255,255,255,0.02));
      padding: 18px;
    }
    .metric-label, .mini-label {
      display: block;
      color: var(--muted);
      text-transform: uppercase;
      letter-spacing: 0.08em;
      font-size: 0.74rem;
      margin-bottom: 8px;
    }
    .metric-value { font-size: 1.7rem; font-weight: 700; }
    .tone-accent { color: var(--accent-strong); }
    .tone-success { color: var(--success); }
    .tone-cool { color: var(--accent-cool); }
    .tone-danger { color: var(--danger); }
    ul.clean-list { margin: 0; padding-left: 18px; color: var(--muted); }
    ul.clean-list li + li { margin-top: 8px; }
    .progress-row + .progress-row { margin-top: 14px; }
    .progress-row > div:first-child {
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 18px;
      margin-bottom: 8px;
    }
    .progress-track {
      height: 10px;
      border-radius: 999px;
      background: rgba(255,255,255,0.06);
      overflow: hidden;
      border: 1px solid rgba(255,255,255,0.05);
    }
    .progress-fill {
      display: block;
      height: 100%;
      border-radius: inherit;
      background: linear-gradient(90deg, var(--accent), var(--accent-cool));
    }
    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 0.95rem;
      overflow: hidden;
    }
    th, td {
      text-align: left;
      padding: 12px 10px;
      border-bottom: 1px solid rgba(255,255,255,0.06);
      vertical-align: top;
    }
    th { color: #cad6e6; font-weight: 600; }
    .matrix-table th:first-child, .matrix-table td:first-child { white-space: nowrap; }
    code, pre {
      font-family: Consolas, "Courier New", monospace;
      color: #ffe6ba;
    }
    pre {
      margin: 0;
      white-space: pre-wrap;
      word-break: break-word;
      background: rgba(255,255,255,0.03);
      border: 1px solid var(--line);
      border-radius: 18px;
      padding: 16px;
    }
    .cta-row { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 22px; }
    .cta {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-height: 46px;
      padding: 0 18px;
      border-radius: 999px;
      text-decoration: none;
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.04);
      color: var(--ink);
      font-weight: 600;
    }
    .cta.primary {
      background: linear-gradient(90deg, rgba(208,176,122,0.28), rgba(136,182,255,0.28));
      color: #fff4dd;
    }
    .faq-item + .faq-item { margin-top: 14px; }
    .footer-note { margin-top: 24px; font-size: 0.9rem; }
    @media (max-width: 820px) {
      .page { padding: 20px 14px 56px; }
      .hero, .section-card { padding: 20px; }
      .hero-grid { grid-template-columns: 1fr; }
      h1 { max-width: none; }
      table { display: block; overflow-x: auto; }
    }
  </style>
"""


def write_demo_report(destination: Path, summary: DemoSummary) -> None:
    readiness_class = "ready" if summary.production_ready else "blocked"
    readiness_text = "Production ready" if summary.production_ready else "Blocked for release"
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>WeterAIlocal Release Dashboard</title>
  <meta name="description" content="Operational release dashboard for the WeterAIlocal rabbit disease classifier demo.">
{_shared_styles()}
</head>
<body>
  <main class="page">
    <section class="hero">
      <div class="hero-grid">
        <div>
          <span class="eyebrow">Release dashboard</span>
          <h1>WeterAIlocal release snapshot</h1>
          <p class="lead">
            Operational view of the latest classifier training run, covering dataset readiness, model quality,
            exported artifacts, sample predictions, and promotion blockers for <code>{escape(summary.release_id)}</code>.
          </p>
          <div class="hero-stack">
            <span class="status-badge {readiness_class}">{readiness_text}</span>
            <span class="pill">Format: <strong>{escape(summary.export_format)}</strong></span>
            <span class="pill">Model: <strong>{escape(summary.model_version)}</strong></span>
            <span class="pill">Dataset: <strong>{escape(summary.dataset_version)}</strong></span>
          </div>
          <div class="cta-row">
            <a class="cta primary" href="landing_page.html">Open landing page</a>
            <a class="cta" href="{escape(_filename(summary.export_path))}">Inspect model artifact</a>
          </div>
        </div>
        <div class="mini-card">
          <span class="mini-label">Release metadata</span>
          <pre>release_id: {escape(summary.release_id)}
export_format: {escape(summary.export_format)}
device: {escape(summary.device_name)}
python: {escape(summary.python_version)}
torch: {escape(summary.torch_version)}
artifact_size_bytes: {summary.export_artifact_size_bytes}
registry_db: {escape(summary.registry_db_path or "n/a")}</pre>
        </div>
      </div>
      <div class="metrics-grid">
        {_metric_card("Validation accuracy", _format_percent(summary.validation_accuracy), "accent")}
        {_metric_card("Test accuracy", _format_percent(summary.test_accuracy), "success" if summary.production_ready else "accent")}
        {_metric_card("Training duration", f"{_format_float(summary.training_duration_seconds)} s", "cool")}
        {_metric_card("Throughput", f"{_format_float(summary.train_samples_per_second)} samples/s", "cool")}
        {_metric_card("Parameters", f"{summary.model_parameter_count}", "neutral")}
        {_metric_card("GPU peak memory", f"{_format_float(summary.gpu_peak_memory_allocated_mb)} MB", "neutral")}
      </div>
    </section>

    <section class="section-card two-column">
      <article>
        <h2>Promotion gates</h2>
        <p>Release quality is derived from validation accuracy, test accuracy, and per-class coverage.</p>
        <ul class="clean-list">{_blockers_html(summary)}</ul>
      </article>
      <article>
        <h2>Per-class accuracy</h2>
        <p>Each category is tracked independently to catch hidden class collapse before promotion.</p>
        {_progress_rows(summary)}
      </article>
    </section>

    <section class="section-card two-column">
      <article>
        <h2>Required business processes</h2>
        <p>Critical release operations that must be complete before the product can be promoted.</p>
        <div class="metrics-grid">
          {_metric_card("Completed", f"{summary.required_processes_completed}/{summary.required_processes_total}", "success" if summary.required_processes_completed == summary.required_processes_total else "accent")}
        </div>
        <table>
          <thead><tr><th>Process</th><th>Status</th><th>Summary</th><th>Outputs</th><th>Blockers</th></tr></thead>
          <tbody>{_process_rows(summary, required=True)}</tbody>
        </table>
      </article>
      <article>
        <h2>Optional business processes</h2>
        <p>Value-add operational steps for demos, packaging, archival workflows, and stakeholder visibility.</p>
        <div class="metrics-grid">
          {_metric_card("Completed", f"{summary.optional_processes_completed}/{summary.optional_processes_total}", "cool")}
        </div>
        <table>
          <thead><tr><th>Process</th><th>Status</th><th>Summary</th><th>Outputs</th><th>Blockers</th></tr></thead>
          <tbody>{_process_rows(summary, required=False)}</tbody>
        </table>
      </article>
    </section>

    <section class="section-card">
      <h2>Dataset flow and split coverage</h2>
      <p>The table below shows how many curated images survived selection and how they were distributed across the training pipeline.</p>
      <table>
        <thead><tr><th>Category</th><th>Curated</th><th>Train</th><th>Validation</th><th>Test</th></tr></thead>
        <tbody>{_split_rows(summary)}</tbody>
      </table>
    </section>

    <section class="section-card two-column">
      <article>
        <h2>Training history</h2>
        <p>Epoch-by-epoch trace of loss, accuracy and effective throughput.</p>
        <table>
          <thead><tr><th>Epoch</th><th>Train loss</th><th>Train acc.</th><th>Val loss</th><th>Val acc.</th><th>Duration</th><th>Samples/s</th></tr></thead>
          <tbody>{_history_rows(summary)}</tbody>
        </table>
      </article>
      <article>
        <h2>Confusion matrix</h2>
        <p>Prediction distribution on the held-out test split.</p>
        {_confusion_matrix(summary)}
      </article>
    </section>

    <section class="section-card two-column">
      <article>
        <h2>Sample predictions</h2>
        <p>Representative predictions from the generated test split.</p>
        <table>
          <thead><tr><th>File</th><th>Expected</th><th>Predicted</th><th>Confidence</th><th>Status</th></tr></thead>
          <tbody>{_prediction_rows(summary)}</tbody>
        </table>
      </article>
      <article>
        <h2>Operational notes</h2>
        <ul class="clean-list">
          <li>The manifest validates checksum, size, release metadata and export format before inference.</li>
          <li>Signed manifests require <code>WETERAI_MANIFEST_SIGNING_KEY</code> during verification.</li>
          <li>The generated dashboard is static HTML, so it can be archived with release artifacts.</li>
          <li>Each demo run is persisted into a local SQLite registry for release history and process traceability.</li>
          <li>Use <code>doctor.py</code> before training or deploy to verify runtime, dataset and artifact health.</li>
        </ul>
        <p class="footer-note">
          Exported model: <code>{escape(summary.export_path)}</code><br>
          Landing page: <code>{escape(summary.landing_page_path)}</code><br>
          Release database: <code>{escape(summary.registry_db_path or "n/a")}</code>
        </p>
      </article>
    </section>
  </main>
</body>
</html>
"""
    destination.write_text(html, encoding="utf-8")


def write_landing_page(destination: Path, summary: DemoSummary) -> None:
    readiness_text = "production ready" if summary.production_ready else "requires remediation before release"
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>WeterAIlocal | Local rabbit disease classification demo</title>
  <meta name="description" content="WeterAIlocal is a local-first rabbit disease image classification demo with dataset audit, cleaning, training, secure artifact export, and presentation-grade HTML reporting.">
{_shared_styles()}
</head>
<body>
  <main class="page">
    <section class="hero">
      <div class="hero-grid">
        <div>
          <span class="eyebrow">Local-first ML product</span>
          <h1>Audit, train and present rabbit disease AI locally</h1>
          <p class="lead">
            WeterAIlocal turns a raw folder-based dataset into a curated training set, a reproducible release artifact,
            and an executive-ready presentation bundle. No web backend is required: the product runs fully on the local
            filesystem and still produces a polished client-facing narrative.
          </p>
          <div class="hero-stack">
            <span class="pill">Release <strong>{escape(summary.release_id)}</strong></span>
            <span class="pill">Status <strong>{escape(readiness_text)}</strong></span>
            <span class="pill">Classes <strong>{len(summary.classes)}</strong></span>
          </div>
          <div class="cta-row">
            <a class="cta primary" href="demo_report.html">Open release dashboard</a>
            <a class="cta" href="{escape(_filename(summary.export_path))}">View exported model</a>
          </div>
        </div>
        <div class="mini-card">
          <span class="mini-label">Why this product matters</span>
          <pre>Problem: image datasets are noisy, duplicated and hard to operationalize.
Solution: one local pipeline for audit, cleaning, training, export and inference.
Outcome: a reviewable release package with metrics, manifest integrity and HTML demo assets.</pre>
        </div>
      </div>
    </section>

    <section class="section-card three-column">
      <article class="mini-card">
        <span class="mini-label">Problem</span>
        <h3>Raw datasets break trust</h3>
        <p>Invalid files, duplicate content and cross-category leakage can silently distort classifier quality.</p>
      </article>
      <article class="mini-card">
        <span class="mini-label">Solution</span>
        <h3>One controlled release path</h3>
        <p>WeterAIlocal audits the dataset, rebuilds clean splits, trains a compact model and exports signed artifacts.</p>
      </article>
      <article class="mini-card">
        <span class="mini-label">Benefit</span>
        <h3>Presentation-ready evidence</h3>
        <p>Every run ships with metrics, manifest integrity, sample predictions and polished HTML deliverables.</p>
      </article>
    </section>

    <section class="section-card two-column">
      <article>
        <h2>Key capabilities</h2>
        <ul class="clean-list">
          <li>Dataset audit with invalid-file detection and duplicate hashing.</li>
          <li>Deterministic cleaning, split generation and lightweight augmentation.</li>
           <li>TorchScript / ONNX export with manifest checksum, size and release validation.</li>
           <li>Operator-grade preflight via <code>doctor.py</code> for runtime, dataset and artifact health.</li>
           <li>Persistent SQLite registry of runs, releases and business-process execution states.</li>
           <li>Static release dashboard and landing page for stakeholder demos.</li>
        </ul>
      </article>
      <article>
        <h2>Live release snapshot</h2>
        <div class="metrics-grid">
          {_metric_card("Validation", _format_percent(summary.validation_accuracy), "accent")}
          {_metric_card("Test", _format_percent(summary.test_accuracy), "success" if summary.production_ready else "accent")}
          {_metric_card("Throughput", f"{_format_float(summary.train_samples_per_second)} samples/s", "cool")}
          {_metric_card("Best epoch", str(summary.best_epoch), "neutral")}
        </div>
      </article>
    </section>

    <section class="section-card two-column">
      <article>
        <h2>Workflow</h2>
        <ol class="clean-list">
          <li><strong>Audit:</strong> inspect raw folders for invalid images and duplicate hashes.</li>
          <li><strong>Clean:</strong> remove invalid content, deduplicate classes and write a safe curated source set.</li>
          <li><strong>Train:</strong> generate deterministic splits, fit the CNN and record release metrics.</li>
          <li><strong>Export:</strong> save the model, manifest, classes, metrics and summary bundle.</li>
          <li><strong>Present:</strong> open the generated HTML dashboard and landing page locally.</li>
        </ol>
      </article>
      <article>
        <h2>Business process coverage</h2>
        <p>
          Required processes completed: <strong>{summary.required_processes_completed}/{summary.required_processes_total}</strong><br>
          Optional processes completed: <strong>{summary.optional_processes_completed}/{summary.optional_processes_total}</strong>
        </p>
        <table>
          <thead><tr><th>Process</th><th>Status</th><th>Summary</th></tr></thead>
          <tbody>
            {"".join(
                "<tr>"
                f"<td>{escape(process.name)}</td>"
                f"<td>{_process_status_badge(process.status)}</td>"
                f"<td>{escape(process.summary)}</td>"
                "</tr>"
                for process in summary.business_processes
            )}
          </tbody>
        </table>
      </article>
      <article>
        <h2>Demo section</h2>
         <p>The current release contains <strong>{len(summary.sample_predictions)}</strong> sample predictions, a full confusion matrix, and curated split counts across all supported disease classes.</p>
         <p class="footer-note">
           Dashboard file: <code>{escape(summary.report_path)}</code><br>
           Landing file: <code>{escape(summary.landing_page_path)}</code><br>
           Registry DB: <code>{escape(summary.registry_db_path or "n/a")}</code>
         </p>
      </article>
    </section>

    <section class="section-card two-column">
      <article>
        <h2>FAQ</h2>
        <div class="faq-item">
          <h3>Is this a hosted web service?</h3>
          <p>No. It is intentionally local-first: CLI driven, filesystem based, and suitable for controlled demo or operator workflows.</p>
        </div>
        <div class="faq-item">
          <h3>How is artifact integrity enforced?</h3>
          <p>The manifest validates version, format, checksum, file size and optional HMAC signature before inference.</p>
        </div>
        <div class="faq-item">
          <h3>How do I verify environment readiness?</h3>
          <p>Run <code>python doctor.py --project-root .</code> before training or packaging a release.</p>
        </div>
      </article>
      <article>
        <h2>Call to action</h2>
        <p>Use the commands below to reproduce the product demo on a clean machine and generate the full release bundle.</p>
        <pre>python doctor.py --project-root .
python clean_data.py --project-root .
python demo.py --project-root . --source-dir 01_surowe_z_bing_cleaned --export-format torchscript
python predict.py 03_gotowe_do_treningu\\test\\{escape(summary.classes[0])}\\000.jpg --output-dir 04_wynik_eksportu</pre>
      </article>
    </section>
  </main>
</body>
</html>
"""
    destination.write_text(html, encoding="utf-8")

from __future__ import annotations

import json
import sqlite3
import uuid
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .contracts import DemoSummary


def _ensure_schema(connection: sqlite3.Connection) -> None:
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS demo_runs (
            run_id TEXT PRIMARY KEY,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            release_id TEXT NOT NULL,
            model_version TEXT NOT NULL,
            dataset_version TEXT NOT NULL,
            export_format TEXT NOT NULL,
            production_ready INTEGER NOT NULL,
            validation_accuracy REAL NOT NULL,
            test_accuracy REAL NOT NULL,
            train_accuracy REAL NOT NULL,
            training_duration_seconds REAL NOT NULL,
            train_sample_count INTEGER NOT NULL,
            validation_sample_count INTEGER NOT NULL,
            test_sample_count INTEGER NOT NULL,
            model_parameter_count INTEGER NOT NULL,
            export_artifact_size_bytes INTEGER NOT NULL,
            required_processes_completed INTEGER NOT NULL,
            required_processes_total INTEGER NOT NULL,
            optional_processes_completed INTEGER NOT NULL,
            optional_processes_total INTEGER NOT NULL,
            export_path TEXT NOT NULL,
            report_path TEXT NOT NULL,
            landing_page_path TEXT NOT NULL,
            archived_bundle_path TEXT,
            release_package_path TEXT,
            summary_json TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS demo_run_processes (
            run_id TEXT NOT NULL,
            process_key TEXT NOT NULL,
            name TEXT NOT NULL,
            required INTEGER NOT NULL,
            status TEXT NOT NULL,
            summary TEXT NOT NULL,
            outputs_json TEXT NOT NULL,
            blockers_json TEXT NOT NULL,
            PRIMARY KEY (run_id, process_key),
            FOREIGN KEY (run_id) REFERENCES demo_runs(run_id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_demo_runs_release_id ON demo_runs(release_id);
        CREATE INDEX IF NOT EXISTS idx_demo_runs_created_at ON demo_runs(created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_demo_run_processes_status ON demo_run_processes(status);
        """
    )


def registry_path(output_root: Path) -> Path:
    return output_root / "release_registry.sqlite"


def _connect_registry(database_path: Path) -> sqlite3.Connection:
    if not database_path.is_file():
        raise FileNotFoundError(f"Release registry database not found: {database_path}")
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    _ensure_schema(connection)
    return connection


def record_demo_run(project_root: Path, output_root: Path, summary: DemoSummary) -> tuple[Path, str]:
    output_root.mkdir(parents=True, exist_ok=True)
    database_path = registry_path(output_root)
    run_id = uuid.uuid4().hex
    payload = asdict(summary)
    payload["registry_db_path"] = database_path.relative_to(project_root).as_posix()
    payload["registry_run_id"] = run_id

    with sqlite3.connect(database_path) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        _ensure_schema(connection)
        connection.execute(
            """
            INSERT INTO demo_runs (
                run_id,
                release_id,
                model_version,
                dataset_version,
                export_format,
                production_ready,
                validation_accuracy,
                test_accuracy,
                train_accuracy,
                training_duration_seconds,
                train_sample_count,
                validation_sample_count,
                test_sample_count,
                model_parameter_count,
                export_artifact_size_bytes,
                required_processes_completed,
                required_processes_total,
                optional_processes_completed,
                optional_processes_total,
                export_path,
                report_path,
                landing_page_path,
                archived_bundle_path,
                release_package_path,
                summary_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run_id,
                summary.release_id,
                summary.model_version,
                summary.dataset_version,
                summary.export_format,
                int(summary.production_ready),
                summary.validation_accuracy,
                summary.test_accuracy,
                summary.train_accuracy,
                summary.training_duration_seconds,
                summary.train_sample_count,
                summary.validation_sample_count,
                summary.test_sample_count,
                summary.model_parameter_count,
                summary.export_artifact_size_bytes,
                summary.required_processes_completed,
                summary.required_processes_total,
                summary.optional_processes_completed,
                summary.optional_processes_total,
                summary.export_path,
                summary.report_path,
                summary.landing_page_path,
                summary.archived_bundle_path,
                summary.release_package_path,
                json.dumps(payload, ensure_ascii=False),
            ),
        )
        connection.executemany(
            """
            INSERT INTO demo_run_processes (
                run_id,
                process_key,
                name,
                required,
                status,
                summary,
                outputs_json,
                blockers_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    run_id,
                    process.key,
                    process.name,
                    int(process.required),
                    process.status,
                    process.summary,
                    json.dumps(process.outputs, ensure_ascii=False),
                    json.dumps(process.blockers, ensure_ascii=False),
                )
                for process in summary.business_processes
            ],
        )
        connection.commit()

    return database_path, run_id


def list_demo_runs(output_root: Path, *, limit: int = 10) -> dict[str, Any]:
    if limit <= 0:
        raise ValueError("limit must be greater than zero")

    database_path = registry_path(output_root)
    with _connect_registry(database_path) as connection:
        rows = connection.execute(
            """
            SELECT
                run_id,
                created_at,
                release_id,
                model_version,
                dataset_version,
                export_format,
                production_ready,
                validation_accuracy,
                test_accuracy,
                train_accuracy,
                required_processes_completed,
                required_processes_total,
                optional_processes_completed,
                optional_processes_total,
                archived_bundle_path,
                release_package_path
            FROM demo_runs
            ORDER BY created_at DESC, rowid DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    runs = [
        {
            "run_id": row["run_id"],
            "created_at": row["created_at"],
            "release_id": row["release_id"],
            "model_version": row["model_version"],
            "dataset_version": row["dataset_version"],
            "export_format": row["export_format"],
            "production_ready": bool(row["production_ready"]),
            "validation_accuracy": row["validation_accuracy"],
            "test_accuracy": row["test_accuracy"],
            "train_accuracy": row["train_accuracy"],
            "required_processes_completed": row["required_processes_completed"],
            "required_processes_total": row["required_processes_total"],
            "optional_processes_completed": row["optional_processes_completed"],
            "optional_processes_total": row["optional_processes_total"],
            "archived_bundle_path": row["archived_bundle_path"],
            "release_package_path": row["release_package_path"],
        }
        for row in rows
    ]
    return {
        "database_path": database_path.as_posix(),
        "run_count": len(runs),
        "runs": runs,
    }


def compare_demo_runs(
    output_root: Path,
    *,
    baseline_run_id: str | None = None,
    candidate_run_id: str | None = None,
) -> dict[str, Any]:
    database_path = registry_path(output_root)
    with _connect_registry(database_path) as connection:
        if baseline_run_id is None or candidate_run_id is None:
            latest_rows = connection.execute(
                """
                SELECT run_id
                FROM demo_runs
                ORDER BY created_at DESC, rowid DESC
                LIMIT 2
                """
            ).fetchall()
            if len(latest_rows) < 2:
                raise ValueError("At least two demo runs are required to compare history.")
            candidate_run_id = latest_rows[0]["run_id"]
            baseline_run_id = latest_rows[1]["run_id"]

        run_rows = connection.execute(
            """
            SELECT
                run_id,
                created_at,
                release_id,
                model_version,
                dataset_version,
                export_format,
                production_ready,
                validation_accuracy,
                test_accuracy,
                train_accuracy,
                required_processes_completed,
                required_processes_total,
                optional_processes_completed,
                optional_processes_total
            FROM demo_runs
            WHERE run_id IN (?, ?)
            """,
            (baseline_run_id, candidate_run_id),
        ).fetchall()
        runs_by_id = {row["run_id"]: row for row in run_rows}
        if baseline_run_id not in runs_by_id or candidate_run_id not in runs_by_id:
            raise ValueError("Both baseline and candidate run ids must exist in the release registry.")

        process_rows = connection.execute(
            """
            SELECT run_id, process_key, status
            FROM demo_run_processes
            WHERE run_id IN (?, ?)
            """,
            (baseline_run_id, candidate_run_id),
        ).fetchall()

    process_map: dict[str, dict[str, str]] = {baseline_run_id: {}, candidate_run_id: {}}
    for row in process_rows:
        process_map[row["run_id"]][row["process_key"]] = row["status"]

    baseline = runs_by_id[baseline_run_id]
    candidate = runs_by_id[candidate_run_id]
    all_process_keys = sorted(set(process_map[baseline_run_id]) | set(process_map[candidate_run_id]))
    changed_processes = [
        {
            "process_key": process_key,
            "baseline_status": process_map[baseline_run_id].get(process_key, "missing"),
            "candidate_status": process_map[candidate_run_id].get(process_key, "missing"),
        }
        for process_key in all_process_keys
        if process_map[baseline_run_id].get(process_key) != process_map[candidate_run_id].get(process_key)
    ]

    return {
        "database_path": database_path.as_posix(),
        "baseline": {
            "run_id": baseline["run_id"],
            "created_at": baseline["created_at"],
            "release_id": baseline["release_id"],
            "production_ready": bool(baseline["production_ready"]),
            "validation_accuracy": baseline["validation_accuracy"],
            "test_accuracy": baseline["test_accuracy"],
            "train_accuracy": baseline["train_accuracy"],
        },
        "candidate": {
            "run_id": candidate["run_id"],
            "created_at": candidate["created_at"],
            "release_id": candidate["release_id"],
            "production_ready": bool(candidate["production_ready"]),
            "validation_accuracy": candidate["validation_accuracy"],
            "test_accuracy": candidate["test_accuracy"],
            "train_accuracy": candidate["train_accuracy"],
        },
        "delta": {
            "validation_accuracy": candidate["validation_accuracy"] - baseline["validation_accuracy"],
            "test_accuracy": candidate["test_accuracy"] - baseline["test_accuracy"],
            "train_accuracy": candidate["train_accuracy"] - baseline["train_accuracy"],
            "required_processes_completed": candidate["required_processes_completed"] - baseline["required_processes_completed"],
            "optional_processes_completed": candidate["optional_processes_completed"] - baseline["optional_processes_completed"],
            "production_ready_changed": bool(candidate["production_ready"]) != bool(baseline["production_ready"]),
        },
        "changed_processes": changed_processes,
    }

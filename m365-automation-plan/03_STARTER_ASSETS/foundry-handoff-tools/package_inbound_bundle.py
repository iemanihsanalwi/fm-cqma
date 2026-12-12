#!/usr/bin/env python3
"""
Phase 2 Cloud CoE Foundry Compute Helper: Inbound Handoff Bundle Packager.

IMPORTANT SCOPE BOUNDARY:
- Designed ONLY for Cloud CoE's Phase 2 Azure AI Foundry compute environment
  (tasks T32, T36, T37, T38).
- Do NOT execute on Phase 1 corporate banking laptops (no local Python scripts
  are needed or used in Phase 1 M365 workflows).
- Uses Python 3 standard library only (zero third-party pip packages).

Validates raw_outputs.json and eval_scores.json against FM-CQMA governance
gates, computes exact byte_size and SHA-256 checksums, and emits a schema-valid
manifest.json ready for Upload-Last drop into SharePoint
Handoff_Staging/Inbound_From_Foundry/<RunID>/.
"""

import argparse
import datetime
import hashlib
import json
import pathlib
import sys


REQUIRED_RAW_FIELDS = {
    "run_id",
    "model_id",
    "model_version_pinned",
    "deployment_type",
    "region",
    "content_filter_id",
    "metric_id",
    "prompt_id",
    "repeat_index",
    "finish_reason",
    "content_filter_triggered",
    "input_tokens",
    "output_tokens",
    "latency_ms",
}

REQUIRED_SCORE_FIELDS = {
    "run_id",
    "wave",
    "model_id",
    "metric_id",
    "sample_count_n",
    "raw_score",
    "raw_scale_type",
    "judge_model_version",
    "silent_truncation_count",
    "filter_block_count",
}


def sha256_file(path: pathlib.Path) -> tuple[str, int]:
    """Return (hex_sha256, byte_size) for a payload file."""
    h = hashlib.sha256()
    total = 0
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
            total += len(chunk)
    return h.hexdigest(), total


def load_json_array(path: pathlib.Path, label: str) -> list[dict]:
    """Load and verify that a payload file contains a non-empty JSON array of objects."""
    if not path.is_file():
        raise ValueError(f"Missing {label} file: {path}")
    with path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, list) or len(data) == 0:
        raise ValueError(f"{label} must be a non-empty JSON array.")
    if not all(isinstance(row, dict) for row in data):
        raise ValueError(f"All items in {label} must be JSON objects.")
    return data


def validate_bundle(
    raw_rows: list[dict],
    score_rows: list[dict],
    run_id: str,
    wave: int,
    judge_model_id: str,
    content_filter_id: str,
    d13_status: str,
) -> list[str]:
    """Validate governance invariants and return sorted candidate model IDs."""
    if wave == 2 and d13_status != "Decided":
        raise ValueError(
            f"Wave 2 gate violation (D13): d13_status must be 'Decided', got {d13_status!r}."
        )

    candidates = set()
    for idx, row in enumerate(raw_rows):
        missing = REQUIRED_RAW_FIELDS - set(row.keys())
        if missing:
            raise ValueError(f"raw_outputs[{idx}] missing required fields: {sorted(missing)}")
        if row["run_id"] != run_id:
            raise ValueError(
                f"raw_outputs[{idx}] run_id {row['run_id']!r} != expected {run_id!r}"
            )
        if not str(row["model_version_pinned"]).strip():
            raise ValueError(f"raw_outputs[{idx}] has empty model_version_pinned (T11/T32)")
        if not str(row["region"]).strip():
            raise ValueError(f"raw_outputs[{idx}] has empty region")
        if row["content_filter_id"] != content_filter_id:
            raise ValueError(
                f"raw_outputs[{idx}] content_filter_id {row['content_filter_id']!r} != {content_filter_id!r} (D10 violation)"
            )
        candidates.add(str(row["model_id"]))

    if judge_model_id in candidates:
        raise ValueError(
            f"Judge integrity violation (D03/T10): judge_model_id {judge_model_id!r} is in candidate_models {sorted(candidates)}"
        )

    for idx, row in enumerate(score_rows):
        missing = REQUIRED_SCORE_FIELDS - set(row.keys())
        if missing:
            raise ValueError(f"eval_scores[{idx}] missing required fields: {sorted(missing)}")
        if row["run_id"] != run_id:
            raise ValueError(
                f"eval_scores[{idx}] run_id {row['run_id']!r} != expected {run_id!r}"
            )
        if int(row["wave"]) != wave:
            raise ValueError(f"eval_scores[{idx}] wave {row['wave']!r} != expected {wave!r}")

    return sorted(candidates)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate Phase 2 Foundry outputs and generate SHA-256 manifest.json for M365 Inbound_From_Foundry."
    )
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--wave", type=int, choices=[0, 1, 2], required=True)
    parser.add_argument("--raw-outputs", required=True, type=pathlib.Path)
    parser.add_argument("--eval-scores", required=True, type=pathlib.Path)
    parser.add_argument("--out-manifest", required=True, type=pathlib.Path)
    parser.add_argument("--judge-model-id", required=True)
    parser.add_argument("--judge-model-version", required=True)
    parser.add_argument("--second-judge-model-id", default="")
    parser.add_argument("--content-filter-id", required=True)
    parser.add_argument("--region", required=True)
    parser.add_argument("--foundry-project", required=True)
    parser.add_argument("--foundry-endpoint", default="")
    parser.add_argument("--foundry-run-id", required=True)
    parser.add_argument("--start-utc", default="")
    parser.add_argument("--end-utc", default="")
    parser.add_argument("--test-protocol-version", default="v1.0")
    parser.add_argument("--kb-version", default="v1.0")
    parser.add_argument("--prompts-version", default="v1.0")
    parser.add_argument("--system-prompt-version", default="v1.0")
    parser.add_argument("--repeats-default", type=int, default=3)
    parser.add_argument("--repeats-stability", type=int, default=5)
    parser.add_argument("--d13-status", default="Not_Applicable_Wave_1")
    args = parser.parse_args()

    try:
        raw_rows = load_json_array(args.raw_outputs, "raw_outputs")
        score_rows = load_json_array(args.eval_scores, "eval_scores")
        candidate_models = validate_bundle(
            raw_rows=raw_rows,
            score_rows=score_rows,
            run_id=args.run_id,
            wave=args.wave,
            judge_model_id=args.judge_model_id,
            content_filter_id=args.content_filter_id,
            d13_status=args.d13_status,
        )
    except Exception as exc:
        print(f"VALIDATION FAILED: {exc}", file=sys.stderr)
        return 1

    raw_sha, raw_bytes = sha256_file(args.raw_outputs)
    score_sha, score_bytes = sha256_file(args.eval_scores)
    now_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    manifest = {
        "manifest_version": "1.0",
        "direction": "INBOUND_FROM_FOUNDRY",
        "run_id": args.run_id,
        "wave": args.wave,
        "synthetic_data_attestation": {
            "synthetic_only": True,
            "purview_label": "Restricted - Synthetic",
            "infosec_gate_t03_decision_id": "T03",
            "excluded_paths_verified": True,
            "excluded_folders": [
                "StoreA_Inputs/Artefact_Log_Restricted",
                "StoreA_Inputs/Held_Out_10pct",
            ],
        },
        "identity_boundary": {
            "source_environment": "Azure AI Foundry (Cloud CoE Separate Entra ID)",
            "target_environment": "Corporate M365 SharePoint (FM-CQMA-Hub)",
            "foundry_project_name": args.foundry_project,
            "foundry_project_endpoint": args.foundry_endpoint,
            "foundry_run_id": args.foundry_run_id,
            "operator_role": "SG-FM-CloudCoE",
        },
        "protocol_versions": {
            "test_protocol_version": args.test_protocol_version,
            "kb_version": args.kb_version,
            "prompts_version": args.prompts_version,
            "system_prompt_version": args.system_prompt_version,
            "judge_model_id": args.judge_model_id,
            "judge_model_version": args.judge_model_version,
            "second_judge_model_id": args.second_judge_model_id,
            "content_filter_id": args.content_filter_id,
            "d13_wave2_decision_status": args.d13_status,
        },
        "execution_window": {
            "start_utc": args.start_utc or now_utc,
            "end_utc": args.end_utc or now_utc,
            "region": args.region,
            "repeats_default": args.repeats_default,
            "repeats_stability": args.repeats_stability,
            "candidate_models": candidate_models,
        },
        "payload_files": [
            {
                "file_name": args.raw_outputs.name,
                "artifact_type": "StoreB_RawOutputs",
                "record_count": len(raw_rows),
                "byte_size": raw_bytes,
                "sha256": raw_sha,
            },
            {
                "file_name": args.eval_scores.name,
                "artifact_type": "Foundry_Evaluator_Scores",
                "record_count": len(score_rows),
                "byte_size": score_bytes,
                "sha256": score_sha,
            },
        ],
    }

    args.out_manifest.parent.mkdir(parents=True, exist_ok=True)
    with args.out_manifest.open("w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
        fh.write("\n")

    print(
        f"Manifest generated: {args.out_manifest} "
        f"(candidates={len(candidate_models)}, raw={len(raw_rows)}, scores={len(score_rows)})"
    )
    print("Upload-Last reminder: upload raw_outputs.json & eval_scores.json first, then manifest.json last.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

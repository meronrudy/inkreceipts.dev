from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"


def _cli(tmp_path: Path, *args: str) -> subprocess.CompletedProcess[str]:
    env = {
        **os.environ,
        "HOME": str(tmp_path),
        "USERPROFILE": str(tmp_path),
        "PYTHONPATH": str(SRC),
        "PYTHONNOUSERSITE": "1",
    }
    return subprocess.run(
        [sys.executable, "-c", "import sys; sys.path.insert(0, 'src'); from inkreceipts.cli import run; raise SystemExit(run(sys.argv[1:]))", *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )


def test_doctor_demo_and_verify_commands(tmp_path: Path) -> None:
    doctor = _cli(tmp_path, "doctor", "--format", "json")
    assert doctor.returncode == 0, doctor.stdout + doctor.stderr
    doctor_payload = json.loads(doctor.stdout)
    assert doctor_payload["status"] == "ready"

    demo = _cli(tmp_path, "demo", "--out", str(tmp_path / "artifacts"), "--format", "json")
    assert demo.returncode == 0, demo.stdout + demo.stderr
    demo_payload = json.loads(demo.stdout)
    assert demo_payload["receipt"]["kind"] == "ink_receipt"

    verify = _cli(tmp_path, "verify", str(tmp_path / "artifacts" / "ink_receipt.v2.json"), "--format", "json")
    assert verify.returncode == 0, verify.stdout + verify.stderr
    verify_payload = json.loads(verify.stdout)
    assert verify_payload["status"] == "pass"


def test_compare_command(tmp_path: Path) -> None:
    request = {
        "adapter": "openrouter_reference",
        "action_id": "action_same",
        "receipt_profile": "thin-waist-v2",
        "input": {
            "model_slug": "openrouter/qwen-3",
            "provider_model_id": "qwen-3",
            "request": {"messages": [{"role": "user", "content": "hello"}], "temperature": 0.0},
            "response": {"choices": [{"message": {"content": "hi"}}], "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}},
            "provider_pinned": True,
            "fallbacks_allowed": False
        }
    }
    left_path = tmp_path / "left.json"
    right_path = tmp_path / "right.json"
    left_path.write_text(json.dumps(request | {"receipt_id": "ir_left"}), encoding="utf-8")
    right_path.write_text(json.dumps(request | {"receipt_id": "ir_right"}), encoding="utf-8")

    left = _cli(tmp_path, "gate", str(left_path), "--out", str(tmp_path / "left"), "--format", "json")
    right = _cli(tmp_path, "gate", str(right_path), "--out", str(tmp_path / "right"), "--format", "json")
    assert left.returncode == 0, left.stdout + left.stderr
    assert right.returncode == 0, right.stdout + right.stderr

    compare = _cli(
        tmp_path,
        "compare",
        str(tmp_path / "left" / "ink_receipt.v2.json"),
        str(tmp_path / "right" / "ink_receipt.v2.json"),
        "--format",
        "json",
    )
    assert compare.returncode == 0, compare.stdout + compare.stderr
    payload = json.loads(compare.stdout)
    assert payload["comparable"] is True

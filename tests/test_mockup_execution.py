"""Real form completion/recovery and generation argument rejection before tool calls."""
import argparse
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from urllib.request import Request, urlopen

from PIL import Image

SCRIPTS = Path(__file__).resolve().parents[1] / "game-ui-kit/scripts"
sys.path.insert(0, str(SCRIPTS))
import ask
import generation_preflight
import workflow


class GenerationPreflightTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        Image.new("RGBA", (32, 24), (10, 20, 30, 128)).save(self.root / "source.png")
        self.request = {"prompt": "Keep Image1 unchanged outside the title. Giữ nguyên nền và nhân vật.",
                        "referenced_image_paths": ["source.png"], "transparent_background": True}

    def test_ready_arguments_preserve_prompt_alpha_choice_and_reference_order(self):
        result = generation_preflight.validate(self.request, self.root)
        self.assertEqual(result["prompt"], self.request["prompt"])
        self.assertTrue(result["transparent_background"])
        self.assertEqual(result["referenced_image_paths"], [str(self.root / "source.png")])
        self.assertEqual(self.request["referenced_image_paths"], ["source.png"])

    def test_six_references_reject_without_dropping_sources(self):
        refs = ["source.png"] * 6
        with self.assertRaisesRegex(ValueError, "6 references exceed"):
            generation_preflight.validate(dict(self.request, referenced_image_paths=refs), self.root)
        self.assertEqual(len(refs), 6)
        self.assertEqual(len(generation_preflight.validate(
            dict(self.request, referenced_image_paths=refs), self.root, 6)["referenced_image_paths"]), 6)

    def test_missing_corrupt_and_unsupported_arguments_reject(self):
        (self.root / "corrupt.png").write_text("not an image")
        for refs in (["missing.png"], ["corrupt.png"], "source.png", [None]):
            with self.subTest(refs=refs), self.assertRaises((OSError, ValueError)):
                generation_preflight.validate(dict(self.request, referenced_image_paths=refs), self.root)
        for changes in ({"quality": "high"}, {"prompt": " "}, {"transparent_background": "true"}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                generation_preflight.validate(dict(self.request, **changes), self.root)

    def test_brand_new_generation_omits_empty_reference_argument(self):
        result = generation_preflight.validate({"prompt": "New UI", "referenced_image_paths": []}, self.root)
        self.assertEqual(result, {"prompt": "New UI"})

    def test_cli_recovery_after_fixing_saved_request(self):
        request = self.root / "request.json"
        request.write_text(json.dumps(dict(self.request, referenced_image_paths=["source.png"] * 6)), encoding="utf-8")
        command = [sys.executable, str(SCRIPTS / "generation_preflight.py"), str(request)]
        invalid = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", timeout=10)
        self.assertEqual(invalid.returncode, 2)
        self.assertEqual(json.loads(invalid.stdout)["status"], "INVALID")
        request.write_text(json.dumps(self.request), encoding="utf-8")
        ready = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", timeout=10)
        self.assertEqual(ready.returncode, 0, ready.stderr)
        self.assertEqual(json.loads(ready.stdout)["status"], "READY")


class FormCompletionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.kit = self.root / "kit"
        self.env = dict(os.environ, CODEX_HOME=str(self.root / "codex"))

    def start_form(self):
        process = subprocess.Popen([sys.executable, str(SCRIPTS / "ask.py"), "full", str(self.kit),
                                    "--out", "briefs/full.json", "--child", "--no-browser", "--timeout", "15"],
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                   encoding="utf-8", env=self.env)
        def cleanup():
            if process.poll() is None:
                process.terminate()
            process.communicate(timeout=5)
        self.addCleanup(cleanup)
        line = process.stdout.readline().strip()
        self.assertTrue(line.startswith("FORM_URL "), line)
        return process, line.split(" ", 1)[1].rstrip("/")

    def post(self, url, endpoint, data):
        with urlopen(Request(url + endpoint, data=json.dumps(data).encode(), method="POST"), timeout=5) as response:
            return json.load(response)

    def test_real_submission_wakes_waiter_and_saves_exact_record(self):
        server, url = self.start_form()
        # The endpoint remains pending until the durable completion signal.
        with urlopen(url + "/wait?timeout=0", timeout=5) as response:
            self.assertFalse(json.load(response)["finished"])
        waiter = subprocess.Popen([sys.executable, str(SCRIPTS / "ask.py"), str(self.kit),
                                   "--wait", "--timeout", "10"], stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True, encoding="utf-8", env=self.env)
        def cleanup_waiter():
            if waiter.poll() is None:
                waiter.terminate()
            waiter.communicate(timeout=5)
        self.addCleanup(cleanup_waiter)
        time.sleep(0.2)  # allow the separate waiting CLI to attach to the running server
        answers = {"screens": {"value": [{"choice": "reception", "label": "Reception"}]}}
        self.assertTrue(self.post(url, "/submit", {"answers": answers})["ok"])
        stdout, stderr = waiter.communicate(timeout=5)
        self.assertEqual(waiter.returncode, 0, stderr)
        result = json.loads(stdout)
        self.assertEqual(result["status"], "SUBMITTED")
        self.assertEqual(result["record"], workflow.read(self.kit / "briefs/full.json"))
        self.assertEqual(result["record"]["answers"], answers)
        self.assertFalse(ask.wait_file(self.kit).exists())
        server.communicate(timeout=5)
        self.assertEqual(server.returncode, 0)

    def test_completed_submission_is_not_replaced_before_collection(self):
        server, url = self.start_form()
        self.post(url, "/submit", {"answers": {"screens": {"value": [{"choice": "album"}]}}})
        server.communicate(timeout=5)
        args = argparse.Namespace(form="full", out="briefs/next.json", kind="mockups", screens="", replace=False)
        with contextlib.redirect_stdout(io.StringIO()), patch.object(ask.subprocess, "Popen") as spawn:
            self.assertEqual(ask.start_detached(args, self.kit), 0)
            spawn.assert_not_called()
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(ask.wait_answers(argparse.Namespace(timeout=0), self.kit), 0)
        self.assertEqual(json.loads(output.getvalue())["out"], "briefs/full.json")

    def test_cancelled_form_returns_cancelled_and_keeps_draft(self):
        server, url = self.start_form()
        self.post(url, "/draft", {"answers": {"common": {"value": "Keep this draft"}}})
        self.post(url, "/close", {})
        server.communicate(timeout=5)
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(ask.wait_answers(argparse.Namespace(timeout=0), self.kit), 4)
        self.assertEqual(json.loads(output.getvalue())["status"], "CANCELLED")
        self.assertTrue(ask.draft_path(self.kit, self.kit / "briefs/full.json").exists())

    def test_legacy_completed_state_still_collects_without_server(self):
        workflow.write(self.kit / "briefs/legacy.json", {"answers": {"common": {"value": "Legacy"}}})
        workflow.write(ask.wait_file(self.kit), {"finished": True, "submitted": True, "out": "briefs/legacy.json"})
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(ask.wait_answers(argparse.Namespace(timeout=0), self.kit), 0)
        self.assertEqual(json.loads(output.getvalue())["record"]["answers"]["common"]["value"], "Legacy")


if __name__ == "__main__":
    unittest.main()

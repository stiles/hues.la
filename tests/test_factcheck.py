"""Offline tests for studio/factcheck.py. No API key needed."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from studio import factcheck, palette

PAGE = "https://www.example.org/sign/?utm_source=openai"


def response(response_id="r1", *, cited="https://example.org/sign", verdict="supported", **changes):
    result = {
        "claims": [{"claim": "It opened in 1923.", "verdict": verdict, "explanation": "Yes.", "source_urls": [cited]}],
        "suggested_description": None,
        "enrichment": {
            "place_type": "landmark", "locality": "Hollywood", "year": 1923, "year_meaning": "sign built",
            "official_color": None, "official_url": None, "wikipedia_url": None,
            "facts": [{"fact": "It once had bulbs.", "source_url": cited}],
        },
    }
    return {
        "id": response_id,
        "status": "completed",
        "usage": {
            "input_tokens": 100_000,
            "input_tokens_details": {"cached_tokens": 40_000, "cache_write_tokens": 10_000},
            "output_tokens": 5_000,
        },
        "output": [
            {"type": "web_search_call", "action": {"type": "search", "sources": [{"url": PAGE}]}},
            {"type": "web_search_call", "action": {"type": "open_page", "url": PAGE}},
            {"type": "message", "content": [{"type": "output_text", "text": json.dumps(result), "annotations": []}]},
        ],
        **changes,
    }


class FactCheckTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.output = Path(tmp.name) / "factcheck.json"
        self.rows = palette.read_colors()

    def run_main(self, api, *args):
        with (
            patch.object(factcheck, "call_api", side_effect=api),
            patch.object(factcheck, "get_api_key", return_value="sk-test"),
            patch.object(factcheck.time, "sleep"),
            contextlib.redirect_stdout(io.StringIO()) as out,
        ):
            factcheck.main(["--output", str(self.output), *args])
        return out.getvalue()

    def test_schema_is_strict(self):
        def walk(node):
            if node.get("type") == "object":
                self.assertFalse(node["additionalProperties"])
                self.assertEqual(node["required"], list(node["properties"]))
                for child in node["properties"].values():
                    walk(child)
            if "items" in node:
                walk(node["items"])

        walk(factcheck.SCHEMA)

    def test_cost_counts_cache_and_searches(self):
        # 50k input, 40k cached, 10k written, 5k output and one search. Opening a page is free.
        self.assertAlmostEqual(factcheck.cost(response(), "gpt-6.2-sol"), 0.10 + 0.004 + 0.025 + 0.05 + 0.01)

    def test_unseen_source_downgrades_the_verdict(self):
        self.assertEqual(factcheck.parse_response(response())["verdict"], "supported")
        result = factcheck.parse_response(response(cited="https://example.org/made-up"))
        self.assertEqual(result["verdict"], "unverified")
        self.assertEqual(result["claims"][0]["model_verdict"], "supported")

    def test_incomplete_and_refused_responses_are_errors(self):
        incomplete = response(status="incomplete", incomplete_details={"reason": "max_output_tokens"})
        refused = response(output=[{"type": "message", "content": [{"type": "refusal", "refusal": "No"}]}])
        for bad, text in ((incomplete, "max_output_tokens"), (refused, "refused")):
            record = factcheck.record_for(self.rows[0], bad, "gpt-6.2-sol")
            self.assertEqual(record["status"], "error")
            self.assertIn(text, record["error"])

    def test_run_saves_reports_and_skips_finished_rows(self):
        started = []

        def api(key, body=None, response_id=None):
            if body:
                started.append(body)
                return {"id": f"r{len(started)}", "status": "queued"}
            return response(response_id, verdict="contradicted" if response_id == "r2" else "supported")

        self.run_main(api, "--limit", "2")
        self.assertEqual(len(started), 2)
        text = self.output.with_suffix(".md").read_text(encoding="utf-8")
        self.assertLess(text.index(f"### {self.rows[1]['name']}"), text.index(f"### {self.rows[0]['name']}"))
        self.assertIn("2 of 75 checked", text)
        self.run_main(api, "--only", self.rows[0]["name"])
        self.assertEqual(len(started), 2)
        self.run_main(api, "--only", self.rows[0]["name"], "--refresh")
        self.assertEqual(len(started), 3)

    def test_interrupted_run_resumes_without_paying_again(self):
        def interrupted(key, body=None, response_id=None):
            if body:
                return {"id": "r9", "status": "queued"}
            raise KeyboardInterrupt

        name = self.rows[0]["name"]
        with self.assertRaises(KeyboardInterrupt):
            self.run_main(interrupted, "--only", name)

        def resumed(key, body=None, response_id=None):
            self.assertIsNone(body)
            self.assertEqual(response_id, "r9")
            return response(response_id)

        self.run_main(resumed, "--only", name)
        self.assertEqual(json.loads(self.output.read_text(encoding="utf-8"))[0]["status"], "ok")

    def test_expired_response_is_checked_again_next_time(self):
        def expired(key, body=None, response_id=None):
            if body:
                return {"id": "r9", "status": "queued"}
            raise factcheck.ExpiredResponse

        name = self.rows[0]["name"]
        self.run_main(expired, "--only", name)
        self.run_main(lambda key, body=None, response_id=None: response("r10"), "--only", name)
        self.assertEqual(json.loads(self.output.read_text(encoding="utf-8"))[0]["status"], "ok")

    def test_budget_stops_new_rows(self):
        started = []

        def api(key, body=None, response_id=None):
            if body:
                started.append(body)
                return {"id": f"r{len(started)}", "status": "queued"}
            return response(response_id)

        out = self.run_main(api, "--budget", "1")
        self.assertIn("budget", out)
        self.assertEqual(len(started), 2)  # $0.19 each, holding back $0.75 for the next

    def test_dotenv_key_wins_and_other_providers_are_rejected(self):
        env = self.output.with_name(".env")
        with patch.dict(factcheck.os.environ, {"OPENAI_API_KEY": "crsr_other"}):
            with self.assertRaises(factcheck.FactCheckError):
                factcheck.get_api_key(env)
            env.write_text("OPENAI_API_KEY=sk-repo\n", encoding="utf-8")
            self.assertEqual(factcheck.get_api_key(env), "sk-repo")


if __name__ == "__main__":
    unittest.main()

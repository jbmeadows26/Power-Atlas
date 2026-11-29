import importlib.util
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/".github/actions/free-model"))
import engineering_queue as q

BASE="a"*40
TASK={"id":"DS-005A","goal":"Implement handler","sources":["eastern-axis/backend/collector.ts"],"owns":["eastern-axis/backend/collector.ts"]}
def manifest(*tasks):
    return {"schema":"ea.engineering-queue.v1","base":BASE,"tasks":list(tasks)}

class EngineeringQueue(unittest.TestCase):
    def test_overlapping_ownership(self):
        with self.assertRaises(ValueError):
            q.validate(manifest(TASK,{**TASK,"id":"DS-005B"}))
    def test_unsafe_paths(self):
        for path in ["../secret.py","/tmp/a.py","scripts/../a.py",".github/workflows/a.yml","scripts/token.py","scripts/.env"]:
            with self.subTest(path=path),self.assertRaises(ValueError):
                q.safe_path(path)
    def test_nonexact_baseline(self):
        with self.assertRaises(ValueError):
            q.validate({**manifest(TASK),"base":"main"})
    def test_bad_response_rejected(self):
        for files in [[{"path":"scripts/other.py","content":"x"}],[{"path":TASK["owns"][0],"content":"x"}]*2]:
            with self.assertRaises(ValueError):
                q.parse_proposal(json.dumps({"files":files,"tests":[],"limitations":[]}),TASK)
    def test_no_hosted_by_default(self):
        with patch.dict(os.environ,{"OPENROUTER_API_KEY":"test"},clear=True),patch.object(q,"source_prompt",return_value=("prompt",[])),patch.object(q.gateway,"chat") as chat:
            row=q.run(manifest(TASK),".")[0]
            self.assertEqual(row["status"],"deferred")
            chat.assert_not_called()
    def test_exact_model_no_fallback(self):
        with patch.object(q,"source_prompt",return_value=("prompt",[])),patch.object(q.gateway,"chat",return_value={"model":"wrong","text":"{}"}) as chat:
            row=q.dispatch(TASK,BASE,".","deepseek/test:free","key",True)
            self.assertEqual(row["status"],"deferred")
            self.assertEqual(chat.call_count,1)
            self.assertTrue(chat.call_args.args[-1])
    def test_handoff_only(self):
        body={"files":[{"path":TASK["owns"][0],"content":"proposed"}],"tests":["test contract"],"limitations":[]}
        with patch.object(q,"source_prompt",return_value=("prompt",[])),patch.object(q.gateway,"chat",return_value={"model":"deepseek/test:free","text":json.dumps(body)}):
            row=q.dispatch(TASK,BASE,".","deepseek/test:free","key",True)
            self.assertEqual(row["status"],"proposal-ready")
            self.assertFalse(row["testsExecuted"])
            self.assertEqual(row["proposal"],body)
    def test_worker_budget(self):
        with self.assertRaises(ValueError):
            q.run(manifest(TASK),".",workers=3)
    def test_no_model_available(self):
        with patch.dict(os.environ,{"OPENROUTER_API_KEY":"test"},clear=True),patch.object(q.gateway,"discover",return_value=[]),patch.object(q,"source_prompt",return_value=("prompt",[])),patch.object(q.gateway,"chat") as chat:
            self.assertEqual(q.run(manifest(TASK),".",hosted=True)[0]["status"],"deferred")
            chat.assert_not_called()

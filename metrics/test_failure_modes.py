"""Internal source-path checks for four requested evaluator failure modes.

These are controlled local checks, not an external-provider reliability test.
The exact nested evaluate_answer function AST is imported from agent.py; only
request_json is stubbed so timeout/malformed-response paths are deterministic.
"""
from __future__ import annotations
import ast
import asyncio
import json
import logging
import re
import sys
from pathlib import Path
from json import JSONDecoder

ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = ROOT / "backend" / "app" / "interview" / "agent.py"
SOURCE = SOURCE_PATH.read_text(encoding="utf-8")
tree = ast.parse(SOURCE)
names = {"evaluate_answer", "parse_json_object", "is_substantive_answer", "missing_answer_evaluation", "derive_report_scores", "safe_score"}
class SyncAwait(ast.NodeTransformer):
    def visit_Await(self, node):
        return self.visit(node.value)
nodes = []
for n in ast.walk(tree):
    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name in names:
        if isinstance(n, ast.AsyncFunctionDef):
            n = ast.FunctionDef(name=n.name, args=n.args, body=n.body, decorator_list=[], returns=n.returns, type_comment=None)
            n = SyncAwait().visit(n)
        nodes.append(n)
module = ast.Module(body=nodes, type_ignores=[])
ast.fix_missing_locations(module)

def make_evaluator(request_json):
    logger = logging.getLogger("metrics.failure_modes")
    logger.disabled = True
    env = {"logger": logger, "request_json": request_json,
           "re": re, "json": json, "asyncio": asyncio, "httpx": __import__("httpx"), "JSONDecoder": JSONDecoder,
           "domain": "SaaS", "role": "Support Specialist", "difficulty": "Intermediate"}
    exec(compile(module, str(SOURCE_PATH), "exec"), env)
    return env

PARSER_NODE = next(n for n in nodes if n.name == "parse_json_object")
parser_env = {"re": re, "json": json}
exec(compile(ast.Module(body=[PARSER_NODE], type_ignores=[]), str(SOURCE_PATH), "exec"), parser_env)
source_parse_json = parser_env["parse_json_object"]

def empty_path_observation():
    process = next(n for n in ast.walk(tree) if isinstance(n, ast.AsyncFunctionDef) and n.name == "process_answer_task")
    early_return_before_eval = False
    for stmt in ast.walk(process):
        if isinstance(stmt, ast.If) and isinstance(stmt.test, ast.UnaryOp) and isinstance(stmt.test.op, ast.Not) and isinstance(stmt.test.operand, ast.Name) and stmt.test.operand.id == "text":
            early_return_before_eval = any(isinstance(x, ast.Return) for x in ast.walk(stmt)) and not any(isinstance(x, ast.Await) and isinstance(x.value, ast.Call) and isinstance(x.value.func, ast.Name) and x.value.func.id == "evaluate_answer" for x in ast.walk(stmt))
            break
    assert early_return_before_eval
    helpers = make_evaluator(None)
    assert helpers["is_substantive_answer"]("") is False
    assert helpers["missing_answer_evaluation"]()["score"] == 0
    return "Empty transcript returns to WAITING_FOR_ANSWER before evaluator call; no answer result is appended. Missing-answer helper scores 0 but is not reached by this empty-transcript early return."

def long_answer_case():
    answer = "long candidate response " * 20_000
    captured = {}
    def fake(prompt, source):
        captured["prompt"] = prompt
        return {"score": 73, "correctness": "ok", "relevance": 7, "completeness": 7,
                "technical_depth": 6, "communication_score": 70, "feedback": "ok", "strengths": [], "weaknesses": []}
    result = make_evaluator(fake)["evaluate_answer"]("Explain the case", answer)
    assert answer not in captured["prompt"] and len(captured["prompt"].split("Candidate Answer: ",1)[1].split("\n\nProvide",1)[0]) == 8000 and result["score"] == 73
    return {"input_characters":len(answer),"prompt_answer_characters":8000,"truncated":True}

def timeout_case():
    def fake(prompt, source):
        timeout_case.calls += 1
        raise TimeoutError("controlled internal timeout")
    timeout_case.calls = 0
    result = make_evaluator(fake)["evaluate_answer"]("Question", "Non-empty answer")
    assert result["status"] == "evaluation_failed" and result["score"] is None
    assert timeout_case.calls == 3
    return {"provider_calls":timeout_case.calls,"status":result["status"],"numeric_score":result["score"]}

def malformed_json_case():
    def fake(prompt, source):
        return source_parse_json('{"score":')
    result = make_evaluator(fake)["evaluate_answer"]("Question", "Non-empty answer")
    assert result["status"] == "evaluation_failed" and result["score"] is None
    return {"status":result["status"],"numeric_score":result["score"]}

def failed_scores_case():
    derive = make_evaluator(lambda prompt, source: {})["derive_report_scores"]
    valid = {"answer":"valid answer", "is_substantive_answer":True, "score":80,
             "evaluation":{"technical_depth":7,"communication_score":75}}
    failed = {"answer":"failed answer", "is_substantive_answer":True, "score":None,
              "evaluation_status":"evaluation_failed", "evaluation":{"status":"evaluation_failed"}}
    mixed = derive([valid, failed])
    only_failed = derive([failed])
    assert mixed["overall_score"] == 80 and mixed["communication_score"] == 75
    assert only_failed["overall_score"] is None
    return {"mixed_overall_score":mixed["overall_score"],"mixed_communication_score":mixed["communication_score"],"all_failed_overall_score":only_failed["overall_score"]}

def main():
    empty = empty_path_observation()
    long_result = long_answer_case()
    timeout_result = timeout_case()
    malformed_result = malformed_json_case()
    score_result = failed_scores_case()
    results = [
        {"case":"empty transcript","result":empty},
        {"case":"very long answer","result":long_result},
        {"case":"API timeout","result":timeout_result},
        {"case":"malformed LLM JSON","result":malformed_result},
        {"case":"failed-score aggregation","result":score_result},
    ]
    print(json.dumps({"label":"internal test set","case_count":len(results),"results":results,
        "caveat":"Timeout is injected locally; malformed response is parsed locally; long input checks source prompt construction only. These do not establish Groq service behavior."},indent=2))

if __name__ == "__main__":
    main()

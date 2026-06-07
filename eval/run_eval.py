"""Mini-évaluation manuelle/semi-auto du RAG.

Usage : python eval/run_eval.py <doc_id> [api_url]
Vérifie 2 heuristiques par cas : présence de citation [n] et détection du 'je ne sais pas'.
"""
import json
import sys
from pathlib import Path
from urllib import request

API = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8000"
DOC = sys.argv[1] if len(sys.argv) > 1 else ""
CASES = json.loads(Path(__file__).with_name("eval_questions.json").read_text())["cases"]


def ask(question: str) -> str:
    body = json.dumps({"doc_ids": [DOC] if DOC else [], "messages": [
        {"role": "user", "content": question}]}).encode()
    req = request.Request(f"{API}/chat", body, {"Content-Type": "application/json"})
    out = ""
    for line in request.urlopen(req):
        s = line.decode()
        if s.startswith("data: ") and '"t"' in s:
            out += json.loads(s[6:]).get("t", "")
    return out


def main() -> None:
    for c in CASES:
        ans = ask(c["question"])
        cited = "[" in ans and "]" in ans
        idk = "je ne trouve pas" in ans.lower()
        ok = cited if c["must_cite"] else idk
        print(f"[{'PASS' if ok else 'CHECK'}] {c['question']}\n  -> {ans[:160]}\n")


if __name__ == "__main__":
    main()

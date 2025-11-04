import json, os, asyncio
import pandas as pd
from ragas import evaluate
from ragas.metrics import answer_relevancy, faithfulness
from gateway.model_router.router import ModelRouter
from gateway.rag.retrieve import search_recipes

async def run():
    # Very light RAGAS example: we treat retrieved recipe titles as "contexts"
    gold_path = os.path.join(os.path.dirname(__file__), "goldens", "meals.jsonl")
    rows = [json.loads(l) for l in open(gold_path)]
    router = ModelRouter()
    records = []
    for g in rows:
        vec = (await router.embed([g["query"]]))[0]
        hits = search_recipes(vec, k=8)
        contexts = ["; ".join(h["meta"]["ingredients"]) for h in hits]
        # Fake "answer" as titles concatenation (since synthesis happens elsewhere)
        answer = "; ".join([h["meta"]["title"] for h in hits[:5]])
        question = g["query"]
        records.append({"question":question, "answer":answer, "contexts":contexts})
    df = pd.DataFrame(records)
    result = evaluate(df, metrics=[answer_relevancy, faithfulness])
    print(result)

if __name__ == "__main__":
    asyncio.run(run())

"""
RAG evaluation for BidForge.

Indexes the sample knowledge base in eval/corpus with the same chunking, embedding and
retrieval code the API uses, then asks the questions in eval/questions.json and reports:

  Retrieval (no LLM needed)
    hit rate@k  share of questions whose expected source document is in the top k chunks
    MRR         mean reciprocal rank of the first chunk from the expected document

  Generation (needs OPENAI_API_KEY or MISTRAL_API_KEY)
    faithfulness       share of the claims in an answer that its retrieved context supports.
                       Same definition as the RAGAS faithfulness metric: an LLM splits the
                       answer into claims and judges each one against the context.
    citation accuracy  share of answers that cite, with an [n] marker, a chunk from the
                       expected source document

Usage (from the backend folder):
    python eval/run_eval.py                 # retrieval only when no LLM key is set
    python eval/run_eval.py --skip-generation
    python eval/run_eval.py --limit 5       # first 5 questions only
"""
import argparse
import json
import os
import re
import sys
import tempfile
from datetime import date

EVAL_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.dirname(EVAL_DIR)
sys.path.insert(0, BACKEND_DIR)

# Index into a throwaway folder so the evaluation never touches the real knowledge base.
# This has to be set before the app modules are imported.
os.environ["CHROMA_PERSIST_DIR"] = tempfile.mkdtemp(prefix="bidforge_eval_")

from app.core.config import settings  # noqa: E402
from app.core.vector_store import add_to_vector_store  # noqa: E402
from app.services.ai_service import AIService  # noqa: E402
from app.services.parser_service import PDFParserService  # noqa: E402
from app.services.retrieval import retrieve_sources  # noqa: E402

TOP_K = 5
JUDGE_SYSTEM_PROMPT = "You are a strict fact checker. You answer only with JSON."
JUDGE_PROMPT = """
Break the ANSWER into its individual factual claims. For each claim decide whether it is
directly supported by the CONTEXT. A claim is supported only if the context states it;
general knowledge does not count. Ignore headings, citation markers such as [1], and
sentences that state no fact.

CONTEXT:
---
{context}
---

ANSWER:
---
{answer}
---

Return only JSON in this form:
{{"claims": [{{"claim": "text of the claim", "supported": true}}]}}
"""


def category_of(filename: str) -> str:
    for prefix in ("past_proposal", "case_study", "resume"):
        if filename.startswith(prefix):
            return prefix
    return "boilerplates"


def index_corpus() -> int:
    """Chunks and embeds every document in eval/corpus. Returns the number of chunks."""
    corpus_dir = os.path.join(EVAL_DIR, "corpus")
    total = 0
    for filename in sorted(os.listdir(corpus_dir)):
        with open(os.path.join(corpus_dir, filename), encoding="utf-8") as handle:
            chunks = PDFParserService.chunk_text(handle.read())
        for position, chunk in enumerate(chunks):
            add_to_vector_store(
                chunk,
                {"kb_id": filename, "title": filename, "category": category_of(filename), "chunk_index": position},
                f"{filename}_chunk_{position}",
            )
        total += len(chunks)
    return total


def first_hit_rank(sources, expected_source: str):
    """1-based rank of the first retrieved chunk that comes from the expected document."""
    for source in sources:
        if source["title"] == expected_source:
            return source["index"]
    return None


def llm_provider():
    if settings.OPENAI_API_KEY:
        return "openai"
    if AIService._mistral_key():
        return "mistral"
    return None


def judge(prompt: str) -> dict:
    """Sends the fact-checking prompt to whichever LLM is configured and parses its JSON reply."""
    if settings.OPENAI_API_KEY:
        response = AIService._get_client().chat.completions.create(
            model="gpt-4o",
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": JUDGE_SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=0,
        )
        raw = response.choices[0].message.content
    else:
        from app.services.proposal_generator import ProposalGeneratorService
        raw = ProposalGeneratorService(api_key=AIService._mistral_key())._call_mistral(JUDGE_SYSTEM_PROMPT, prompt)

    match = re.search(r"\{.*\}", raw, re.DOTALL)
    return json.loads(match.group(0) if match else raw)


def faithfulness(answer: str, sources) -> tuple:
    """Returns (supported claims, total claims) for one answer."""
    context = "\n\n".join(f"[{source['index']}] {source['text']}" for source in sources)
    claims = judge(JUDGE_PROMPT.format(context=context, answer=answer)).get("claims", [])
    supported = sum(1 for claim in claims if claim.get("supported") is True)
    return supported, len(claims)


def cites_expected_source(answer: str, sources, expected_source: str) -> bool:
    cited = {int(number) for number in re.findall(r"\[(\d+)\]", answer)}
    return any(source["index"] in cited and source["title"] == expected_source for source in sources)


def main():
    parser = argparse.ArgumentParser(description="Evaluate BidForge retrieval and answer faithfulness.")
    parser.add_argument("--skip-generation", action="store_true", help="only measure retrieval")
    parser.add_argument("--limit", type=int, default=None, help="evaluate only the first N questions")
    parser.add_argument("--output", default=os.path.join(EVAL_DIR, "results.json"))
    args = parser.parse_args()

    with open(os.path.join(EVAL_DIR, "questions.json"), encoding="utf-8") as handle:
        questions = json.load(handle)[: args.limit]

    embedding = "OpenAI text-embedding-3-small" if settings.OPENAI_API_KEY else "all-MiniLM-L6-v2 (local)"
    provider = None if args.skip_generation else llm_provider()

    print(f"Indexing corpus with {embedding} embeddings...")
    chunk_count = index_corpus()
    print(f"Indexed {chunk_count} chunks. Evaluating {len(questions)} questions.\n")

    rows = []
    for item in questions:
        sources = retrieve_sources(item["question"], n_results=TOP_K)
        rank = first_hit_rank(sources, item["expected_source"])
        row = {
            "id": item["id"],
            "question": item["question"],
            "expected_source": item["expected_source"],
            "retrieved": [source["title"] for source in sources],
            "rank": rank,
        }

        if provider:
            answer = AIService.generate_proposal_section(
                rfp_title="Evaluation RFP",
                section_title="Response to evaluation question",
                section_requirements=item["question"],
                kb_chunks=[source["text"] for source in sources],
                source_titles=[source["title"] for source in sources],
            )
            supported, total = faithfulness(answer, sources)
            row.update({
                "answer": answer,
                "claims_supported": supported,
                "claims_total": total,
                "faithfulness": round(supported / total, 3) if total else None,
                "cites_expected_source": cites_expected_source(answer, sources, item["expected_source"]),
            })

        rows.append(row)
        print(f"  {item['id']}  rank={rank if rank else '-':<3} {item['question'][:70]}")

    count = len(rows)
    summary = {
        "date": date.today().isoformat(),
        "questions": count,
        "chunks_indexed": chunk_count,
        "embedding_model": embedding,
        "top_k": TOP_K,
        "hit_rate_at_1": round(sum(1 for row in rows if row["rank"] == 1) / count, 3),
        "hit_rate_at_3": round(sum(1 for row in rows if row["rank"] and row["rank"] <= 3) / count, 3),
        "hit_rate_at_5": round(sum(1 for row in rows if row["rank"]) / count, 3),
        "mrr": round(sum(1 / row["rank"] for row in rows if row["rank"]) / count, 3),
        "generation_model": None,
        "faithfulness": None,
        "citation_accuracy": None,
    }

    if provider:
        scored = [row["faithfulness"] for row in rows if row.get("faithfulness") is not None]
        summary["generation_model"] = "gpt-4o" if provider == "openai" else "mistral-large-latest"
        summary["faithfulness"] = round(sum(scored) / len(scored), 3) if scored else None
        summary["citation_accuracy"] = round(sum(1 for row in rows if row["cites_expected_source"]) / count, 3)

    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump({"summary": summary, "questions": rows}, handle, indent=2)

    print("\n| Metric | Score |")
    print("|---|---|")
    print(f"| Hit rate@1 | {summary['hit_rate_at_1']:.0%} |")
    print(f"| Hit rate@3 | {summary['hit_rate_at_3']:.0%} |")
    print(f"| Hit rate@5 | {summary['hit_rate_at_5']:.0%} |")
    print(f"| MRR | {summary['mrr']:.3f} |")
    if provider:
        print(f"| Faithfulness | {summary['faithfulness']} |")
        print(f"| Citation accuracy | {summary['citation_accuracy']:.0%} |")
    else:
        print("\nGeneration metrics were skipped (no OPENAI_API_KEY or MISTRAL_API_KEY, or --skip-generation).")
    print(f"\nDetails written to {args.output}")


if __name__ == "__main__":
    main()

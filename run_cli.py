"""No-dependency CLI fallback for environments without Streamlit."""
import argparse
from datetime import date

from engine import as_markdown, build_brief, connect, generate_llm_narrative


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate cited synthetic client meeting briefing")
    parser.add_argument("--client", default="AMG", help="Canonical client name or registered alias")
    parser.add_argument("--role", choices=["analyst", "coverage", "guest"], default="analyst")
    parser.add_argument("--date", default="2026-12-01", help="YYYY-MM-DD")
    parser.add_argument("--llm", action="store_true", help="Request optional LLM rewrite")
    args = parser.parse_args()

    db, stats = connect()
    brief = build_brief(db, args.client, args.role, date.fromisoformat(args.date))
    print(as_markdown(brief))
    print("\nIngestion diagnostics:", stats)
    if args.llm:
        print("\n## LLM narrative (needs review)\n", generate_llm_narrative(brief))


if __name__ == "__main__":
    main()

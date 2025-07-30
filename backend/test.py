from sympy import pretty
from crawler import PoliticalIntelligenceCrawler
from rag import EnhancedPoliticalRAG

def main():
        party = "RJD"
        election = "2025"
        state = "Bihar"
        data_sources = {
            "survey": "./data/political_survey_database.json",
            "party_data": "./data/party_profiles.json",
            "electoral_history": "./data/party_profiles.json"
        }
        rag = EnhancedPoliticalRAG(data_sources=data_sources)
        crawler_data = PoliticalIntelligenceCrawler().collect_comprehensive_data(party, election, state)
        # session_id = rag.ingest_crawler_data(crawler_data, party, election, state)
        # slide_header = "Campaign Strategy & Current Political Positioning"
        # strategic_query = f"{slide_header} for {party} for {election} election {state} current political strategy campaign intelligence"
        # rag_context = rag.generate_strategic_context_with_realtime(
        #     strategic_query,
        #     focus_party=party,
        #     include_historical=True,
        #     include_realtime=True
        # )
        # print("Strategic context generated:")
        # print(rag_context)
        # realtime_results = rag.search_real_time_intelligence(
        #     f"{party} recent developments ground sentiment", top_k=3
        # )
        # print("Real-time intelligence results:")
        # print(realtime_results)
if __name__ == "__main__":
    main()
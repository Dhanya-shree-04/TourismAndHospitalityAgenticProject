import os

from dotenv import load_dotenv
from tavily import TavilyClient


# ---------------------------------
# Load environment variables
# ---------------------------------

load_dotenv()

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

print("TAVILY KEY FOUND:", bool(TAVILY_API_KEY))


# ---------------------------------
# Create Tavily client
# ---------------------------------

if not TAVILY_API_KEY:
    raise ValueError("TAVILY_API_KEY not found in .env file")

tavily_client = TavilyClient(
    api_key=TAVILY_API_KEY
)


# ---------------------------------
# Search Destination
# ---------------------------------

def search_destination(destination):

    print("\n================================")
    print("       TAVILY DESTINATION TEST")
    print("================================")

    print("Destination:", destination)
    print("Tavily key exists:", bool(TAVILY_API_KEY))

    # ---------------------------------
    # Test query
    # ---------------------------------

    test_query = f"{destination} tourist attractions places to visit"

    print("\nQUERY:")
    print(test_query)

    try:

        # ---------------------------------
        # Call Tavily
        # ---------------------------------

        response = tavily_client.search(
            query=test_query,
            search_depth="advanced",
            max_results=2
        )

        print("\nTAVILY CALL SUCCESS")

        # ---------------------------------
        # Get results
        # ---------------------------------

        search_results = response.get("results", [])

        print("RESULT COUNT:", len(search_results))

        # ---------------------------------
        # Print first result
        # ---------------------------------

        if search_results:

            print("\n========== FIRST RESULT ==========")

            first_result = search_results[0]

            print("TITLE:")
            print(first_result.get("title", ""))

            print("\nURL:")
            print(first_result.get("url", ""))

            print("\nCONTENT:")
            print(first_result.get("content", "")[:1000])

            print("\n==================================")

        else:

            print("\nNO RESULTS RETURNED BY TAVILY")

        # ---------------------------------
        # Return formatted results
        # ---------------------------------

        results = []

        for result in search_results:

            content = result.get("content", "")

            results.append({
                "title": result.get("title", ""),
                "content": content[:500],
                "url": result.get("url", "")
            })

        return results

    except Exception as e:

        # ---------------------------------
        # Show exact Tavily error
        # ---------------------------------

        print("\n========== TAVILY CALL ERROR ==========")
        print(repr(e))
        print("=======================================")

        return []
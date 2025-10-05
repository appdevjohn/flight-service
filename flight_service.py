import argparse, sys, requests, ollama

API_BASE = "https://aviationweather.gov/api/data/metar"
MODEL = 'llama3.1:8b'

def fetch_metars(icaos: list[str]):
    """
    Fetch METAR data for multiple airports.
    """
    params = {"ids": ",".join(icaos), "format": "json"}
    headers = {"User-Agent": "flysafe-demo/1.0 (+learning demo)"}  # polite per API guidance
    r = requests.get(API_BASE, params=params, headers=headers, timeout=15)
    if r.status_code == 204:
        return []  # valid request, no data
    r.raise_for_status()
    return r.json()

def assess(metar):
    """
    Summarize METAR data in natural English.
    """
    prompt = f"""
        Respond with a statement summarizing the weather conditions given the following data.
        The statement should be a sentence. Do not include bullet points or lists. Include wind
        speed, visibility, cloud layers and altitudes, barometric pressure, and the airport name.

        <data>
        {str(metar)}
        </data>
    """
    response = ollama.generate(model=MODEL, prompt=prompt)
    return response['response']

def flight_check(origin, destination):
    """
    Generates a statement that describes the safety of a VFR flight.
    """
    prompt = f"""
        Respond with a opinion on whether or not it is safe for a VFR flight given the
        following conditions at both airports. Considor VFR minimums for visibility and ceilings, 
        and considor more nuanced data like wind speed that could make conditions more dangerous
        if other factors are limiting.

        For example, if the visibility is 1 mile, VFR flight can be ruled out completely.
        Low visibility and ceilings might still be possible with VFR, but the statement should
        offer a warning about personal minimum and address the gray area of go/no-go decision
        making.

        Respond only with a statement. Do not respond with recommendations, bulleted points,
        or lists. Only respond with a statement giving an opinion on VFR viability.
        
        Assume the following personal minimums. Wind of 12 or less knots. A ceiling of 4,000 feet
        or higher. Visibility of 5 miles or more.

        <origin>
        {origin}
        </origin>
        <destination>
        {destination}
        </destination>
    """
    response = ollama.generate(model=MODEL, prompt=prompt)
    return response['response']

def main():
    p = argparse.ArgumentParser(
        description="Quick VFR conditions check between two airports using METARs."
    )
    p.add_argument("origin", help="Origin airport (ICAO, e.g., KTTA)")
    p.add_argument("destination", help="Destination airport (ICAO, e.g., KLHZ)")
    args = p.parse_args()

    icaos = [args.origin.upper(), args.destination.upper()]
    try:
        metars = fetch_metars(icaos)
    except requests.HTTPError as e:
        print(f"HTTP error from API: {e}", file=sys.stderr); sys.exit(2)
    except requests.RequestException as e:
        print(f"Network error: {e}", file=sys.stderr); sys.exit(2)

    if not metars or any(m is None for m in metars):
        print("Could not retrieve METAR(s) for one or both airports.")
        sys.exit(1)

    assessments = [assess(m) for m in metars]
    origin, destination = assessments

    summary = flight_check(origin, destination)

    print("\n=== VFR Flight Check ===\n")
    print("Origin:\n")
    print(origin)
    print("\nDestination:\n")
    print(destination)
    print("\nSummary:\n")
    print(summary)

if __name__ == "__main__":
    main()
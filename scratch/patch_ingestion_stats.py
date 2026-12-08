with open("backend/app/services/ingestion_service.py", "r", encoding="utf-8") as f:
    text = f.read()

prefix_code = """_CUMULATIVE_STATS = {
    "total_received": 0,
    "accepted": 0,
    "duplicates_skipped": 0,
    "validation_errors": 0,
}

def get_ingestion_cumulative_stats() -> Dict[str, int]:
    return dict(_CUMULATIVE_STATS)

"""

if "_CUMULATIVE_STATS" not in text:
    text = text.replace("def generate_event_id", prefix_code + "def generate_event_id")
    update_stats_code = """    _CUMULATIVE_STATS["total_received"] += total
    _CUMULATIVE_STATS["accepted"] += accepted
    _CUMULATIVE_STATS["duplicates_skipped"] += duplicates
    _CUMULATIVE_STATS["validation_errors"] += errors

    result = IngestionResult("""
    text = text.replace("    result = IngestionResult(", update_stats_code)
    with open("backend/app/services/ingestion_service.py", "w", encoding="utf-8") as f:
        f.write(text)
    print("Updated ingestion_service.py with cumulative stats")
else:
    print("Already present")

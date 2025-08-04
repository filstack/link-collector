from fastapi import FastAPI, Query
from typing import List
from simple_link_collector import SimpleLinkCollector

app = FastAPI()

@app.get("/collect")
async def collect(query: str = Query(..., min_length=1), max: int = 10):
    collector = SimpleLinkCollector(headless=True)
    results = await collector.collect_links(query=query, max_results=max)
    return results or []

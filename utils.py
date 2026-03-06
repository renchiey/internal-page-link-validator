import json
from pathlib import Path
from typing import TypedDict


class Cache(TypedDict):
    valid: list[str]
    queue: list[str]


CACHE_FILE = Path("cache.json")
RESULTS_FILE = Path("results.json")


class CacheManager:
    def __init__(self, filepath: Path):
        self.filepath: Path = filepath
        self.valid: list[str] = []
        self.queue: list[str] = []

    def load(self) -> Cache:
        if self.filepath.exists():
            with open(self.filepath, "r") as f:
                return json.load(f)
        return {"valid": [], "queue": []}

    def save(self, results: Cache):
        with open(self.filepath, "w") as f:
            json.dump(results, f, indent=2)

    def get_valid_links(self) -> set[str]:
        results = self.load()
        return set(results.get("valid", []))

    def get_queue(self) -> list[str]:
        results = self.load()
        return results.get("queue", [])

    def add_valid_links(self, links: list[str]):
        results = self.load()
        valid_set = set(results.get("valid", []))
        valid_set.update(links)
        results["valid"] = sorted(valid_set)
        self.save(results)

    def save_queue(self, links: list[str]):
        results = self.load()
        queue_set = set(results.get("queue", []))
        queue_set.update(links)
        results["queue"] = sorted(queue_set)
        self.save(results)

    def clear_queue(self):
        results = self.load()
        results["queue"] = []
        self.save(results)


class ResultsManager:
    def __init__(self, filepath: Path):
        self.filepath = filepath

    def load(self) -> dict[str, list[str]]:
        if self.filepath.exists():
            with open(self.filepath, "r") as f:
                return json.load(f)
        return {}

    def save(self, results: dict[str, list[str]]):
        with open(self.filepath, "w") as f:
            json.dump(results, f, indent=2)

    def get_broken_links(self) -> dict[str, list[str]]:
        return self.load()

    def add_broken_link(self, broken_url: str, page_url: str):
        results = self.load()
        if broken_url not in results:
            results[broken_url] = []
        if page_url not in results[broken_url]:
            results[broken_url].append(page_url)
        self.save(results)

    def add_broken_links(self, links_with_pages: list[tuple[str, str]]):
        results = self.load()
        for broken_url, page_url in links_with_pages:
            if broken_url not in results:
                results[broken_url] = []
            if page_url not in results[broken_url]:
                results[broken_url].append(page_url)
        self.save(results)


cache = CacheManager(CACHE_FILE)
broken_links = ResultsManager(RESULTS_FILE)

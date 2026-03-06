import asyncio
import argparse
import sys
import signal
from playwright.async_api import async_playwright
from collections import deque
from typing import Any

from urllib.parse import urlparse
from utils import cache, broken_links


async def validate_links(
    url: str,
    domain: str,
    filters: list[str] = [],
    on_progress=None,
    on_queue_update=None,
    on_status=None,
):
    results: dict[str, list[Any]] = {"valid": [], "broken": []}

    valid_cache_links = cache.get_valid_links()
    broken_cache_links = broken_links.get_broken_links()
    queue_cache_links = cache.get_queue()

    found: set[str] = set(valid_cache_links)
    newly_found: set[str] = set()
    queue: deque[str] = deque()
    processed_count: int = 0

    for broken_url in broken_cache_links:
        if broken_url not in found:
            queue.append(broken_url)

    for link in queue_cache_links:
        if link not in found:
            queue.append(link)

    if url not in found:
        queue.append(url)

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        context = await browser.new_context(ignore_https_errors=True)
        page = await context.new_page()

        try:
            while queue:
                current_url = queue.pop()

                try:
                    response = await page.goto(current_url)
                    if response and response.status >= 400:
                        if response.status >= 500:
                            continue

                        results["broken"].append(
                            (current_url, f"Failed with error code: {response.status}")
                        )
                        broken_links.add_broken_link(current_url, current_url)

                        print(f"✗ {current_url} - Status code: {response.status}")
                        continue
                except Exception as e:
                    print(f"Error loading page: {current_url} \n {e}")
                    continue

                await page.wait_for_load_state("networkidle")

                # Build filter string for JavaScript
                filter_conditions = " || ".join([f"h.includes('{f}')" for f in filters])
                if filter_conditions:
                    url_filter = f".filter(h => {filter_conditions})"
                else:
                    url_filter = ""

                # HREF SELECTOR
                links: list[str] = await page.eval_on_selector_all(
                    "a[href]",
                    f"""
                    anchors => anchors.map(a => {{
                        const href = a.href;
                        try {{
                            return new URL(href).href;
                        }} catch {{
                            return null;
                        }}
                    }}).filter(h => h !== null)
                    .filter(h => h.startsWith('https://{domain}/') )
                    {url_filter}
                    .filter(h => !/\\.(jpg|jpeg|png|gif|svg|webp|ico|css|js|woff|woff2|ttf|eot|otf|pdf|zip|rar|doc|docx|xls|xlsx|ppt|pptx|mp4|mp3|wav|ogg|webm|avi|mov)$/i.test(h))
                    """,
                )

                unique_links = list(set(links))

                broken_links_on_page = []
                valid_links_on_page = []

                count = 0
                for link in unique_links:
                    if link not in found:
                        total_links = 0
                        total_links += 1
                        count += 1
                        found.add(link)
                        newly_found.add(link)
                        queue.append(link)

                for link in unique_links:
                    if "/404" in link:
                        broken_links_on_page.append((link, current_url))
                    else:
                        valid_links_on_page.append(link)

                if broken_links_on_page:
                    broken_links.add_broken_links(broken_links_on_page)

                processed_count += 1
                queue_size = len(queue)
                found_count = len(found)

                if on_status:
                    on_status(processed_count, queue_size, found_count)

                if on_progress:
                    print(f"Found {count} new unique links to validate")

                if on_queue_update:
                    on_queue_update(list(queue))

                if on_progress:
                    on_progress(valid_links_on_page, broken_links_on_page, list(queue))

        finally:
            for link in newly_found:
                if "/404" in link:
                    results["broken"].append((link, "URL contains /404"))
                else:
                    results["valid"].append(link)

            new_valid = [link for link in results["valid"]]

            if new_valid:
                cache.add_valid_links(new_valid)

            cache.clear_queue()

            await browser.close()

    return results, list(queue)


def main():
    parser = argparse.ArgumentParser(description="Validate links on a website")
    _ = parser.add_argument("url", help="The starting URL to validate links from")
    _ = parser.add_argument(
        "--filter",
        "-f",
        action="append",
        dest="filters",
        default=[],
        help="Filter URLs to only validate those containing this string (can be used multiple times)",
    )

    args = parser.parse_args()

    url = args.url
    filters = args.filters

    parsed_url = urlparse(url)
    domain = parsed_url.netloc

    interrupted = False
    validation_results = {"valid": [], "broken": []}
    newly_found_state = {"valid": [], "broken": []}

    def signal_handler(signum, frame):
        nonlocal interrupted
        interrupted = True
        print("\n\nInterrupted! Saving results...")

        broken_links_list = [(link, err) for link, err in newly_found_state["broken"]]
        new_valid = newly_found_state["valid"]

        if new_valid:
            cache.add_valid_links(new_valid)

        print("Cache saved. Exiting.")
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    def on_progress(all_valid, broken_on_page, current_queue):
        if interrupted:
            raise KeyboardInterrupt()

        cache.save_queue(current_queue)

        valid_in_new = []
        broken_in_new = []
        for link in broken_on_page:
            broken_in_new.append(link)
        newly_found_state["valid"].extend(valid_in_new)
        newly_found_state["broken"].extend(broken_in_new)

    def on_status(processed: int, queue_size: int, found_count: int):
        print(
            f"\rProcessed: {processed} | Queue: {queue_size} | Found: {found_count}",
            end="\t",
            flush=True,
        )

    results, remaining_queue = asyncio.run(
        validate_links(url, domain, filters, on_progress, cache.save_queue, on_status)
    )

    print()

    newly_found_state["valid"] = results["valid"]
    newly_found_state["broken"] = results["broken"]

    print("\n" + "=" * 50)
    print(f"Summary: {len(results['valid'])} valid, {len(results['broken'])} broken")

    if results["broken"]:
        print("\nBroken links:")
        broken_map = broken_links.get_broken_links()
        for link, error in results["broken"]:
            print(f"  - {link}: {error}")

        print("Check results.json for more information.")
  


if __name__ == "__main__":
    main()

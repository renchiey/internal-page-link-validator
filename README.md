# Page Link Validator

A script that crawls a website to find and validate all internal links. It checks each page and identifies broken links, storing results in cache files for resumable validation.

## Usage

```bash
uv run main.py <url> [--filter <string>]
```

Examples:
```bash
# Validate all pages on the domain
uv run main.py https://jefferydkshver.ddev.site/global-en/home

# Only validate pages containing 'global-en'
uv run main.py https://jefferydkshver.ddev.site --filter global-en

# Validate pages containing 'global-en' OR 'in-en'
uv run main.py https://jefferydkshver.ddev.site --filter global-en --filter in-en
```

If an error is returned when trying to run the script, ensure that both the **cache.json** and **results.json** is deleted then try running again.

## Options

- `url` (required): The starting URL to validate links from
- `--filter`, `-f` (optional): Filter URLs to only validate those containing this string. Can be used multiple times to add more filters.

## How It Works

1. **Starting URL**: The script begins at the provided URL
2. **Crawling**: It discovers all internal links on each page
3. **Validation**: Each discovered link is visited and checked for validity
4. **Caching**: Progress is saved to cache files for resumability

## Cache Files

The script creates two cache files:

### `cache.json`
Stores valid links and the current queue of URLs to validate:
- `valid`: Array of URLs that have been validated successfully
- `queue`: Array of URLs still pending validation

### `results.json`
Stores broken links and the pages where they were found:
```json
{
  "https://broken-url.com": ["page1.com", "page2.com"]
}
```

## Interpreting Output

### Progress Display
During validation, you'll see:
```
Processed: 10 | Queue: 25 | Found: 150
```
- **Processed**: Number of pages validated so far
- **Queue**: Number of pages still pending validation
- **Found**: Total unique links discovered

### Console Output
- `✓` - A valid link was found
- `✗` - A broken link was found (with error details)

### Summary
At the end, you'll see:
```
Summary: 150 valid, 3 broken

Broken links:
  - https://example.com/broken: URL contains /404
    Found on: https://example.com/page1, https://example.com/page2
```

## Resuming Validation

The script saves progress automatically. If interrupted, you can run it again with the same starting URL to continue where it left off:
- Valid links are skipped (already validated)
- Broken links are re-validated
- Queue is restored from cache

## Clearing Cache

To start fresh, delete the cache files:
```bash
rm cache.json results.json
```

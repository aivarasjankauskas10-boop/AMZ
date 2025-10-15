# Amazon.pl Product Availability Checker

This repository contains a beginner-friendly Python script that checks the stock status of Amazon.pl product URLs and writes the results to a CSV or JSON file.

## 1. Install Python

Make sure Python 3.9 or newer is installed. You can verify your version with:

```bash
python --version
```

If `python` points to Python 2 on your system, try `python3` instead.

## 2. Create a virtual environment (optional but recommended)

Creating a virtual environment keeps the required packages isolated from the rest of your system:

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows use: .venv\Scripts\activate
```

To leave the environment later, run `deactivate`.

## 3. Install dependencies

The script relies on the `requests` and `lxml` packages. Install them with:

```bash
pip install -r requirements.txt
```

If you are not using a virtual environment, you may need administrator rights (or use `pip install --user ...`).

## 4. Prepare the list of URLs

Create a plain text file (for example, `urls.txt`) containing one Amazon.pl product URL per line. Lines starting with `#` are ignored, which allows you to leave comments or temporarily disable some URLs.

Example `urls.txt`:

```
https://www.amazon.pl/dp/example-product-1
https://www.amazon.pl/dp/example-product-2
# https://www.amazon.pl/dp/example-product-3  <- ignored because of the leading '#'
```

## 5. Run the checker

Use the script to process your list and export the results to CSV (default) or JSON.

### CSV output (default)

```bash
python amazon_stock_checker.py --input urls.txt --output results.csv
```

### JSON output

```bash
python amazon_stock_checker.py --input urls.txt --output results.json --format json
```

You can also pass URLs directly on the command line without using a file:

```bash
python amazon_stock_checker.py --url https://www.amazon.pl/dp/example-product-1 --url https://www.amazon.pl/dp/example-product-2
```

The script prints progress information, waits a random amount of time (between 1.5 and 3.5 seconds by default) between requests, and finally saves the availability details to the chosen output file.

## 6. Understand the output

The CSV or JSON file includes these columns/fields:

- `url`: The Amazon product URL that was checked.
- `status`: `success` for successful requests, `http_error` for HTTP errors, or `error` for network issues.
- `title`: The product title detected on the page (if available).
- `availability`: Text describing the stock status (for example, "In stock" or "Currently unavailable"). If the script cannot determine it, the value is `Unknown` and an explanatory note is placed in the `error` column.
- `last_checked`: The UTC timestamp when the product was processed.
- `http_status`: The numeric HTTP status code returned by Amazon (e.g., 200, 404).
- `error`: Any additional diagnostic information.

## 7. Troubleshooting

- If you encounter HTTP 503 or captcha pages, wait a while before retrying or reduce how many URLs you check at once.
- To respect Amazon's servers, keep the default delay range or increase it with `--min-delay` / `--max-delay`.
- Run `python amazon_stock_checker.py --help` to see all available options.

## 8. Optional: Dry run

To confirm which URLs would be processed without making any requests, run:

```bash
python amazon_stock_checker.py --input urls.txt --dry-run
```

This prints the list of URLs and exits without contacting Amazon.

Happy checking!

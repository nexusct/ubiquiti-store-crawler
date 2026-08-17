# Ubiquiti Store Crawler

A Python-based web crawler for the Ubiquiti store website (https://store.ui.com/us/) that downloads pages, product information, images, videos, and PDF files, organizing them in a structured directory format.

## Features

- Crawls the entire Ubiquiti US store website
- Downloads and organizes:
  - HTML pages
  - Product information (JSON format)
  - Images (JPG, PNG, GIF, WebP, SVG)
  - Videos (MP4, WebM, OGG, AVI, MOV)
  - Documents (PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX)
- Extracts structured product data including:
  - Product names, prices, descriptions
  - Categories and specifications
  - Media assets
- Organizes products by category
- Respects rate limiting with configurable delays
- Comprehensive logging to file and console

## Requirements

- Python 3.7 or higher
- Dependencies listed in `requirements.txt`

## Installation

1. Clone this repository:
```bash
git clone https://github.com/nexusct/ubiquiti-store-crawler.git
cd ubiquiti-store-crawler
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

Run the crawler:

```bash
python crawler.py
```

The crawler will:
1. Start from the base URL (https://store.ui.com/us/)
2. Process pages with a 1-second delay between requests (configurable)
3. Download all media files and documents
4. Save structured data to the `ubiquiti_store_content` directory

### Configuration

You can modify these constants in `crawler.py`:

- `BASE_URL`: Starting URL for the crawler
- `OUTPUT_DIR`: Directory where content will be saved (default: `ubiquiti_store_content`)
- `MAX_THREADS`: Maximum number of concurrent download threads (default: 10)
- `DELAY`: Delay between requests in seconds (default: 1)
- `HEADERS`: Custom HTTP headers including User-Agent

### Output Structure

```
ubiquiti_store_content/
├── pages/              # HTML and text content of crawled pages
├── images/             # Downloaded images
├── videos/             # Downloaded videos
├── documents/          # Downloaded documents (PDFs, etc.)
├── products_by_category/  # Products organized by category
├── all_products.json   # Complete product catalog
└── all_content.txt     # All extracted text content
```

## Logging

The crawler creates a `crawler.log` file with detailed information about:
- URLs being processed
- Files being downloaded
- Any errors or warnings encountered

## Best Practices

- **Respect the website**: The crawler includes a delay between requests to avoid overloading the server
- **Monitor rate limits**: If you encounter 429 (Too Many Requests) errors, increase the `DELAY` constant
- **Check robots.txt**: Always verify the site's robots.txt file and crawling policies
- **Storage space**: Ensure you have sufficient disk space for downloaded media files

## Security

Please review our [Security Policy](SECURITY.md) for information about:
- Reporting security vulnerabilities
- Security best practices
- Known security considerations

## Legal and Ethical Considerations

- This tool is for educational and research purposes
- Always respect the website's Terms of Service and robots.txt
- Do not use this tool to overload servers or cause harm
- Respect copyright and intellectual property rights
- Use responsibly and ethically

## Limitations

- Only crawls pages within the `/us/` path on `store.ui.com`
- May not capture dynamically loaded content (JavaScript-rendered)
- Rate limiting may slow down the crawling process
- Some product information may not be extracted if the page structure differs from expected patterns

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is provided as-is for educational purposes. Users are responsible for ensuring compliance with all applicable laws and website terms of service.

## Author

Jim Mazza ([@nexusct](https://github.com/nexusct))

## Acknowledgments

- Built with [requests](https://requests.readthedocs.io/) and [Beautiful Soup](https://www.crummy.com/software/BeautifulSoup/)
- Designed to be respectful of server resources and bandwidth

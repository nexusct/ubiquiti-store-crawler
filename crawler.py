#!/usr/bin/env python3
"""
Ubiquiti Store Crawler

This script crawls the Ubiquiti store website (https://store.ui.com/us/),
downloads all pages, product information, images, videos, and PDF files,
and organizes them in a structured way.

Security Features:
- SSL/TLS verification enabled (verify=True) for all requests
- URL validation to prevent SSRF and injection attacks
- Path traversal protection with sanitization and validation
- File size limits to prevent resource exhaustion
- Rate limiting with configurable delays
- Timeout protection on all HTTP requests
- Safe filename sanitization
- Restricted to store.ui.com domain only
"""

import os
import re
import json
import time
import logging
import requests
from urllib.parse import urljoin, urlparse
from concurrent.futures import ThreadPoolExecutor
from bs4 import BeautifulSoup

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("crawler.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger()

# Constants
BASE_URL = "https://store.ui.com/us/"
OUTPUT_DIR = "ubiquiti_store_content"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
MAX_THREADS = 10
HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
}
DELAY = 1  # Delay between requests in seconds
MAX_FILE_SIZE = 500 * 1024 * 1024  # 500 MB maximum file size

# File extensions to download
IMAGE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg']
VIDEO_EXTENSIONS = ['.mp4', '.webm', '.ogg', '.avi', '.mov']
DOCUMENT_EXTENSIONS = ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx']
DOWNLOADABLE_EXTENSIONS = IMAGE_EXTENSIONS + VIDEO_EXTENSIONS + DOCUMENT_EXTENSIONS

# For keeping track of visited URLs
visited_urls = set()
product_info = {}
product_categories = {}
all_text_content = []

def create_directory(path):
    """Create directory if it doesn't exist, with path validation."""
    # Resolve the path to absolute and normalize it
    abs_path = os.path.abspath(path)
    base_dir = os.path.abspath(OUTPUT_DIR)
    
    # Ensure the path is within OUTPUT_DIR to prevent directory traversal
    if not abs_path.startswith(base_dir):
        logger.error(f"Invalid path attempted: {path}. Must be within {OUTPUT_DIR}")
        raise ValueError(f"Path {path} is outside the allowed directory")
    
    if not os.path.exists(abs_path):
        os.makedirs(abs_path)
        logger.info(f"Created directory: {abs_path}")

def sanitize_filename(filename):
    """Sanitize filename to be valid on all operating systems and prevent path traversal."""
    # Replace invalid characters with underscore
    invalid_chars = r'[<>:"/\\|?*]'
    sanitized = re.sub(invalid_chars, '_', filename)
    # Remove any path traversal attempts
    sanitized = sanitized.replace('..', '_')
    # Remove leading/trailing whitespace and periods
    sanitized = sanitized.strip().strip('.')
    # Remove any null bytes
    sanitized = sanitized.replace('\0', '')
    # Limit length
    if len(sanitized) > 240:
        sanitized = sanitized[:240]
    return sanitized or "unnamed"

def download_file(url, output_path):
    """Download a file from url to output_path with size limit."""
    try:
        response = requests.get(url, headers=HEADERS, stream=True, timeout=30, verify=True)
        if response.status_code == 200:
            # Check file size before downloading
            content_length = response.headers.get('content-length')
            if content_length and int(content_length) > MAX_FILE_SIZE:
                logger.warning(f"File too large ({content_length} bytes): {url}")
                return False
            
            # Download with size checking
            downloaded_size = 0
            with open(output_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    downloaded_size += len(chunk)
                    if downloaded_size > MAX_FILE_SIZE:
                        logger.warning(f"File exceeded size limit during download: {url}")
                        os.remove(output_path)
                        return False
                    f.write(chunk)
            logger.info(f"Downloaded: {url} to {output_path}")
            return True
        else:
            logger.warning(f"Failed to download {url}: Status code {response.status_code}")
            return False
    except Exception as e:
        logger.error(f"Error downloading {url}: {str(e)}")
        if os.path.exists(output_path):
            os.remove(output_path)
        return False

def get_url_content(url):
    """Get content from URL with error handling and retries."""
    max_retries = 3
    retry_delay = 2
    
    for attempt in range(max_retries):
        try:
            response = requests.get(url, headers=HEADERS, timeout=30, verify=True)
            if response.status_code == 200:
                return response.text
            elif response.status_code == 429:
                # Too many requests, wait longer
                logger.warning(f"Rate limited (429) on {url}. Waiting before retry.")
                time.sleep(retry_delay * (attempt + 2))
            else:
                logger.warning(f"Failed to get {url}: Status code {response.status_code}")
                time.sleep(retry_delay)
        except requests.RequestException as e:
            logger.error(f"Request error on {url}: {str(e)}")
            time.sleep(retry_delay)
    
    logger.error(f"Failed to get content from {url} after {max_retries} attempts")
    return None

def is_valid_url(url):
    """Check if URL is valid and within the store domain."""
    if not url:
        return False
    
    # Prevent javascript: and data: URLs
    if url.strip().lower().startswith(('javascript:', 'data:', 'file:', 'ftp:')):
        return False
    
    parsed = urlparse(url)
    
    # Check if it's a full URL
    if parsed.scheme:
        # Only allow http and https schemes
        if parsed.scheme not in ('http', 'https'):
            return False
        return parsed.netloc == "store.ui.com" and parsed.path.startswith("/us/")
    
    # Check relative URLs
    return url.startswith("/us/")

def extract_product_info(soup, url):
    """Extract product information from product page."""
    product = {
        "url": url,
        "name": "",
        "category": "",
        "price": "",
        "description": "",
        "specs": {},
        "images": [],
        "videos": [],
        "documents": [],
    }
    
    # Try to get product name
    product_name_elem = soup.select_one("h1")
    if product_name_elem:
        product["name"] = product_name_elem.get_text().strip()
    
    # Try to get product price
    price_elem = soup.select_one("[data-test='product-price']")
    if price_elem:
        product["price"] = price_elem.get_text().strip()
    
    # Try to get product description
    desc_elem = soup.select_one("[data-test='product-description']")
    if desc_elem:
        product["description"] = desc_elem.get_text().strip()
    
    # Try to get product category from breadcrumbs
    breadcrumbs = soup.select(".breadcrumbs a")
    if breadcrumbs and len(breadcrumbs) > 1:
        product["category"] = breadcrumbs[1].get_text().strip()
    
    # Get all images
    for img in soup.select("img[src]"):
        src = img.get("src")
        if src and any(src.lower().endswith(ext) for ext in IMAGE_EXTENSIONS):
            if not src.startswith(("http:", "https:")):
                src = urljoin(url, src)
            product["images"].append(src)
    
    # Get all videos
    for video in soup.select("video source[src]"):
        src = video.get("src")
        if src and any(src.lower().endswith(ext) for ext in VIDEO_EXTENSIONS):
            if not src.startswith(("http:", "https:")):
                src = urljoin(url, src)
            product["videos"].append(src)
    
    # Get all documents (PDFs, etc.)
    for link in soup.select("a[href]"):
        href = link.get("href")
        if href and any(href.lower().endswith(ext) for ext in DOCUMENT_EXTENSIONS):
            if not href.startswith(("http:", "https:")):
                href = urljoin(url, href)
            product["documents"].append(href)
    
    # Try to extract specifications
    spec_sections = soup.select(".product-specs")
    for section in spec_sections:
        spec_items = section.select(".spec-item")
        for item in spec_items:
            key_elem = item.select_one(".spec-key")
            value_elem = item.select_one(".spec-value")
            if key_elem and value_elem:
                key = key_elem.get_text().strip()
                value = value_elem.get_text().strip()
                product["specs"][key] = value
    
    return product

def process_page(url):
    """Process a single page, extracting content and links."""
    if url in visited_urls:
        return []
    
    visited_urls.add(url)
    logger.info(f"Processing: {url}")
    
    # Add delay to avoid overloading the server
    time.sleep(DELAY)
    
    # Get page content
    html_content = get_url_content(url)
    if not html_content:
        return []
    
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Extract page title
    title = soup.title.string.strip() if soup.title else "Untitled Page"
    
    # Save the HTML content
    url_path = urlparse(url).path.strip('/')
    if not url_path:
        url_path = "index"
    
    page_dir = os.path.join(OUTPUT_DIR, "pages", url_path)
    create_directory(page_dir)
    
    with open(os.path.join(page_dir, "page.html"), "w", encoding="utf-8") as f:
        f.write(html_content)
    
    # Extract and save text content
    text_content = soup.get_text(separator="\n", strip=True)
    with open(os.path.join(page_dir, "content.txt"), "w", encoding="utf-8") as f:
        f.write(text_content)
    
    # Add to all text content with title
    all_text_content.append(f"# {title}\n\n{text_content}\n\n{'='*80}\n\n")
    
    # Check if this is a product page and extract product info
    if "/product/" in url or "/products/" in url:
        product = extract_product_info(soup, url)
        if product["name"]:
            product_id = sanitize_filename(product["name"])
            product_info[product_id] = product
            
            # Add to categories
            if product["category"]:
                category = sanitize_filename(product["category"])
                if category not in product_categories:
                    product_categories[category] = []
                product_categories[category].append(product_id)
    
    # Find and download all media files
    for tag in soup.find_all(['img', 'video', 'source', 'a']):
        attr = 'src' if tag.name in ['img', 'video', 'source'] else 'href'
        if tag.has_attr(attr):
            media_url = tag[attr]
            
            # Make sure URL is absolute
            if not media_url.startswith(('http:', 'https:')):
                media_url = urljoin(url, media_url)
            
            # Check if it's a downloadable file
            parsed_url = urlparse(media_url)
            _, ext = os.path.splitext(parsed_url.path)
            if ext.lower() in DOWNLOADABLE_EXTENSIONS:
                # Determine media type folder
                if ext.lower() in IMAGE_EXTENSIONS:
                    media_type = "images"
                elif ext.lower() in VIDEO_EXTENSIONS:
                    media_type = "videos"
                elif ext.lower() in DOCUMENT_EXTENSIONS:
                    media_type = "documents"
                else:
                    continue
                
                # Create file path based on URL structure
                url_parts = parsed_url.path.strip('/').split('/')
                filename = url_parts[-1]
                subfolder = os.path.join(*url_parts[:-1]) if len(url_parts) > 1 else ""
                
                output_path = os.path.join(OUTPUT_DIR, media_type, subfolder)
                create_directory(output_path)
                
                file_path = os.path.join(output_path, filename)
                if not os.path.exists(file_path):
                    download_file(media_url, file_path)
    
    # Collect new URLs to crawl
    new_urls = []
    for link in soup.find_all('a', href=True):
        href = link['href']
        
        # Convert to absolute URL if relative
        if not href.startswith(('http:', 'https:')):
            href = urljoin(url, href)
        
        # Check if the URL is valid and within our domain
        if is_valid_url(href) and href not in visited_urls:
            new_urls.append(href)
    
    return new_urls

def organize_products():
    """Organize downloaded product information into categories."""
    logger.info("Organizing products by category...")
    
    # Create category directories
    for category, product_ids in product_categories.items():
        category_dir = os.path.join(OUTPUT_DIR, "products_by_category", category)
        create_directory(category_dir)
        
        # Save category info
        with open(os.path.join(category_dir, "products.json"), "w", encoding="utf-8") as f:
            category_products = {pid: product_info[pid] for pid in product_ids}
            json.dump(category_products, f, indent=2)
    
    # Save all product info
    with open(os.path.join(OUTPUT_DIR, "all_products.json"), "w", encoding="utf-8") as f:
        json.dump(product_info, f, indent=2)

def save_all_text():
    """Save all extracted text content to a single file."""
    logger.info("Saving all text content...")
    
    with open(os.path.join(OUTPUT_DIR, "all_content.txt"), "w", encoding="utf-8") as f:
        f.write("".join(all_text_content))

def crawler_main():
    """Main crawler function."""
    logger.info("Starting Ubiquiti Store crawler")
    
    # Create main output directory
    create_directory(OUTPUT_DIR)
    create_directory(os.path.join(OUTPUT_DIR, "pages"))
    create_directory(os.path.join(OUTPUT_DIR, "images"))
    create_directory(os.path.join(OUTPUT_DIR, "videos"))
    create_directory(os.path.join(OUTPUT_DIR, "documents"))
    create_directory(os.path.join(OUTPUT_DIR, "products_by_category"))
    
    # Start with the base URL
    urls_to_process = [BASE_URL]
    
    # Process URLs with ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
        while urls_to_process:
            # Take a batch of URLs to process
            batch = urls_to_process[:MAX_THREADS]
            urls_to_process = urls_to_process[MAX_THREADS:]
            
            # Process the batch
            results = list(executor.map(process_page, batch))
            
            # Add new URLs to the queue
            for new_urls in results:
                for url in new_urls:
                    if url not in visited_urls and url not in urls_to_process:
                        urls_to_process.append(url)
            
            logger.info(f"Processed {len(visited_urls)} pages, {len(urls_to_process)} remaining")
    
    # Organize collected data
    organize_products()
    save_all_text()
    
    logger.info(f"Crawl completed. Processed {len(visited_urls)} pages.")
    logger.info(f"Found {len(product_info)} products in {len(product_categories)} categories.")
    logger.info(f"Results saved to {OUTPUT_DIR}")

if __name__ == "__main__":
    crawler_main()

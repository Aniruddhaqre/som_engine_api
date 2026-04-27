# app/core/utils.py
from urllib.parse import urlparse

def extract_brand_from_url(url: str) -> str:
    """
    Input: https://www.clubmahindra.com/ or sc-domain:clubmahindra.com
    Output: clubmahindra
    """
    # Handle GSC 'sc-domain:' format
    if url.startswith("sc-domain:"):
        domain = url.replace("sc-domain:", "")
    else:
        # Handle standard URLs
        parsed = urlparse(url)
        domain = parsed.netloc or parsed.path # netloc for https://, path for raw strings
        
    # Remove 'www.' if present
    domain = domain.replace("www.", "")
    
    # Get the main label (e.g., 'clubmahindra' from 'clubmahindra.com')
    brand_label = domain.split('.')[0]
    
    return brand_label.lower()
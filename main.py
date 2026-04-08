import os
import json 
import requests
from dotenv import load_dotenv

def fetch_all_records(object_type, headers, properties = None):
    """
    Fetch all records of a given type from HubSpot using pagination.
    
    Automatically handles pagination by following 'after' tokens until
    all records are retrieved. Implements graceful degradation - preserves
    partial data when errors occur during pagination.
    
    Args:
        object_type (str): The HubSpot object type (e.g., 'contacts', 'companies', 'deals')
        headers (dict): Authentication headers containing Bearer token
    
    Returns:
        list: All records from all pages. May be partial if errors occur during pagination.
              Each record is a dict containing HubSpot object properties.
        
    Raises:
        ValueError: If API credentials are invalid (401 error)
        
    Error Handling:
        - 401 (Invalid credentials): Raises ValueError immediately
        - 429 (Rate limit): Stops pagination, returns partial data
        - Timeout: Stops pagination, returns partial data
        - Network errors: Stops pagination, returns partial data
        - Empty results: Stops pagination, returns empty list
    """
    base_url = f"https://api.hubapi.com/crm/v3/objects/{object_type}"
    all_records = []
    next_token = None
    page_number = 1

    
    while True:
        if next_token:
            url = f"{base_url}?after={next_token}"
        else:
            url = base_url
        
        try:
            property_string = ",".join(properties) if properties else None
            params = {"properties": property_string}

            # Make request with timeout
            response = requests.get(url, headers=headers, params=params, timeout=10)


            
            # Critical error - stop entire program (not just this loop)
            # Without valid credentials, no data fetching is possible
            if response.status_code == 401:
                raise ValueError("Invalid API credentials - check your API key")
            
            # Check for rate limit (429)
            if response.status_code == 429:
                print(f"⚠️  Rate limited on {object_type}. Stopping pagination.")
                break
            
            # Check for other bad status codes
            if response.status_code != 200:
                print(f"❌ API error {response.status_code} for {object_type}")
                break
            
            # Parse JSON
            data = response.json()

        
            
        except requests.exceptions.Timeout:
            print(f"⏱️  Timeout on {object_type} page {page_number}")
            break
            
        except requests.exceptions.RequestException as e:
            print(f"🌐 Network error fetching {object_type}: {e}")
            break
            
        except ValueError as e:
            print(f"📄 JSON parsing error for {object_type}: {e}")
            break
        
        # Safe dictionary access - returns [] if 'results' key missing
        # Prevents KeyError if HubSpot changes API response format
        results = data.get("results", [])

    
        if not results:
            print(f"⚠️  No results found for {object_type} page {page_number}")
            break
        
        # Add to collection
        all_records.extend(results)
        
        print(f"Fetching {object_type} - Page {page_number}: Got {len(results)} records. Total: {len(all_records)}")
        
        # Check for next page (safe access)
        # Check for pagination token - HubSpot includes 'after' only when more pages exist
        # If present: continue to next page. If missing: we've fetched all records
        paging = data.get("paging", {})
        next_info = paging.get("next", {})
        
        if next_info and "after" in next_info:
            next_token = next_info["after"]
            page_number += 1
        else:
            break
    
    return all_records


def save_to_json(data, filename):
    """
    Save data to JSON file with error handling.
    
    Args:
        data: The data to save (list or dict, must be JSON-serializable)
        filename (str): Name of the file to create
    
    Returns:
        None: Prints success message on completion, error message on failure
        
    Error Handling:
        - OSError: Disk full or permission denied - prints error, returns without saving
        - TypeError: Data contains non-JSON types - prints error, returns without saving
        - Success message only prints if no errors occurred
    """
    try:
        with open(filename, 'w') as file:
            json.dump(data, file, indent=2)
        
    except OSError as e:
        print(f"💾 Failed to save {filename}: {e}")
        print("Check disk space and file permissions")
        return
        
    except TypeError as e:
        print(f"🔢 Data serialization error: {e}")
        print("Data contains non-JSON-serializable types")
        return
    
    # Only prints if no errors occurred
    print(f"✅ Saved {len(data)} records to {filename}")


def main():
    """
    Main function to orchestrate the HubSpot data fetch.
    """
    try:
        # Load credentials
        load_dotenv()
        api_key = os.getenv("HUBSPOT_API_KEY")
        
        if not api_key:
            raise ValueError("Missing HUBSPOT_API_KEY in .env file")
        
        # Build headers
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        # Fetch contacts
        print("\n🔄 Fetching all contacts...")
        contacts = fetch_all_records("contacts", headers)
        if contacts:
            save_to_json(contacts, "all_contacts.json")
        else:
            print("⚠️  No contacts fetched")
        
        # Fetch companies
        print("\n🔄 Fetching all companies...")
        companies = fetch_all_records("companies", headers)
        if companies:
            save_to_json(companies, "all_companies.json")
        else:
            print("⚠️  No companies fetched")
        
        # Fetch deals
        print("\n🔄 Fetching all deals...")
        deals = fetch_all_records("deals", headers)
        if deals:
            save_to_json(deals, "all_deals.json")
        else:
            print("⚠️  No deals fetched")
        
        print("\n✅ All done!")
        
    except Exception as e:
        print(f"\n❌ Unexpected error occurred: {e}")
        print("Check your configuration and try again")


if __name__ == "__main__":
    main()




print("Importing scholarly...")
try:
    from scholarly import scholarly
    print("Scholarly imported.")
    print("Searching for 'machine learning'...")
    search_query = scholarly.search_pubs("machine learning")
    print("Search query created.")
    pub = next(search_query)
    print(f"Found publication: {pub.get('bib', {}).get('title')}")
except Exception as e:
    print(f"Error: {e}")

import httpx
import json
import asyncio
from datetime import datetime
from config.companies import BIOINFORMATICS_COMPANIES

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def matches_bioinfo_keywords(text):
    """Checks if a job title or description matches target bioinformatics keywords."""
    if not text:
        return False
    text_lower = text.lower()
    for kw in BIOINFORMATICS_COMPANIES["generic_keywords"]:
        if kw in text_lower:
            return True
    return False

async def fetch_remoteok_jobs():
    """Fetches jobs from RemoteOK API and filters for bioinformatics/genomics."""
    url = "https://remoteok.com/api"
    jobs = []
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, headers=HEADERS)
            if response.status_code == 200:
                raw_jobs = response.json()
                # RemoteOK returns metadata as first element sometimes, skip if not dict containing job info
                for item in raw_jobs:
                    if not isinstance(item, dict) or 'id' not in item:
                        continue
                    
                    title = item.get('position', '')
                    description = item.get('description', '')
                    
                    if matches_bioinfo_keywords(title) or matches_bioinfo_keywords(description):
                        # Convert tags to skills required list
                        tags = item.get('tags', [])
                        jobs.append({
                            'title': title,
                            'company': item.get('company', 'RemoteOK Job'),
                            'location': item.get('location', 'Remote'),
                            'description': description,
                            'url': item.get('url'),
                            'source': 'remoteok',
                            'posted_date': item.get('date'),
                            'salary_range': f"${item.get('salary_min', '')} - ${item.get('salary_max', '')}" if item.get('salary_min') else None,
                            'skills_required': tags,
                            'status': 'new'
                        })
    except Exception as e:
        print(f"Error fetching from RemoteOK: {e}")
        
    return jobs

async def fetch_greenhouse_jobs(company_name, company_slug):
    """Fetches jobs for a company from Greenhouse Boards API."""
    url = f"https://boards-api.greenhouse.io/v1/boards/{company_slug}/jobs"
    jobs = []
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, headers=HEADERS)
            if response.status_code == 200:
                data = response.json()
                raw_jobs = data.get('jobs', [])
                for item in raw_jobs:
                    title = item.get('title', '')
                    # Some greenhouse jobs only return full details on a secondary API, let's fetch title first
                    if matches_bioinfo_keywords(title):
                        # Build full job details
                        jobs.append({
                            'title': title,
                            'company': company_name,
                            'location': item.get('location', {}).get('name', 'Remote/Onsite'),
                            'description': f"Job ID: {item.get('id')}. Open position at {company_name}.",
                            'url': item.get('absolute_url'),
                            'source': 'greenhouse',
                            'posted_date': item.get('updated_at'),
                            'salary_range': None,
                            'skills_required': [],
                            'status': 'new'
                        })
    except Exception as e:
        print(f"Error fetching Greenhouse jobs for {company_name}: {e}")
        
    return jobs

async def fetch_lever_jobs(company_name, company_slug):
    """Fetches jobs for a company from Lever Postings API."""
    url = f"https://api.lever.co/v0/postings/{company_slug}?mode=json"
    jobs = []
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, headers=HEADERS)
            if response.status_code == 200:
                raw_jobs = response.json()
                for item in raw_jobs:
                    title = item.get('text', '')
                    description = item.get('descriptionPlain', '') + "\n" + item.get('additionalPlain', '')
                    
                    if matches_bioinfo_keywords(title) or matches_bioinfo_keywords(description):
                        # Parse lists of requirements as skills
                        lists = item.get('lists', [])
                        skills = []
                        for lst in lists:
                            if 'requirements' in lst.get('text', '').lower() or 'skills' in lst.get('text', '').lower():
                                skills.extend([bullet.get('text') for bullet in lst.get('content', [])])
                        
                        jobs.append({
                            'title': title,
                            'company': company_name,
                            'location': item.get('categories', {}).get('location', 'Remote/Onsite'),
                            'description': description,
                            'url': item.get('hostedUrl'),
                            'source': 'lever',
                            'posted_date': datetime.fromtimestamp(item.get('createdAt')/1000.0).strftime('%Y-%m-%d') if item.get('createdAt') else None,
                            'salary_range': None,
                            'skills_required': skills[:10], # Limit to top 10
                            'status': 'new'
                        })
    except Exception as e:
        print(f"Error fetching Lever jobs for {company_name}: {e}")
        
    return jobs

async def run_aggregated_search():
    """Runs a full search across all API sources and returns deduplicated jobs."""
    tasks = []
    
    # 1. RemoteOK
    tasks.append(fetch_remoteok_jobs())
    
    # 2. Greenhouse watchlist
    for company in BIOINFORMATICS_COMPANIES["greenhouse"]:
        tasks.append(fetch_greenhouse_jobs(company["name"], company["slug"]))
        
    # 3. Lever watchlist
    for company in BIOINFORMATICS_COMPANIES["lever"]:
        tasks.append(fetch_lever_jobs(company["name"], company["slug"]))
        
    results = await asyncio.gather(*tasks)
    
    # Flatten and deduplicate
    all_jobs = []
    seen_urls = set()
    
    for job_list in results:
        for job in job_list:
            if job['url'] not in seen_urls:
                seen_urls.add(job['url'])
                all_jobs.append(job)
                
    return all_jobs

def search_jobs_sync():
    """Synchronous wrapper to run async aggregator search."""
    return asyncio.run(run_aggregated_search())

if __name__ == "__main__":
    print("Running test search...")
    found_jobs = search_jobs_sync()
    print(f"Found {len(found_jobs)} matching bioinformatics jobs.")
    for j in found_jobs[:3]:
        print(f"- {j['title']} at {j['company']} ({j['source']})")

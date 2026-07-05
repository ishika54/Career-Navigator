import os, asyncio, httpx
from dotenv import load_dotenv
load_dotenv()
key = os.getenv('RAPIDAPI_KEY', '')
host = os.getenv('RAPIDAPI_HOST', 'jsearch.p.rapidapi.com')
path = os.getenv('RAPIDAPI_SEARCH_PATH', '/search-v5')
if not path.startswith('/'):
    path = '/' + path

# Test free job APIs on RapidAPI that don't need separate subscription
APIS = [
    # (host, url, params)
    (host,
     f'https://{host}{path}',
     {'query': 'bioinformatics India', 'page': '1', 'num_pages': '1'}),
    
    ('indeed12.p.rapidapi.com',
     'https://indeed12.p.rapidapi.com/jobs/search',
     {'query': 'bioinformatics', 'location': 'India', 'locality': 'in'}),
    
    ('linkedin-job-search-api.p.rapidapi.com',
     'https://linkedin-job-search-api.p.rapidapi.com/active-jb-7d',
     {'limit': '10', 'offset': '0', 'title_filter': 'bioinformatics', 'location_filter': 'India'}),
    
    ('job-search7.p.rapidapi.com',
     'https://job-search7.p.rapidapi.com/',
     {'query': 'bioinformatics', 'location': 'India'}),
    
    ('google-jobs-scraper.p.rapidapi.com',
     'https://google-jobs-scraper.p.rapidapi.com/',
     {'q': 'bioinformatics India', 'hl': 'en', 'gl': 'in'}),
]

async def test():
    async with httpx.AsyncClient(timeout=httpx.Timeout(15.0)) as client:
        for host, url, params in APIS:
            headers = {'X-RapidAPI-Key': key, 'X-RapidAPI-Host': host}
            try:
                resp = await client.get(url, params=params, headers=headers)
                body = {}
                try: body = resp.json()
                except: pass
                msg = str(body)[:120] if body else ''
                print(f'{host} -> {resp.status_code} | {msg}')
                if resp.status_code in (401, 403):
                    print('  Check that your RapidAPI account is subscribed to this provider.')
                elif resp.status_code == 404:
                    print('  Check RAPIDAPI_HOST and RAPIDAPI_SEARCH_PATH in .env.')
            except Exception as e:
                print(f'{host} -> ERROR: {e}')

asyncio.run(test())

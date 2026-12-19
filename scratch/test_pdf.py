import urllib.request, urllib.parse, http.cookiejar, re, json

cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
html = opener.open('http://127.0.0.1:5000/auth/login').read().decode()
token = re.search(r'name="csrf_token"\s+value="([^"]+)"', html).group(1)
opener.open('http://127.0.0.1:5000/auth/login', urllib.parse.urlencode({'identity': 'eng_tester', 'password': 'SecurePass123!', 'csrf_token': token}).encode())
hist = json.loads(opener.open('http://127.0.0.1:5000/api/review/history').read().decode())['history']
print('Sessions in history:', [h['id'] for h in hist])
sess_id = hist[0]['id']
try:
    resp = opener.open(f'http://127.0.0.1:5000/api/report/{sess_id}/pdf')
    print('PDF status:', resp.status, 'Content-type:', resp.headers.get('Content-Type'))
    content = resp.read()
    print('PDF bytes read:', len(content), 'Header:', content[:10])
except Exception as e:
    print('PDF request error:', e)
    if hasattr(e, 'read'):
        print('Error body:', e.read().decode())

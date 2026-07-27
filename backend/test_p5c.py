"""驗證：新增週報 + 上傳附件 一併流程"""
from unittest.mock import patch
import httpx
from fastapi.testclient import TestClient
from app.main import app
from app.fts import init_fts
init_fts()
client = TestClient(app)

FAKE_USER = {'sub':'x','preferred_username':'001165','name':'范淑華','email':'x@x','groups':[]}
class MC:
    def __init__(self, *a, **kw): pass
    async def __aenter__(self): return self
    async def __aexit__(self, *a): return None
    async def get(self, url, **kw):
        r = httpx.Response(200, json=FAKE_USER); r.request = httpx.Request('GET', url); return r
    async def post(self, url, **kw):
        r = httpx.Response(200, json={'access_token':'t','refresh_token':'r','expires_in':1800,'token_type':'Bearer'})
        r.request = httpx.Request('POST', url); return r

headers = {'Authorization': 'Bearer test'}

with patch('httpx.AsyncClient', MC):
    # 前端流程模擬：
    # 1) 建立週報 (empty attachments)
    r = client.post('/api/admin/reports', json={
        'system_id':1, 'week_no':5, 'meeting_name':'含附件的新週報',
        'meeting_date':'2026-07-28T10:00:00', 'summary':'新增+上傳',
        'content_markdown':'# 內容', 'status':'draft', 'tag_ids':[]
    }, headers=headers)
    print('建立週報:', r.status_code)
    rid = r.json()['id']

    # 2) 用回傳的 id 上傳暫存檔案
    files = [
        ('files', ('報告.pdf', b'%PDF-1.4 mock', 'application/pdf')),
        ('files', ('圖.png', b'PNGDATA', 'image/png')),
    ]
    r = client.post(f'/api/admin/reports/{rid}/attachments', files=files, headers=headers)
    print('上傳暫存 2 檔:', r.status_code)
    for a in r.json():
        print(f'  {a["file_name"]} -> {a["url"]}')

    # 3) 驗證編輯模式取到附件
    r = client.get(f'/api/admin/reports/{rid}', headers=headers)
    print(f'重載週報附件: {len(r.json()["attachments"])} 個')

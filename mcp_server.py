import os, json, urllib.request
from mcp.server.fastmcp import FastMCP
mcp=FastMCP('MediaExtract'); BASE=os.environ.get('MEDIA_URL','http://127.0.0.1:8000').rstrip('/')
def call(path,data=None):
 headers={'Content-Type':'application/json'}
 if os.environ.get('MEDIA_TOKEN'): headers['Authorization']='Bearer '+os.environ['MEDIA_TOKEN']
 with urllib.request.urlopen(urllib.request.Request(BASE+path,data=json.dumps(data).encode() if data is not None else None,headers=headers),timeout=30) as r: return json.load(r)
@mcp.tool()
def extract_batch(urls:list[str],authorized:bool,mode:str='video',quality:str='720')->dict:
 """Queue up to 50 authorized media links. Returns job ID; poll media_status."""
 return call('/api/jobs',dict(urls=urls,authorized=authorized,mode=mode,quality=quality))
@mcp.tool()
def media_status(job_id:str)->dict:
 """Check batch progress and get individual and ZIP download URLs."""
 result=call('/api/jobs/'+job_id)
 for item in result['items']:
  for f in item.get('files',[]): f['url']=BASE+f['path']
 if 'zip' in result: result['zip_url']=BASE+result['zip']
 return result
@mcp.tool()
def save_batch(job_id:str)->str:
 """Save completed ZIP to the local MCP server's output folder."""
 from pathlib import Path
 result=media_status(job_id)
 if result['status']!='complete': return 'Not ready'
 dest=Path(os.environ.get('MEDIA_OUTPUT','saved')).resolve(); dest.mkdir(parents=True,exist_ok=True)
 path=dest/(result['id']+'.zip'); headers={}
 if os.environ.get('MEDIA_TOKEN'): headers['Authorization']='Bearer '+os.environ['MEDIA_TOKEN']
 import shutil
 with urllib.request.urlopen(urllib.request.Request(result['zip_url'],headers=headers),timeout=120) as r, path.open('wb') as f: shutil.copyfileobj(r,f)
 return str(path)
if __name__=='__main__': mcp.run()

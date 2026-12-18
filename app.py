import os, uuid, threading, zipfile, time, shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlparse
from flask import Flask, request, send_file, jsonify
import yt_dlp
app=Flask(__name__); app.config['MAX_CONTENT_LENGTH']=65536
ROOT=Path(os.environ.get('MEDIA_DIR','downloads')).resolve(); ROOT.mkdir(exist_ok=True)
HOSTS={'youtube.com','youtu.be','twitter.com','x.com','pinterest.com','pin.it'}
JOBS={}; LOCK=threading.Lock(); POOL=ThreadPoolExecutor(max_workers=2)
TOKEN=os.environ.get('MEDIA_TOKEN','')
def allowed(url):
 try:
  p=urlparse(url); h=p.hostname or ''; return p.scheme=='https' and not p.username and not p.password and p.port in (None,443) and any(h==x or h.endswith('.'+x) for x in HOSTS)
 except ValueError: return False
@app.before_request
def auth():
 if TOKEN and request.headers.get('Authorization')!='Bearer '+TOKEN: return {'error':'Authentication required'},401
@app.get('/')
def index(): return send_file('index.html')
def run(jid,urls,mode,quality):
 job=JOBS[jid]; root=ROOT/jid
 try:
  for i,url in enumerate(urls):
   item=job['items'][i]; item['status']='running'; folder=root/str(i); folder.mkdir()
   try:
    limit='' if quality=='best' else '[height<='+quality+']'
    opts={'outtmpl':str(folder/'%(id)s.%(ext)s'),'noplaylist':True,'socket_timeout':25,'retries':2,'max_filesize':200*1024*1024,'quiet':True,'restrictfilenames':True,'format':'bestaudio/best' if mode=='audio' else 'bestvideo'+limit+'+bestaudio/best'+limit,'merge_output_format':'mp4'}
    if mode=='audio': opts['postprocessors']=[{'key':'FFmpegExtractAudio','preferredcodec':'mp3','preferredquality':'192'}]
    else: opts['postprocessors']=[{'key':'FFmpegVideoConvertor','preferedformat':'mp4'}]
    with yt_dlp.YoutubeDL(opts) as y: y.download([url])
    files=[p for p in folder.iterdir() if p.is_file() and p.suffix==('.mp3' if mode=='audio' else '.mp4')]
    if not files: raise ValueError('No completed media')
    item['files']=[{'name':p.name,'path':f'/api/jobs/{jid}/files/{i}/{p.name}'} for p in files]; item['status']='ready'
   except Exception as e: item.update(status='failed',error=str(e)[:500])
  with zipfile.ZipFile(root/'batch.zip','w',zipfile.ZIP_STORED) as z:
   for i,item in enumerate(job['items']):
    for f in item.get('files',[]): z.write(root/str(i)/f['name'],f'{i+1}/{f["name"]}')
  job.update(status='complete',zip=f'/api/jobs/{jid}/zip')
 except Exception: job['status']='failed'
@app.post('/api/jobs')
def submit():
 d=request.get_json(silent=True) or {}; urls=d.get('urls'); mode=d.get('mode','video'); quality=d.get('quality','720')
 if not isinstance(urls,list) or not 1<=len(urls)<=50 or not all(isinstance(u,str) and allowed(u) for u in urls) or mode not in ('video','audio') or quality not in ('360','720','1080','best') or d.get('authorized') is not True: return {'error':'Supply 1–50 supported HTTPS URLs and confirm permission.'},400
 urls=list(dict.fromkeys(urls)); jid=uuid.uuid4().hex
 with LOCK:
  if sum(j['status']=='running' for j in JOBS.values())>=8: return {'error':'Queue full'},429
  (ROOT/jid).mkdir(); JOBS[jid]={'id':jid,'status':'running','items':[{'url':u,'status':'queued'} for u in urls]}
 POOL.submit(run,jid,urls,mode,quality); return {'id':jid,'status_path':f'/api/jobs/{jid}'},202
@app.get('/api/jobs/<jid>')
def status(jid): return jsonify(JOBS[jid]) if jid in JOBS else ({'error':'Unknown job'},404)
@app.get('/api/jobs/<jid>/files/<int:i>/<name>')
def file(jid,i,name):
 if jid not in JOBS or not 0<=i<len(JOBS[jid]['items']) or name not in [f['name'] for f in JOBS[jid]['items'][i].get('files',[])]: return {'error':'Not found'},404
 return send_file(ROOT/jid/str(i)/name,as_attachment=True)
@app.get('/api/jobs/<jid>/zip')
def bundle(jid):
 if jid not in JOBS or JOBS[jid]['status']!='complete': return {'error':'Not ready'},404
 return send_file(ROOT/jid/'batch.zip',as_attachment=True)
if __name__=='__main__': app.run(host='127.0.0.1',port=8000,threaded=True)

"""COU-2 independent disposable-data probes; run from repository root."""
import contextlib, hashlib, json, os, shutil, sqlite3, tempfile
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.app.main import create_app
from backend.app.jobs import Store
from backend.app.sessions import get_session
from backend.app.storage import video_path
from tests.test_product import ProductTests

def main():
    result = {}
    case = ProductTests('test_upload_job_worker_review_reload_and_range')
    case.setUp()
    try:
        job = case.job()
        case.worker().tick()
        ident = job['id']
        url = '/sessions/'+ident
        app = create_app(case.data)
        with TestClient(app, raise_server_exceptions=False) as client:
            with patch.dict(os.environ, {'COURTVISION_ACCESS_TOKEN':'qa-disposable-token', 'COURTVISION_ENABLE_MODAL':'0'}):
                paths = [('GET','/jobs'),('GET','/jobs/'+ident),('GET','/sessions'),('GET',url),('GET',url+'/media'),('POST','/videos'),('POST','/jobs'),('POST','/jobs/'+ident+'/retry'),('PATCH',url+'/review')]
                result['unauthenticated'] = {m+' '+p:client.request(m,p).status_code for m,p in paths}
                assert set(result['unauthenticated'].values()) == {401}
                headers={'Authorization':'Bearer qa-disposable-token'}
                response=client.get(url+'/media',headers={**headers,'Range':'bytes=0-31'})
                assert response.status_code==206 and response.content==case.video.read_bytes()[:32]
                result['authenticated_range']=response.status_code
                response=client.post('/jobs',headers=headers,json={'video_id':job['video_id'],'runner':'modal','idempotency_key':'disabled'})
                assert response.status_code==422
                result['modal_disabled']=response.status_code
                headers_bad={'Authorization':b'Bearer \xff'}
                result['non_ascii_authorization']=client.get('/sessions',headers=headers_bad).status_code
                result['health_without_auth']=client.get('/health').status_code
            body={'expected_revision':0,'events':[{'id':'huge','contact_seconds':10**400,'outcome':'made'}],'complete':True}
            result['huge_timestamp']=client.patch(url+'/review',json=body).status_code
            assert client.get(url).json()['revision']==0
            body['events']=[{'id':'bad','contact_seconds':.5,'outcome':[]}]
            result['invalid_outcome']=client.patch(url+'/review',json=body).status_code
            assert result['invalid_outcome']==422
            media=video_path(case.data,job['video_id'])
            media_bytes=media.read_bytes()
            media.unlink()
            result['missing_media']=client.get(url+'/media').status_code
            media.write_bytes(media_bytes)
            body['events']=[{'id':'qa-manual','contact_seconds':.5,'outcome':'made'}]
            saved=client.patch(url+'/review',json=body)
            assert saved.status_code==200 and saved.json()['revision']==1
        # All fixture clients are synchronous; no API/worker processes run.
        case.client.close()
        before={str(p.relative_to(case.data)):hashlib.sha256(p.read_bytes()).hexdigest() for p in case.data.rglob('*') if p.is_file()}
        with tempfile.TemporaryDirectory(prefix='courtvision-qa-recovery-') as temp:
            backup=Path(temp)/'backup'; restored=Path(temp)/'restored'
            shutil.copytree(case.data,backup); shutil.copytree(backup,restored)
            try:
                shutil.copytree(case.data,backup)
                raise AssertionError('existing destination accepted')
            except FileExistsError:
                pass
            copied={str(p.relative_to(restored)):hashlib.sha256(p.read_bytes()).hexdigest() for p in restored.rglob('*') if p.is_file()}
            assert copied==before
            with contextlib.closing(sqlite3.connect(restored/'courtvision.sqlite3')) as db:
                assert db.execute('PRAGMA integrity_check').fetchall()==[('ok',)]
                assert db.execute('PRAGMA foreign_key_check').fetchall()==[]
            with TestClient(create_app(restored)) as restored_client:
                after=restored_client.get(url).json()
                assert after==saved.json()
                range_response=restored_client.get(url+'/media',headers={'Range':'bytes=0-31'})
                assert range_response.status_code==206 and range_response.content==media_bytes[:32]
                body['expected_revision']=1
                body['events'][0]['outcome']='missed'
                assert restored_client.patch(url+'/review',json=body).json()['revision']==2
            with TestClient(create_app(restored)) as reopened:
                assert reopened.get(url).json()['revision']==2
            assert get_session(Store(case.data),ident)['revision']==1
            result['recovery']={'fixture':'fresh synthetic scripted-detector completed session','full_copy_hashes_match':True,'file_count':len(before),'original_revision':1,'restored_saved_reopened_revision':2,'media_range':206,'existing_backup_refused':True,'integrity':'ok','foreign_keys':'ok','limitation':'quiescent local disposable copy, no native playback or off-device recovery'}
    finally:
        case.doCleanups()
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    main()

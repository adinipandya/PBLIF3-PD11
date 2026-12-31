"""Build and exercise the clean Hybrid deployment against disposable MySQL 8.4."""
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import time
from contextlib import ExitStack
from tempfile import TemporaryDirectory

PROJECT = Path(__file__).resolve().parents[2]
ROOT = PROJECT.parent / 'NutriRec-AI-Railway-Hybrid'


def prepare_context(destination):
    """Stage checkout code with only the private runtime inputs from the deployment bundle."""
    backend = Path('nutrirec-ai-backend')
    dockerfile = backend / 'Dockerfile.hybrid'
    files = [dockerfile]
    for line in (PROJECT / dockerfile).read_text().splitlines():
        if not line.startswith('COPY '):
            continue
        source = Path(line.split()[1])
        if source in (backend / 'app', backend / 'alembic'):
            files.extend(p.relative_to(PROJECT) for p in (PROJECT / source).rglob('*')
                         if p.suffix in {'.py', '.mako'} and 'backup' not in p.name and p.is_file())
        elif source == Path('deployment/hybrid/model_bundle'):
            config = json.loads((PROJECT / backend / 'config/phase7/model_integration.json').read_text())
            files.append(source / 'model_manifest.json')
            files.extend(source / name for name in config['candidate']['runtime_artifact_sha256'])
        else:
            files.append(source)
    for path in files:
        private = path.parts[0] == 'deployment' or path == backend / 'docs/NutriRec_Audit_52.csv'
        base = ROOT if private else PROJECT
        if path.is_absolute() or '..' in path.parts or (base / path).resolve() != base / path:
            raise ValueError(f'Unsafe build input: {path}')
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(base / path, target)
        # Docker preserves modes. UID 10001 must read inputs even under umask 077.
        target.chmod(0o644)
    for directory in destination.rglob('*'):
        if directory.is_dir():
            directory.chmod(0o755)


def docker(*args, env=None):
    return subprocess.check_output(['docker', *args], text=True, cwd=ROOT, env=env).strip()


def cleanup(*args):
    result = subprocess.run(['docker', *args], stdout=subprocess.DEVNULL)
    if result.returncode:
        raise RuntimeError('Periksa resource QA: ' + args[-1])


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def wait_for(container, *command):
    for _ in range(120):
        if subprocess.run(['docker', 'exec', container, *command], stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL, timeout=10).returncode == 0:
            return
        if docker('inspect', '--format', '{{.State.Running}}', container) != 'true':
            raise RuntimeError('Container berhenti sebelum siap: ' + container)
        time.sleep(1)
    raise RuntimeError('Timeout: ' + container)


PROBE = '''
import json, os, urllib.request, urllib.error
from app.db.session import engine
from sqlalchemy import text
from collections import Counter
from math import isclose
with engine.connect() as c:
    assert c.scalar(text('SELECT DATABASE()')) == os.environ['QA_SCHEMA']
    assert c.scalar(text('SELECT version_num FROM alembic_version')) == '0008'
    assert c.scalar(text('SELECT COUNT(*) FROM alergen')) == 11
    rows = c.execute(text('SELECT * FROM kandungan_alergen ORDER BY id_makanan,id_alergen')).all()
    assert len(rows) == 52 and len({(r.id_makanan,r.id_alergen) for r in rows}) == 52
    print(json.dumps([tuple(r) for r in rows], default=str))
if os.environ['QA_STAGE'] == 'initial':
    raise SystemExit
assert Counter(r.status_sumber for r in rows) == {'Tag eksplisit':20,'Nama atau uraian':13,'Belum pasti':19}
assert all(r.status_verifikasi == 'Belum diverifikasi' for r in rows)
def call(path, payload=None, expected=200, auth=True):
    headers = {'Content-Type':'application/json'}
    if auth: headers['X-API-Key'] = os.environ['API_ACCESS_TOKEN']
    req = urllib.request.Request('http://127.0.0.1:8000'+path, json.dumps(payload).encode() if payload is not None else None,headers)
    try: response = urllib.request.urlopen(req,timeout=20)
    except urllib.error.HTTPError as exc: response = exc
    assert response.status == expected, (path,response.status)
    data = response.read()
    assert os.environ['API_ACCESS_TOKEN'].encode() not in data
    return json.loads(data)
call('/health',auth=False)
assert call('/ready',auth=False)['database'] == 'connected'
call('/api/v1/foods',expected=401,auth=False)
call('/api/v1/reference-data'); call('/api/v1/foods/10'); call('/api/v1/foods/statistics')
foods = call('/api/v1/foods')['items']
assert len(foods)==20 and sum(bool(a['status_sumber']) for f in foods for a in f['alergen'])==52
body = dict(target_kalori_id=2,prioritas_id=1,status_alergi=False,alergen_ids=[])
url = '/api/v1/recommendations/'
assert len(call(url+'content-based',body)['kandidat'])==3
call(url+'hybrid',{},422)
for ids in [[1],[1,2]]:
    for method in ['content-based','hybrid']:
        assert not call(url+method,dict(body,status_alergi=True,alergen_ids=ids))['kandidat']
for _ in range(5):
    d = call(url+'hybrid',body)
    assert d['alpha']==0.5 and d['metode_digunakan']=='hybrid' and d['fallback_digunakan'] is False
    assert 'Random Forest' in d['versi_model'] and '002' in d['versi_model']
    assert [(x['id_makanan'],round(x['skor_hybrid'],2)) for x in d['kandidat']]==[(10,92.99),(9,83.61),(7,80.46)]
    assert all(isclose(x['skor_hybrid'],(x['skor_ml']+x['skor_content_based'])/2) for x in d['kandidat'])
    scores = [x[k] for x in d['kandidat'] for k in ('skor_content_based','skor_ml','skor_hybrid')]
    if _ == 0: baseline = scores
    assert all(isclose(x,y,rel_tol=0,abs_tol=1e-8) for x,y in zip(scores,baseline))
if os.environ['QA_STAGE'] == 'restart':
    from app.core.config import get_settings
    from app.schemas.personalisasi import PermintaanPersonalisasi
    from app.services.hybrid_service import rekomendasi_hybrid
    from app.db.session import SessionLocal
    settings = get_settings()
    settings.HYBRID_CBF_FALLBACK = True
    settings.HYBRID_MODEL_CANDIDATE_DIR = '/qa-missing-model'
    with SessionLocal() as db:
        result = rekomendasi_hybrid(db, PermintaanPersonalisasi(**body))
        assert result['fallback_digunakan'] and result['metode_digunakan']=='content_based_fallback'
        assert len(result['kandidat'])==3 and all(x['skor_ml'] is None for x in result['kandidat'])
        assert not rekomendasi_hybrid(db, PermintaanPersonalisasi(**dict(body,status_alergi=True,alergen_ids=[1])))['kandidat']
'''


def main():
    require((ROOT / 'deployment/catalog/Dataset_makanan.xlsx').is_file(), 'Root deployment salah')
    try:
        docker('info', '--format', '{{.ServerVersion}}')
    except (FileNotFoundError, subprocess.CalledProcessError):
        raise SystemExit('BLOCKED: periksa Docker CLI, daemon dan konteks lokal.') from None
    endpoint = os.getenv('DOCKER_HOST') or docker('context', 'inspect', '--format', '{{.Endpoints.docker.Host}}')
    require(endpoint.startswith('unix://') and not os.getenv('DOCKER_CONTEXT'),
            'Gunakan konteks Docker lokal melalui socket Unix tanpa override DOCKER_CONTEXT')
    name = 'nrqa' + secrets.token_hex(6)
    schema = 'demo_' + name
    tag = 'nutrirec-hybrid:qa'
    if docker('image', 'ls', '-q', tag):
        tag += '-' + name
    db, api = name + '-mysql', name + '-api'
    password = secrets.token_hex(24)
    token = secrets.token_hex(32)
    db_env = dict(MYSQL_DATABASE=schema, MYSQL_USER=name, MYSQL_PASSWORD=password,
                  MYSQL_ROOT_PASSWORD=secrets.token_hex(32))
    api_env = dict(APP_ENV='demo', DEBUG='false', DEMO_MODE='true', PORT='8000',
                   API_ACCESS_TOKEN=token, QA_SCHEMA=schema, ALLOWED_ORIGINS='http://127.0.0.1:8011',
                   DATASET_VERSION='food-v2-demo-PD11-R2',
                   DATABASE_URL=f'mysql://{name}:{password}@{db}:3306/{schema}')
    with ExitStack() as resources:
        with TemporaryDirectory(prefix='nutrirec-hybrid-') as context:
            prepare_context(Path(context))
            subprocess.run(['docker', 'build', '--platform', 'linux/amd64', '-f', 'nutrirec-ai-backend/Dockerfile.hybrid', '-t', tag, '.'],
                           cwd=context, check=True)
        resources.callback(cleanup, 'image', 'rm', tag)
        interactive = os.getenv('QA_INTERACTIVE') == '1'
        network = docker('network', 'create', *([] if interactive else ['--internal']), name)
        resources.callback(cleanup, 'network', 'rm', network)
        volume = docker('volume', 'create', name)
        resources.callback(cleanup, 'volume', 'rm', volume)

        def start(container, image, values, *args):
            flags = [arg for key in values for arg in ('-e', key)]
            cid = docker('run', '-d', '--network', name, '--name', container, *flags, *args, image,
                         env={**os.environ, **values})
            resources.callback(cleanup, 'rm', '-fv', cid)

        digest = os.getenv('QA_MYSQL_DIGEST')
        if digest:
            require(re.fullmatch(r'sha256:[0-9a-f]{64}', digest), 'Digest MySQL tidak valid')
            mysql = 'mysql@' + digest
            require(docker('image', 'inspect', '--platform', 'linux/amd64', mysql, '--format', '{{.Architecture}}') == 'amd64',
                    'Tarik image MySQL target linux/amd64 dahulu')
            platform = ['--platform', 'linux/amd64']
        else:
            mysql = 'mysql:8.4'
            platform = []
            if not docker('image', 'ls', '-q', mysql):
                docker('pull', mysql)
                resources.callback(cleanup, 'image', 'rm', mysql)
        start(db, mysql, db_env, *platform, '-v', volume + ':/var/lib/mysql')
        wait_for(db, 'mysqladmin', 'ping', '-h', '127.0.0.1', '--silent')
        require(docker('image', 'inspect', tag, '--format', '{{.Os}}/{{.Architecture}}') == 'linux/amd64',
                'Arsitektur image API tidak sesuai')
        if digest:
            # Jalur upgrade terpisah dari startup basis kosong MySQL 8.4.
            flags = [arg for key in api_env for arg in ('-e', key)]
            docker('run', '--rm', '--network', name, '--platform', 'linux/amd64', *flags, tag,
                   'python', '-c',
                   "import os; from app.db.session import engine; from alembic import command, config; "
                   "c = engine.connect(); assert c.exec_driver_sql('SELECT DATABASE()').scalar() == os.environ['QA_SCHEMA']; "
                   "c.rollback(); cfg = config.Config('alembic.ini'); cfg.attributes['connection'] = c; "
                   "command.upgrade(cfg, '0007'); assert c.exec_driver_sql('SELECT version_num FROM alembic_version').scalar() == '0007'; c.close()",
                   env={**os.environ, **api_env})
        ports = ['-p', '127.0.0.1::8000'] if interactive else []
        start(api, tag, api_env, '--platform', 'linux/amd64', *ports)

        def probe(stage):
            wait_for(api, 'python', '-c', "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/ready',timeout=3)")
            return docker('exec', '-e', 'QA_STAGE=' + stage, api, 'python', '-c', PROBE)

        def audit(flag, updates, unchanged):
            data = json.loads(docker('exec', api, 'python', 'scripts/import_source_audit.py', flag))
            require(not data['errors'] and data['pairs'] == data['db_pairs'] == 52 and
                    (data['updates'], data['unchanged']) == (updates, unchanged) and
                    data['support_counts'] == {'Tag eksplisit': 20, 'Nama atau uraian': 13, 'Belum pasti': 19},
                    'Validasi audit gagal: ' + flag)
            if flag == '--apply':
                require(data['written'] == updates, 'Jumlah penulisan tidak cocok')

        probe('initial')
        audit('--dry-run', 52, 0)
        audit('--apply', 52, 0)
        before = probe('applied')
        docker('restart', api)
        require(probe('restart') == before, 'Data berubah saat restart')
        audit('--apply', 0, 52)
        if interactive:
            print('QA API:', docker('port', api, '8000/tcp'), api, flush=True)
            input('Enter untuk membersihkan resource QA: ')
        for container in (api, db):
            logs = subprocess.check_output(['docker', 'logs', container], stderr=subprocess.STDOUT, text=True)
            require(not any(secret in logs for secret in (password, token, db_env['MYSQL_ROOT_PASSWORD'])),
                    'Rahasia ditemukan dalam log QA')
    print('PASS: Docker, MySQL, 0008, 52 metadata, restart, autentikasi dan inferensi')


if __name__ == '__main__':
    main()

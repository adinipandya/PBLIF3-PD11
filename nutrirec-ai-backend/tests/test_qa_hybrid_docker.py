import os
from pathlib import Path

from scripts import qa_hybrid_docker as qa


def test_context_uses_checkout_code_and_only_required_external_inputs(tmp_path, monkeypatch):
    private = tmp_path / 'private'
    context = tmp_path / 'context'
    backend = Path('nutrirec-ai-backend')
    bundle = Path('deployment/hybrid/model_bundle')
    assets = [
        backend / 'docs/NutriRec_Audit_52.csv',
        Path('deployment/catalog/DatasetMakanan.csv'),
        Path('deployment/catalog/Dataset_makanan.xlsx'),
        bundle / 'model_manifest.json', bundle / 'experiment_config.json',
        bundle / 'feature_schema.json', bundle / 'preprocessing.json',
        bundle / 'rf-phase5-model-a-unweighted.joblib',
    ]
    importer = backend / 'scripts/import_source_audit.py'
    for path in [*assets, importer, bundle / 'private.csv']:
        (private / path).parent.mkdir(parents=True, exist_ok=True)
        (private / path).write_text('fixture')
    monkeypatch.setattr(qa, 'ROOT', private)
    previous = os.umask(0o077)
    try:
        qa.prepare_context(context)
    finally:
        os.umask(previous)
    assert (context / importer).read_bytes() == (qa.PROJECT / importer).read_bytes()
    assert all((context / path).read_text() == 'fixture' for path in assets)
    assert not (context / bundle / 'private.csv').exists()
    assert not list(context.rglob('*backup*'))
    for item in context.rglob('*'):
        required = 0o005 if item.is_dir() else 0o004
        assert item.stat().st_mode & required == required

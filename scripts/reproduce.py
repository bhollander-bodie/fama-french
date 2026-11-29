"""Run tests and notebooks 01-05 using this Python interpreter; never download data."""
import argparse
import hashlib
import json
from pathlib import Path
import queue
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = ['01_data_validation', '02_factor_construction', '03_regressions',
             '04_analysis_interpretation', '05_extensions']


def signatures():
    """Digest ordered CSV values with numbers rounded to 10 decimal places.

    This ignores insignificant serialization drift; it is not a statistical test.
    Column labels, row order, null placement, and text must still match.
    """
    import pandas as pd
    result = {}
    for folder in ['data/processed', 'results']:
        for path in sorted((ROOT / folder).rglob('*.csv')):
            table = pd.read_csv(path)
            for col in table.select_dtypes(include='number'):
                table[col] = table[col].astype(float).round(10)
                table.loc[table[col].eq(0), col] = 0.0
            payload = table.to_csv(index=False, float_format='%.10f').encode()
            result[path.relative_to(ROOT).as_posix()] = hashlib.sha256(payload).hexdigest()
    return result


def verify_inputs():
    config = json.loads((ROOT / 'reproduction.json').read_text())
    for relative, expected in config['input_sha256'].items():
        path = ROOT / relative
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError(f'Pinned input missing or changed: {relative}')
    notebook = json.loads((ROOT / 'notebooks/01_data_validation.ipynb').read_text(encoding='utf-8'))
    expected = f'RAW_SNAPSHOT = "{config["snapshot_id"]}"'
    if not any(expected in ''.join(c['source']) for c in notebook['cells'] if c['cell_type']=='code'):
        raise ValueError('Notebook 01 does not select the pinned snapshot.')
    return config


def execute_notebook(name, timeout):
    from jupyter_client import KernelManager
    path = ROOT / 'notebooks' / (name + '.ipynb')
    notebook = json.loads(path.read_text(encoding='utf-8'))
    km = KernelManager()
    km.kernel_spec.argv = [sys.executable, '-m', 'ipykernel_launcher', '-f', '{connection_file}']
    client = None
    try:
        km.start_kernel(cwd=str(ROOT / 'notebooks'))
        client = km.client(); client.start_channels(); client.wait_for_ready(timeout=90)
        for index, cell in enumerate(notebook['cells']):
            if cell['cell_type'] != 'code': continue
            cell['outputs'] = []
            message_id = client.execute(''.join(cell['source']), store_history=True, stop_on_error=True)
            deadline = time.monotonic() + timeout
            error = None
            while True:
                if time.monotonic() > deadline:
                    raise TimeoutError(f'{name}, cell {index}: exceeded {timeout}s')
                try: message = client.get_iopub_msg(timeout=1)
                except queue.Empty: continue
                if message.get('parent_header', {}).get('msg_id') != message_id: continue
                kind, content = message['header']['msg_type'], message['content']
                if kind == 'status' and content['execution_state']=='idle': break
                if kind == 'execute_input': cell['execution_count'] = content['execution_count']
                elif kind == 'stream':
                    cell['outputs'].append(dict(output_type='stream', name=content['name'], text=content['text']))
                    if 'Completed ' in content['text']: print(content['text'], flush=True)
                elif kind in ('display_data','execute_result'):
                    output = dict(output_type=kind, data=content['data'], metadata=content['metadata'])
                    if kind=='execute_result': output['execution_count'] = content['execution_count']
                    cell['outputs'].append(output)
                elif kind == 'error':
                    error = f'{content["ename"]}: {content["evalue"]}'
                    cell['outputs'].append(dict(output_type='error', **{k:content[k] for k in ['ename','evalue','traceback']}))
            if error:
                (ROOT / '.reproduction' / f'{name}.failed.ipynb').write_text(json.dumps(notebook,indent=1),encoding='utf-8')
                raise RuntimeError(f'{name}, cell {index}: {error}')
            print(f'{name}: cell {index} OK', flush=True)
        path.write_text(json.dumps(notebook,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')
    finally:
        if client is not None: client.stop_channels()
        if km.has_kernel: km.shutdown_kernel(now=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture-baseline',action='store_true',help='Record current CSV signatures and exit; run before intentional changes.')
    parser.add_argument('--verify-baseline',action='store_true',help='Compare regenerated CSVs to the previously captured baseline.')
    parser.add_argument('--timeout',type=int,default=1800,help='Seconds per cell, including rolling estimation (default 1800).')
    args=parser.parse_args()
    if args.timeout<=0: parser.error('--timeout must be positive')
    logs=ROOT/'.reproduction'; logs.mkdir(exist_ok=True)
    config=verify_inputs()
    baseline=logs/'baseline.json'
    if args.capture_baseline:
        baseline.write_text(json.dumps(signatures(),indent=2)); print('Captured current CSV baseline.'); return
    if args.verify_baseline and not baseline.exists():
        raise ValueError('Capture a baseline first with --capture-baseline.')
    report={'python':sys.version,'executable':sys.executable,'snapshot':config['snapshot_id'],'completed':[], 'success':False}
    started=time.monotonic()
    try:
        subprocess.run([sys.executable,'-m','pip','check'],cwd=ROOT,check=True)
        subprocess.run([sys.executable,'-m','pytest','-q','--basetemp',str(logs / ('pytest-' + uuid.uuid4().hex))],cwd=ROOT,check=True)
        for name in NOTEBOOKS:
            execute_notebook(name,args.timeout); report['completed'].append(name)
        if args.verify_baseline:
            before=json.loads(baseline.read_text()); after=signatures()
            changed=[key for key,value in before.items() if after.get(key)!=value]
            report['baseline_changed']=changed
            report['new_csvs']=sorted(set(after)-set(before))
            if changed: raise ValueError(f'{len(changed)} baseline CSVs changed; see execution report.')
        report['success']=True
    except Exception as error:
        report['error']=str(error); raise
    finally:
        report['elapsed_seconds']=time.monotonic()-started
        (logs/'execution_report.json').write_text(json.dumps(report,indent=2))
    print('PASS: tests and notebooks 01–05 completed.',flush=True)


if __name__=='__main__': main()

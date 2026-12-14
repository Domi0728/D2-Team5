#!/usr/bin/env python3
import os, socket, subprocess, sys, time, urllib.request
from pathlib import Path
root=Path(__file__).resolve().parent
port=int(os.environ.get('RIDE_PORT','8080'))
with socket.socket() as sock:
    if sock.connect_ex(('127.0.0.1',port))==0:
        sys.exit(f'Port {port} is already in use. Stop the previous backend first.')
backend=root/'campus_ride_c'
subprocess.run(['make','-C',str(backend)],check=True)
for action in ('--migrate','--seed'):
    subprocess.run([str(backend/'build/ride_server'),action],cwd=backend,check=True)
p=subprocess.Popen([str(backend/'build/ride_server')],cwd=backend)
try:
    for attempt in range(100):
        if p.poll() is not None:raise RuntimeError('Backend exited during startup')
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{port}/health',timeout=1) as r:
                if r.status==200:break
        except OSError:time.sleep(.05)
    else:raise RuntimeError('Backend did not become ready')
    subprocess.run([sys.executable,str(root/'serve_web.py'),'--backend-port',str(port),*sys.argv[1:]],check=True)
except KeyboardInterrupt:pass
finally:
    p.terminate()
    try:p.wait(timeout=5)
    except subprocess.TimeoutExpired:p.kill();p.wait()

"""Install no persistent login items. Start or resume services in this macOS user session."""
from pathlib import Path
from datetime import datetime
import os,sys,plistlib,subprocess
here=Path(__file__).resolve().parent
domain='gui/'+str(os.getuid())
exe=str(here.parent.parent/'drum_trials_261229_1637/.venv/bin/python')
def service(which,action):
    job={'batch':'worker_261231_1635.py','viewer':'serve_261231_1628.py'}[which]
    name='local.pillstudy.'+which+'.2612311626'
    path=here/(which+'_261231_1626.plist')
    lookup=[domain+'/'+name]
    running=subprocess.run(['launchctl','print',*lookup],capture_output=True).returncode==0
    if action=='stop':
        if running:subprocess.run(['launchctl','bootout',*lookup],check=True)
        return
    if action=='status':
        print(name,'loaded' if running else 'unloaded')
        return
    if action!='start':raise ValueError(action)
    if running:
        print(name,'already loaded')
        return
    assert (here/job).exists()
    policy=['/usr/sbin/taskpolicy','-a','-c','utility'] if which=='batch' else []
    info=dict(Label=name,ProgramArguments=policy+[exe,'-B','-u',str(here/job)],WorkingDirectory=str(here),
              StandardOutPath=str(here/(which+'_261231_1626.log')),StandardErrorPath=str(here/(which+'_errors_261231_1626.log')),
              ThrottleInterval=90,RunAtLoad=True,KeepAlive=dict(SuccessfulExit=False),
              ProcessType='Standard')
    if not path.exists():path.write_bytes(plistlib.dumps(info))
    assert plistlib.loads(path.read_bytes())==info
    subprocess.run(['launchctl','bootstrap',domain,str(path)],check=True)
    print(name,'loaded')
if __name__=='__main__':
    for target in (sys.argv[2:] or ['batch','viewer']):service(target,sys.argv[1])

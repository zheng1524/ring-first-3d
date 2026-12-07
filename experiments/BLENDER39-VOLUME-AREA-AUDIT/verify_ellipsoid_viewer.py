"""Render and exercise the standalone local scientific viewer in real Chrome/CDP."""
import base64
import json
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import time
import urllib.request

import websocket

ROOT=Path(__file__).resolve().parent

def main():
    local=ROOT/'local_visualizations';page=local/'ELLIPSOID_VIEWER.html'
    assert page.exists()
    with tempfile.TemporaryDirectory(prefix='blender39-chrome-') as tmp:
        log=(local/'browser_check.log').open('w')
        proc=subprocess.Popen(['/usr/bin/google-chrome','--headless=new','--no-sandbox','--disable-dev-shm-usage',
            '--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--no-first-run','--no-default-browser-check',
            '--disable-background-networking','--disable-component-update','--remote-debugging-port=0','--user-data-dir='+tmp,'about:blank'],stdout=log,stderr=log,start_new_session=True)
        try:
            portfile=Path(tmp)/'DevToolsActivePort'
            deadline=time.monotonic()+30
            while not portfile.exists() and time.monotonic()<deadline:time.sleep(.1)
            port=portfile.read_text().splitlines()[0]
            targets=json.load(urllib.request.urlopen('http://127.0.0.1:'+port+'/json'))
            target=next(x for x in targets if x['type']=='page')
            ws=websocket.create_connection(target['webSocketDebuggerUrl'],suppress_origin=True,timeout=45)
            counter=0;exceptions=[]
            def call(method,params=None):
                nonlocal counter
                counter+=1;ws.send(json.dumps(dict(id=counter,method=method,params=params or {})))
                while True:
                    reply=json.loads(ws.recv())
                    if reply.get('method')=='Runtime.exceptionThrown':exceptions.append(reply['params'])
                    if reply.get('id')==counter:
                        assert 'error' not in reply,reply
                        return reply.get('result',{})
            def evaluate(code):
                result=call('Runtime.evaluate',dict(expression=code,returnByValue=True,awaitPromise=True))
                assert 'exceptionDetails' not in result,result
                return result['result'].get('value')
            call('Runtime.enable');call('Page.enable')
            call('Emulation.setDeviceMetricsOverride',dict(width=1600,height=1120,deviceScaleFactor=1,mobile=False))
            call('Page.navigate',dict(url=page.as_uri()))
            deadline=time.monotonic()+45
            while time.monotonic()<deadline:
                if evaluate('Boolean(window.auditViewer && document.body.dataset.ready === "true")'):break
                time.sleep(.3)
            else:raise RuntimeError('Viewer did not become ready')
            initial=evaluate('({group:document.body.dataset.group,traces:document.getElementById("plot").data.length,options:document.getElementById("group").options.length})')
            assert initial['traces']==2 and initial['options']==39
            math_check=evaluate('''(()=>{let count=0,maxAbs=0;for(const r of audit.rows){for(const m of ['D_only','HERO','GT_height']){const p=prediction(r,m),target=r['V_'+m];if(target===null){if(p.v!==null)throw Error('Missing value changed');continue}const diff=Math.abs(p.v-target);if(diff>1e-8)throw Error('Volume mismatch');maxAbs=Math.max(maxAbs,diff);count++}}return {finite_predictions:count,max_abs_difference_mm3:maxAbs,designs:Object.keys(audit.geometries).length}})()''')
            assert math_check['finite_predictions']==113 and math_check['designs']==25
            screenshot=call('Page.captureScreenshot',dict(format='png',captureBeyondViewport=False))
            (local/'BROWSER_PREVIEW.png').write_bytes(base64.b64decode(screenshot['data']))
            states=[]
            scenarios=[('GP_Ip_2.9mm_closed_R5_single_refY','HERO',False,1),('GP_Ip_2.9mm_closed_R5_single_refY','D_only',False,2),
                       ('GP_Ip_20.0mm_closed_R10_single_refY','HERO',False,2),('GP_Is_6.5mm_closed_R10_single_refY','GT_height',True,3)]
            for group,method,overlay,n in scenarios:
                code='(async()=>{group.value=audit.rows.findIndex(r=>r.group==='+json.dumps(group)+');method.value='+json.dumps(method)+';overlay.checked='+json.dumps(overlay)+';await draw();return {traces:plot.data.length,gt:document.getElementById("gtv").textContent,pred:document.getElementById("predv").textContent,error:document.getElementById("error").textContent,status:document.getElementById("status").textContent}})()'
                state=evaluate(code);assert state['traces']==n,state
                if group=='GP_Ip_20.0mm_closed_R10_single_refY':assert state['gt']=='不可评估' and state['error']=='不可评估'
                if method=='HERO' and group=='GP_Ip_2.9mm_closed_R5_single_refY':assert state['pred']=='不可评估'
                states.append(dict(group=group,method=method,overlay=overlay,**state))
            call('Runtime.evaluate',dict(expression="Plotly.relayout(plot,{'scene.camera':{eye:{x:2,y:1,z:1},up:{x:0,y:0,z:1},projection:{type:'orthographic'}}})",awaitPromise=True))
            time.sleep(.2)
            cameras=evaluate('({a:plot.layout.scene.camera,b:plot.layout.scene2.camera})');assert cameras['a']==cameras['b']
            assert not exceptions,exceptions
            output=dict(status='PASS',browser=subprocess.check_output(['/usr/bin/google-chrome','--version'],text=True).strip(),
                initial=initial,analytic_checks=math_check,scenarios=states,cameras_synchronized=True,javascript_exceptions=exceptions,
                local_screenshot=str(local/'BROWSER_PREVIEW.png'))
            (ROOT/'results/ELLIPSOID_BROWSER_CHECK.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
            print(json.dumps(output,ensure_ascii=False));ws.close()
        finally:
            os.killpg(proc.pid,signal.SIGTERM)
            proc.wait(timeout=10);log.close()

if __name__=='__main__':main()

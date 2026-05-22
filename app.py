import os, json
from datetime import datetime
from flask import Flask, request, jsonify, render_template_string
import requests as req_lib

app = Flask(__name__)
WEBHOOK_URL = os.environ.get("WEBHOOK_URL", "")

HTML = """<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0,maximum-scale=1.0">
<title>Grading Input - Syngenta</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:Arial,sans-serif;background:#f0f2f5}
.header{background:#1a6b3c;color:white;padding:16px 20px;text-align:center;font-size:18px;font-weight:bold}
.container{max-width:480px;margin:0 auto;padding:16px}
.card{background:white;border-radius:12px;padding:16px;margin-bottom:16px;box-shadow:0 2px 8px rgba(0,0,0,0.08)}
.card h3{color:#1a6b3c;font-size:13px;text-transform:uppercase;letter-spacing:1px;margin-bottom:12px;border-bottom:2px solid #e8f5e9;padding-bottom:8px}
.form-row{display:flex;gap:10px;margin-bottom:10px}
.form-group{flex:1}
label{display:block;font-size:12px;color:#666;margin-bottom:4px;font-weight:bold}
input[type=text],input[type=number]{width:100%;padding:10px 12px;border:1.5px solid #ddd;border-radius:8px;font-size:15px;-webkit-appearance:none}
input:focus{outline:none;border-color:#1a6b3c}
.fpp-row{background:#f8fff8;border:1.5px solid #c8e6c9;border-radius:10px;padding:12px;margin-bottom:10px;position:relative}
.fpp-header{display:flex;align-items:center;gap:8px;margin-bottom:10px}
.fpp-num{background:#1a6b3c;color:white;width:24px;height:24px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:bold;flex-shrink:0}
.scan-btn{background:#ff8f00;color:white;border:none;border-radius:8px;padding:8px 14px;font-size:13px;cursor:pointer;white-space:nowrap}
.fpp-row-input{display:flex;gap:8px;align-items:center}
.abc-row{display:flex;gap:8px;margin-top:8px}
.abc-group{flex:1;text-align:center}
.abc-group label{text-align:center;font-size:13px;color:#1a6b3c}
.abc-group input{text-align:center;font-size:18px;font-weight:bold;padding:10px 4px}
.del-btn{position:absolute;top:8px;right:8px;background:#ffebee;color:#c62828;border:none;border-radius:6px;width:28px;height:28px;font-size:16px;cursor:pointer}
.add-btn{width:100%;background:white;color:#1a6b3c;border:2px dashed #1a6b3c;border-radius:10px;padding:12px;font-size:15px;cursor:pointer;margin-top:4px}
.submit-btn{width:100%;background:#1a6b3c;color:white;border:none;border-radius:12px;padding:16px;font-size:17px;font-weight:bold;cursor:pointer;margin-top:8px}
.toast{position:fixed;bottom:30px;left:50%;transform:translateX(-50%);background:#1a6b3c;color:white;padding:14px 28px;border-radius:24px;font-size:15px;font-weight:bold;opacity:0;transition:opacity 0.3s;z-index:999;min-width:220px;text-align:center;box-shadow:0 4px 16px rgba(0,0,0,0.3)}
.toast.err{background:#c62828}
.toast.show{opacity:1}
.overlay{display:none;position:fixed;inset:0;background:rgba(0,0,0,0.85);z-index:100;flex-direction:column;align-items:center;justify-content:center}
.overlay.active{display:flex}
.modal{background:white;border-radius:16px;padding:20px;width:90%;max-width:400px}
.modal-title{text-align:center;font-size:16px;font-weight:bold;color:#1a6b3c;margin-bottom:12px}
#qr-video{width:100%;border-radius:10px;background:#000;display:block}
.modal-close{width:100%;margin-top:12px;background:#eee;border:none;border-radius:10px;padding:12px;font-size:15px;cursor:pointer}
</style>
</head>
<body>
<div class="header">GRADING INPUT - SYNGENTA</div>
<div class="container">
  <div class="card">
    <h3>Info Batch</h3>
    <div class="form-row">
      <div class="form-group"><label>Hybrid</label>
        <input type="text" id="hybrid" placeholder="TYM" autocapitalize="characters"></div>
      <div class="form-group"><label>No Batch</label>
        <input type="text" id="batch" placeholder="12345678" inputmode="numeric"></div>
    </div>
    <div class="form-group"><label>Tanggal (DD-MM-YY)</label>
      <input type="text" id="tanggal" placeholder="16-05-26"></div>
  </div>
  <div class="card">
    <h3>Data FPP</h3>
    <div id="fpp-list"></div>
    <button class="add-btn" onclick="addFPP()">+ Tambah No FPP</button>
  </div>
  <button class="submit-btn" onclick="submitData()">SIMPAN DATA</button>
</div>
<div class="toast" id="toast"></div>
<div class="overlay" id="qr-modal">
  <div class="modal">
    <div class="modal-title">Scan QR Code Label</div>
    <video id="qr-video" autoplay playsinline muted></video>
    <button class="modal-close" onclick="closeQR()">Tutup</button>
  </div>
</div>
<script src="https://unpkg.com/@zxing/browser@0.1.4/umd/index.min.js"></script>
<script>
let n=0,target=null,stream=null,reader=null;
const t=new Date();
document.getElementById('tanggal').value=
  String(t.getDate()).padStart(2,'0')+'-'+String(t.getMonth()+1).padStart(2,'0')+'-'+String(t.getFullYear()).slice(-2);

function addFPP(){
  n++;const id=n;
  const d=document.createElement('div');
  d.className='fpp-row';d.id='fpp-'+id;
  d.innerHTML=`<button class="del-btn" onclick="document.getElementById('fpp-${id}').remove()">x</button>
    <div class="fpp-header"><div class="fpp-num">${id}</div><span style="font-size:13px;font-weight:bold">No FPP ${id}</span></div>
    <div class="fpp-row-input">
      <input type="text" id="fn_${id}" placeholder="Scan / ketik No FPP" style="flex:1;font-size:14px" autocapitalize="characters">
      <button class="scan-btn" onclick="openQR(${id})">Scan QR</button>
    </div>
    <div class="abc-row">
      <div class="abc-group"><label>A</label><input type="number" id="a_${id}" value="0" min="0" inputmode="numeric"></div>
      <div class="abc-group"><label>B</label><input type="number" id="b_${id}" value="0" min="0" inputmode="numeric"></div>
      <div class="abc-group"><label>C</label><input type="number" id="c_${id}" value="0" min="0" inputmode="numeric"></div>
    </div>`;
  document.getElementById('fpp-list').appendChild(d);
  document.getElementById('fn_'+id).focus();
}

function openQR(id){
  target=id;
  document.getElementById('qr-modal').classList.add('active');
  navigator.mediaDevices.getUserMedia({video:{facingMode:'environment'}})
    .then(s=>{
      stream=s;
      const v=document.getElementById('qr-video');v.srcObject=s;
      reader=new ZXingBrowser.BrowserQRCodeReader();
      reader.decodeFromVideoElement(v,(res,err)=>{
        if(res){
          document.getElementById('fn_'+target).value=res.getText().trim();
          closeQR();toast('Scan OK: '+res.getText().trim());
          setTimeout(()=>{const a=document.getElementById('a_'+target);if(a){a.focus();a.select();}},300);
        }
      });
    })
    .catch(()=>{toast('Kamera tidak bisa diakses',1);closeQR();});
}

function closeQR(){
  document.getElementById('qr-modal').classList.remove('active');
  if(stream){stream.getTracks().forEach(t=>t.stop());stream=null;}
  if(reader){reader.reset&&reader.reset();reader=null;}
  document.getElementById('qr-video').srcObject=null;
}

async function submitData(){
  const h=document.getElementById('hybrid').value.trim();
  const b=document.getElementById('batch').value.trim();
  const tg=document.getElementById('tanggal').value.trim();
  if(!h||!b||!tg){toast('Hybrid, Batch, Tanggal wajib diisi!',1);return;}
  const rows=[];
  document.querySelectorAll('.fpp-row').forEach(r=>{
    const id=r.id.replace('fpp-','');
    const fpp=document.getElementById('fn_'+id)?.value.trim();
    if(fpp)rows.push({no_fpp:fpp,
      nilai_a:parseInt(document.getElementById('a_'+id)?.value||0),
      nilai_b:parseInt(document.getElementById('b_'+id)?.value||0),
      nilai_c:parseInt(document.getElementById('c_'+id)?.value||0)});
  });
  if(!rows.length){toast('Tambahkan minimal 1 No FPP!',1);return;}
  try{
    const res=await fetch('/api/save',{method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({hybrid:h,batch:b,tanggal:tg,rows})});
    const r=await res.json();
    if(r.status==='ok'){
      toast(r.saved+' FPP berhasil disimpan!');
      document.getElementById('fpp-list').innerHTML='';n=0;addFPP();
    }else toast('Gagal: '+(r.msg||''),1);
  }catch(e){toast('Error: '+e.message,1);}
}

function toast(msg,err=0){
  const t=document.getElementById('toast');
  t.textContent=msg;t.className='toast'+(err?' err':'')+' show';
  setTimeout(()=>t.className='toast'+(err?' err':''),3500);
}
window.onload=()=>addFPP();
</script></body></html>"""

@app.route("/")
def index():
    return render_template_string(HTML)

@app.route("/api/save", methods=["POST"])
def save():
    try:
        data  = request.get_json()
        saved = len([r for r in data.get("rows",[]) if r.get("no_fpp")])
        if WEBHOOK_URL:
            try: req_lib.post(WEBHOOK_URL, json=data, timeout=5)
            except: pass
        return jsonify({"status":"ok","saved":saved})
    except Exception as e:
        return jsonify({"status":"error","msg":str(e)}), 500

@app.route("/health")
def health():
    return jsonify({"status":"ok"})

if __name__ == "__main__":
    app.run(debug=False)

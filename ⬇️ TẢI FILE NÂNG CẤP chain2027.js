/* B+C 2027 - optional workflow planner for the existing GitHub Pages dashboard.
   No simulation is claimed or performed in the browser. No credentials are stored. */
(() => {
  'use strict';
  if (document.getElementById('bc-chain-2027')) return;
  const stages = [
    {id:'cad', title:'CAD', tools:'FreeCAD', detail:'Kiểm tra hình học STEP/STL và chuẩn bị miền tính toán.'},
    {id:'mesh', title:'Tạo lưới', tools:'Gmsh', detail:'Tạo lưới phù hợp từng solver, kiểm tra chất lượng lưới.'},
    {id:'flow', title:'Ép nhựa / Nhiệt', tools:'OpenFOAM', detail:'CFD/nhiệt; mô hình ép phun cần thiết lập và kiểm chứng riêng.'},
    {id:'motion', title:'Chuyển động / Tải', tools:'MBDyn', detail:'Phân tích động học, lực và mô-men khi có cơ cấu chuyển động.'},
    {id:'strength', title:'Độ bền', tools:'Code_Aster', detail:'Ứng suất, biến dạng và điều kiện biên kết cấu.'},
    {id:'impact', title:'Va đập', tools:'OpenRadioss', detail:'Mô phỏng va chạm động khi có yêu cầu.'},
    {id:'tolerance', title:'Dung sai', tools:'OpenTURNS', detail:'Độ nhạy, bất định và xác suất vượt ngưỡng.'},
    {id:'result', title:'Kết quả', tools:'ParaView', detail:'Trực quan hóa trường kết quả và tổng hợp báo cáo.'}
  ];
  const presets = {
    plastic: ['cad','mesh','flow','strength','tolerance','result'],
    strength: ['cad','mesh','strength','tolerance','result'],
    impact: ['cad','mesh','impact','result'],
    motion: ['cad','mesh','motion','strength','result'],
    custom: ['cad','mesh','result']
  };
  const style = document.createElement('style');
  style.textContent = `
    #bc-chain-2027{box-sizing:border-box;max-width:1180px;margin:24px auto;padding:24px;border:1px solid #c9dff1;border-radius:16px;background:#f0f7fd;color:#153251;font:15px/1.5 Arial,sans-serif;box-shadow:0 8px 25px #163f6510}
    #bc-chain-2027 *{box-sizing:border-box}#bc-chain-2027 h2{margin:0 0 8px;font-size:24px;color:#14335b}#bc-chain-2027 h3{margin:18px 0 8px;font-size:17px}
    #bc-chain-2027 .bc-muted{color:#49647e;font-size:13px}#bc-chain-2027 .bc-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
    #bc-chain-2027 label{display:block;font-weight:700;margin:8px 0 5px}#bc-chain-2027 input,#bc-chain-2027 select,#bc-chain-2027 textarea{width:100%;border:1px solid #b7cce0;border-radius:8px;padding:10px;background:white;color:#18344c;font:inherit}
    #bc-chain-2027 textarea{min-height:72px;resize:vertical}#bc-chain-2027 .bc-stages{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin-top:12px}
    #bc-chain-2027 .bc-stage{background:white;border:1px solid #c7d9ea;border-radius:10px;padding:10px;min-height:105px}#bc-chain-2027 .bc-stage label{display:flex;gap:8px;align-items:flex-start;margin:0}#bc-chain-2027 .bc-stage input{width:auto;margin-top:5px;accent-color:#078fd0}
    #bc-chain-2027 .bc-stage small{display:block;margin-top:6px;color:#536b82;font-size:12px}#bc-chain-2027 .bc-actions{display:flex;gap:10px;flex-wrap:wrap;margin-top:18px}
    #bc-chain-2027 button{padding:10px 16px;border:0;border-radius:8px;background:#008fcf;color:white;font-weight:700;cursor:pointer}#bc-chain-2027 button.bc-secondary{background:#315b80}
    #bc-chain-2027 button:focus-visible,#bc-chain-2027 input:focus-visible,#bc-chain-2027 select:focus-visible{outline:3px solid #ffad33;outline-offset:2px}
    #bc-chain-2027 .bc-output{white-space:pre-wrap;overflow-wrap:anywhere;background:white;border:1px solid #c7d9ea;border-radius:10px;padding:14px;margin-top:12px;min-height:55px}
    #bc-chain-2027 .bc-alert{border-left:4px solid #d9901a;padding:8px 12px;background:#fff7e7;margin-top:12px}#bc-chain-2027 .bc-badge{display:inline-block;padding:3px 9px;border-radius:30px;background:#d9ecfa;color:#18517d;font-size:12px;font-weight:700}
    @media(max-width:720px){#bc-chain-2027{padding:14px;margin:16px 8px}#bc-chain-2027 .bc-grid{grid-template-columns:1fr}#bc-chain-2027 .bc-stages{grid-template-columns:repeat(2,minmax(0,1fr))}}
    @media(max-width:400px){#bc-chain-2027 .bc-stages{grid-template-columns:1fr}}
  `;
  document.head.appendChild(style);
  const root = document.createElement('section');
  root.id='bc-chain-2027';
  root.setAttribute('aria-label','Điều phối chuỗi mô phỏng B+C');
  root.innerHTML = `
    <span class="bc-badge">B+C 2027 • Giai đoạn 1: Lập kế hoạch</span>
    <h2>AI + Chuỗi mô phỏng kỹ thuật</h2>
    <p class="bc-muted">Tạo quy trình FreeCAD → Gmsh → solver phù hợp → ParaView. Đây là bản lập kế hoạch, <strong>chưa chạy solver hoặc gọi NVIDIA AI</strong>.</p>
    <div class="bc-grid">
      <div><label for="bc-task">Bài toán kỹ thuật</label><select id="bc-task"><option value="plastic">Linh kiện nhựa: dòng chảy / nhiệt / độ bền</option><option value="strength">Độ bền tĩnh</option><option value="impact">Va đập</option><option value="motion">Cơ cấu chuyển động</option><option value="custom">Tự chọn công nghệ</option></select></div>
      <div><label for="bc-material">Vật liệu</label><input id="bc-material" value="ABS" maxlength="100" placeholder="Ví dụ: ABS, PA66-GF30"></div>
      <div><label for="bc-file">Bản vẽ / dữ liệu (chỉ đọc tên, không tải lên)</label><input id="bc-file" type="file" accept=".step,.stp,.stl,.csv,.txt,.json"></div>
      <div><label for="bc-units">Hệ đơn vị mô hình</label><select id="bc-units"><option value="mm-N-s-C">mm, N, s, °C</option><option value="SI">m, kg, s, K (SI)</option></select></div>
    </div>
    <label for="bc-requirement">Yêu cầu đánh giá và điều kiện biên</label><textarea id="bc-requirement" maxlength="3000" placeholder="Ví dụ: kiểm tra ứng suất với lực 150 N, nhiệt độ 80 °C, tiêu chí chuyển vị ≤ 0,5 mm..."></textarea>
    <h3>Chọn các công đoạn cần chạy</h3>
    <div class="bc-stages" id="bc-stages"></div>
    <p class="bc-muted">preCICE là lớp ghép solver tùy chọn khi cần truyền lực, nhiệt hoặc chuyển vị giữa các bộ giải. Các bước chỉ chạy được khi máy chủ có adapter, mô hình và cấu hình tương thích.</p>
    <div class="bc-actions"><button type="button" id="bc-plan">Kiểm tra & tạo kế hoạch</button><button type="button" id="bc-export" class="bc-secondary">Tải kế hoạch JSON</button></div>
    <div class="bc-alert">Không tải bản vẽ hoặc khóa API nhạy cảm lên GitHub công khai. Kế hoạch này không phải kết quả CAE/CFD và không xác nhận linh kiện đạt chuẩn.</div>
    <div class="bc-output" id="bc-output" role="status" aria-live="polite">Chọn bài toán và nhập yêu cầu, sau đó nhấn “Kiểm tra & tạo kế hoạch”.</div>
  `;
  const host = document.querySelector('main') || document.body;
  host.appendChild(root);
  const $ = id => root.querySelector('#'+id);
  const stagesHost=$('bc-stages');
  stages.forEach(s=>{
    const card=document.createElement('div');card.className='bc-stage';
    const label=document.createElement('label');const checkbox=document.createElement('input');checkbox.type='checkbox';checkbox.value=s.id;checkbox.setAttribute('aria-label',s.tools);
    const text=document.createElement('span');text.textContent=s.title+' · '+s.tools;label.append(checkbox,text);
    const small=document.createElement('small');small.textContent=s.detail;card.append(label,small);stagesHost.append(card);
  });
  const checks=[...stagesHost.querySelectorAll('input[type=checkbox]')];
  function applyPreset(){const set=new Set(presets[$('bc-task').value]);checks.forEach(c=>c.checked=set.has(c.value));$('bc-output').textContent='Đã chọn chuỗi đề xuất. Hãy nhập điều kiện biên và tạo kế hoạch.';}
  $('bc-task').addEventListener('change',applyPreset);applyPreset();
  let lastPlan=null;
  function plan(){
    const selected=stages.filter(s=>checks.find(c=>c.value===s.id).checked);
    const material=$('bc-material').value.trim();const requirement=$('bc-requirement').value.trim();const file=$('bc-file').files[0];
    const warnings=[];
    if(!selected.length){$('bc-output').textContent='Vui lòng chọn ít nhất một công đoạn.';lastPlan=null;return;}
    if(!material) warnings.push('Chưa nhập vật liệu và thông số cơ tính/nhiệt phụ thuộc nhiệt độ.');
    if(!requirement) warnings.push('Chưa có điều kiện biên, tải trọng và tiêu chí đạt/không đạt.');
    if(!file) warnings.push('Chưa chọn mô hình/dữ liệu đầu vào.');
    if(file && file.size>8*1024*1024) warnings.push('File lớn hơn 8 MB, vượt giới hạn giao diện MVP hiện tại.');
    if(file && !/\.(step|stp|stl|csv|txt|json)$/i.test(file.name)) warnings.push('Định dạng file chưa nằm trong danh sách hỗ trợ của bản lập kế hoạch.');
    if(selected.some(s=>['flow','strength','impact','motion'].includes(s.id)) && !selected.some(s=>s.id==='mesh')) warnings.push('Các solver đã chọn thường cần lưới phù hợp: cân nhắc Gmsh hoặc bộ tạo lưới riêng.');
    if(selected.some(s=>s.id==='flow')) warnings.push('Mô phỏng ép phun nhựa không có sẵn chỉ nhờ OpenFOAM: cần thiết lập mô hình vật lý, rheology và kiểm chứng.');
    lastPlan={schema:'bc-workflow-plan-v1',status:'planning_only',createdAt:new Date().toISOString(),task:$('bc-task').selectedOptions[0].textContent,material,units:$('bc-units').value,requirement,file:file?{name:file.name,sizeBytes:file.size}:null,stages:selected.map(s=>({id:s.id,tool:s.tools,task:s.detail,status:'not_started'})),coupling:'preCICE optional; requires configured compatible adapters',warnings};
    const lines=['KẾ HOẠCH MÔ PHỎNG (CHƯA CHẠY SOLVER)','Bài toán: '+lastPlan.task,'Vật liệu: '+(material||'Chưa nhập'),'Tệp: '+(file?file.name:'Chưa chọn'),'Chuỗi: '+selected.map(s=>s.tools).join(' → '),'Trạng thái: Chờ backend và phê duyệt kỹ thuật'];
    if(warnings.length) lines.push('\nCẦN BỔ SUNG / LƯU Ý:',...warnings.map(w=>'• '+w));
    $('bc-output').textContent=lines.join('\n');
  }
  $('bc-plan').addEventListener('click',plan);
  $('bc-export').addEventListener('click',()=>{
    if(!lastPlan)plan();if(!lastPlan)return;
    const blob=new Blob([JSON.stringify(lastPlan,null,2)],{type:'application/json'});
    const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download='ke-hoach-mo-phong-bc-2027.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  });
})();

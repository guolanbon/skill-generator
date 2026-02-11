import { generateSkill, modifySkill, listSkills, uploadFiles, apiErrorToString } from './api.js';

function qs(id) { return document.getElementById(id); }

export async function initUI() {
  // Tabs
  document.querySelectorAll('.tab').forEach(btn=>{
    btn.addEventListener('click', ()=>{
      document.querySelectorAll('.tab').forEach(b=>b.classList.remove('active'));
      btn.classList.add('active');
      const tab = btn.dataset.tab;
      document.querySelectorAll('.panel').forEach(p=>p.classList.remove('active'));
      qs('panel-'+tab).classList.add('active');
    });
  });

  // Create form
  const createName = qs('create-name');
  const createDesc = qs('create-desc');
  const btnGenerate = qs('btn-generate');

  function updateGenerateState(){
    btnGenerate.disabled = !(createName.value.trim() && createDesc.value.trim());
    qs('create-desc-count').textContent = createDesc.value.length;
  }
  createName.addEventListener('input', updateGenerateState);
  createDesc.addEventListener('input', updateGenerateState);

  qs('create-drop-zone').addEventListener('click', ()=>qs('create-file-input').click());
  qs('create-file-input').addEventListener('change', ()=>{
    const list = qs('create-file-list'); list.innerHTML = '';
    for (const f of qs('create-file-input').files) {
      const li = document.createElement('li'); li.textContent = f.name; list.appendChild(li);
    }
  });

  btnGenerate.addEventListener('click', async ()=>{
    btnGenerate.disabled = true;
    qs('create-progress').textContent = 'Generating...';
    // upload files first
    let uploaded_text = null;
    const files = Array.from(qs('create-file-input').files || []);
    if (files.length) {
      const uploads = await uploadFiles(files);
      const totalTokens = uploads.reduce((s,u)=>s+(u.token_count||0), 0);
      qs('create-progress').textContent = `Files parsed locally (${totalTokens} tokens). ${totalTokens > 97000 ? 'Will use chunked processing...' : 'Generating...'}`;
      uploaded_text = uploads.map(u=>u.extracted_text).join('\n\n');
    }

    try{
      const resp = await generateSkill({
        skill_name: createName.value.trim(),
        description: createDesc.value.trim(),
        uploaded_text,
        include_scripts: qs('create-scripts').checked,
        include_references: qs('create-references').checked,
      });
      renderResult(resp);
    }catch(e){
      qs('create-progress').textContent = 'Error: ' + apiErrorToString(e);
    }finally{ btnGenerate.disabled=false; }
  });

  // Modify panel
  const srcSelect = qs('modify-source');
  qs('btn-refresh-skills').addEventListener('click', async ()=>{
    const skills = await listSkills();
    srcSelect.innerHTML = '<option value="">-- Select a skill --</option>';
    for (const s of skills) {
      const o = document.createElement('option'); o.value = s.path; o.textContent = s.name; srcSelect.appendChild(o);
    }
  });

  srcSelect.addEventListener('change', async ()=>{
    const path = srcSelect.value; if (!path) return;
    const r = await fetch('/api/skills');
    const skills = await r.json();
    const found = skills.find(s=>s.path===path);
    if (found) {
      qs('modify-preview').hidden = false;
      qs('preview-name').textContent = found.name;
      qs('preview-files').textContent = found.file_count + ' files';
      qs('preview-desc').textContent = found.description;
      const md = await fetch(found.path + '/SKILL.md').then(r=>r.text()).catch(()=>'[Cannot load SKILL.md]');
      qs('preview-content').textContent = md;
      qs('modify-suffix-preview').textContent = 'New name: ' + (found.name + '-modified');
    }
    qs('btn-modify').disabled = !(path && qs('modify-desc').value.trim());
  });

  qs('modify-desc').addEventListener('input', ()=>{
    qs('modify-desc-count').textContent = qs('modify-desc').value.length;
    qs('btn-modify').disabled = !(srcSelect.value && qs('modify-desc').value.trim());
  });

  // modify submit
  qs('btn-modify').addEventListener('click', async ()=>{
    qs('btn-modify').disabled = true; qs('modify-progress').textContent='Generating modified skill...';
    let uploaded_text = null;
    const files = Array.from(qs('modify-file-input').files || []);
    if (files.length){
      const uploads = await uploadFiles(files);
      const totalTokens = uploads.reduce((s,u)=>s+(u.token_count||0), 0);
      qs('modify-progress').textContent = `Files parsed locally (${totalTokens} tokens). ${totalTokens > 97000 ? 'Will use chunked processing...' : 'Generating...'}`;
      uploaded_text = uploads.map(u=>u.extracted_text).join('\n\n');
    }
    try{
      const resp = await modifySkill({
        source_skill_path: srcSelect.value,
        modification_description: qs('modify-desc').value.trim(),
        uploaded_text,
        new_skill_suffix: qs('modify-suffix').value.trim() || null,
      });
      renderResult(resp);
    }catch(e){ qs('modify-progress').textContent = 'Error: '+apiErrorToString(e); }
    finally{ qs('btn-modify').disabled = false; }
  });

}

function renderResult(resp){
  if (!resp) return;
  const out = qs('output-panel'); out.hidden = false;
  qs('result-status').textContent = resp.success ? 'Success' : 'Failed';
  qs('result-name').textContent = resp.skill_name;
  qs('result-path').textContent = resp.output_path;
  // Show token info
  const tokenInfo = qs('result-token-info');
  if (tokenInfo) {
    let info = `Input tokens: ${resp.total_input_tokens || 'N/A'}`;
    if (resp.chunked) info += ' | Chunked processing was used (content exceeded 100K limit)';
    tokenInfo.textContent = info;
  }
  const list = qs('result-file-list'); list.innerHTML = '';
  (resp.files_created||[]).forEach(f=>{ const li=document.createElement('li'); li.textContent=f; list.appendChild(li); });
  qs('result-validation-msg').textContent = resp.validation?.message || '';
  const warn = qs('result-warnings'); warn.innerHTML=''; (resp.validation?.warnings||[]).forEach(w=>{ const li=document.createElement('li'); li.textContent=w; warn.appendChild(li); });
  // preview first file
  if (resp.files_created && resp.files_created.length){
    const first = resp.files_created[0];
    fetch(resp.output_path + '/' + first).then(r=>r.text()).then(t=>qs('result-file-preview').textContent=t).catch(()=>qs('result-file-preview').textContent='[Cannot load preview]');
  }
}

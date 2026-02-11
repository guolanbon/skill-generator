async function postJSON(url, body) {
  const r = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  return r.json();
}

export async function generateSkill(payload) {
  return postJSON('/api/generate', payload);
}

export async function modifySkill(payload) {
  return postJSON('/api/modify', payload);
}

export async function listSkills() {
  const r = await fetch('/api/skills');
  return r.json();
}

export async function uploadFiles(files) {
  const fd = new FormData();
  for (const f of files) fd.append('files', f, f.name);
  const r = await fetch('/api/upload', { method: 'POST', body: fd });
  return r.json();
}

// simple helper to show errors from API
export function apiErrorToString(err) {
  if (!err) return '';
  if (typeof err === 'string') return err;
  if (err.detail) return err.detail;
  return JSON.stringify(err);
}

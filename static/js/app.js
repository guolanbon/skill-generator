import { initUI } from './ui.js';

window.addEventListener('DOMContentLoaded', ()=>{
  initUI().catch(e=>{ console.error('UI init error', e); });
});

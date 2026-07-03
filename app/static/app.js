const form = document.getElementById('uploadForm');
const fileInput = document.getElementById('fileInput');
const fileName = document.getElementById('fileName');
const dropzone = document.getElementById('dropzone');
const loading = document.getElementById('loading');
const resultPanel = document.getElementById('resultPanel');
const errorPanel = document.getElementById('errorPanel');
const summaryCards = document.getElementById('summaryCards');
const resultRows = document.getElementById('resultRows');
const downloadXlsx = document.getElementById('downloadXlsx');
const downloadJson = document.getElementById('downloadJson');
const submitBtn = document.getElementById('submitBtn');

function setFileLabel() {
  const file = fileInput.files?.[0];
  fileName.textContent = file ? file.name : '';
}

fileInput.addEventListener('change', setFileLabel);

['dragenter', 'dragover'].forEach(eventName => {
  dropzone.addEventListener(eventName, event => {
    event.preventDefault();
    dropzone.classList.add('active');
  });
});

['dragleave', 'drop'].forEach(eventName => {
  dropzone.addEventListener(eventName, event => {
    event.preventDefault();
    dropzone.classList.remove('active');
  });
});

dropzone.addEventListener('drop', event => {
  const files = event.dataTransfer.files;
  if (files.length) {
    fileInput.files = files;
    setFileLabel();
  }
});

function showError(message) {
  errorPanel.textContent = message;
  errorPanel.classList.remove('hidden');
}

function hideError() {
  errorPanel.classList.add('hidden');
  errorPanel.textContent = '';
}

function card(label, value) {
  return `<div class="card"><span>${label}</span><strong>${value}</strong></div>`;
}

function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#039;');
}

form.addEventListener('submit', async event => {
  event.preventDefault();
  hideError();
  resultPanel.classList.add('hidden');

  if (!fileInput.files.length) {
    showError('Escolha um ficheiro para processar.');
    return;
  }

  const formData = new FormData();
  formData.append('file', fileInput.files[0]);
  formData.append('country', document.getElementById('country').value);
  formData.append('use_google', document.getElementById('useGoogle').checked ? 'true' : 'false');

  loading.classList.remove('hidden');
  submitBtn.disabled = true;

  try {
    const response = await fetch('/api/rotas/optimizar', {
      method: 'POST',
      body: formData,
    });

    const payload = await response.json();
    if (!response.ok) {
      throw new Error(payload.detail || 'Erro ao processar o ficheiro.');
    }

    renderResult(payload);
  } catch (error) {
    showError(error.message || 'Erro inesperado.');
  } finally {
    loading.classList.add('hidden');
    submitBtn.disabled = false;
  }
});

function renderResult(payload) {
  const resumo = payload.resumo;
  downloadXlsx.href = resumo.download_xlsx;
  downloadJson.href = resumo.download_json;

  summaryCards.innerHTML = [
    card('Total de entregas', resumo.total_entregas),
    card('Corrigidos', resumo.enderecos_corrigidos),
    card('Repetidos', resumo.enderecos_repetidos),
    card('Com dúvida', resumo.enderecos_com_duvida),
    card('Comerciais', resumo.comerciais),
    card('Residências', resumo.residencias),
  ].join('');

  resultRows.innerHTML = payload.resultado.map(item => `
    <tr>
      <td>${escapeHtml(item.linha_original)}</td>
      <td>${escapeHtml(item.codigo_postal)}</td>
      <td>${escapeHtml(item.endereco)}</td>
      <td><span class="pill ${item.tipo === 'comercial' ? 'pill-commercial' : 'pill-home'}">${escapeHtml(item.tipo)}</span></td>
      <td>${escapeHtml(item.observacao)}</td>
      <td>${escapeHtml(item.status_validacao)}</td>
    </tr>
  `).join('');

  resultPanel.classList.remove('hidden');
  resultPanel.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

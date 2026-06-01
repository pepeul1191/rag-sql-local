let globalRows = [];
let globalColumns = [];
let currentPage = 1;
let pageSize = 10;

async function sendQuestion() {
  const question = document.getElementById('question').value;

  const formData = new FormData();
  formData.append('question', question);

  try {
    const response = await fetch('/to-sql', {
      method: 'POST',
      body: formData
    });

    const json = await response.json();

    const resultDiv = document.getElementById('result');

    if (json.status !== 'success') {
      resultDiv.innerHTML = `
        <div class="alert alert-danger">${json.message}</div>
      `;
      return;
    }

    const data = json.data;

    globalRows = data.execution.rows || [];
    globalColumns = data.execution.columns || [];
    currentPage = 1;

    renderSQL(data.generated_sql);
    renderTable();

  } catch (err) {
    document.getElementById('result').innerHTML = `
      <div class="alert alert-danger">${err}</div>
    `;
  }
}

function renderSQL(sql) {
  document.getElementById('result').innerHTML = `
    <div class="card mb-3">
      <div class="card-header">SQL Generado</div>
      <div class="card-body">
        <pre class="mb-0">${sql}</pre>
      </div>
    </div>
  `;
}

function renderTable() {
  const container = document.getElementById('tableContainer');

  const start = (currentPage - 1) * pageSize;
  const end = start + pageSize;

  const pageRows = globalRows.slice(start, end);
  const totalPages = Math.ceil(globalRows.length / pageSize);

  let html = `
    <div class="card">
      <div class="card-header d-flex justify-content-between align-items-center">
        <span>Resultados (${globalRows.length})</span>
      </div>

      <div class="card-body p-0">
        <div class="table-responsive">
          <table class="table table-striped mb-0">
            <thead>
              <tr>
                ${globalColumns.map(c => `<th>${c}</th>`).join('')}
              </tr>
            </thead>
            <tbody>
  `;

  pageRows.forEach(row => {
    html += '<tr>';
    globalColumns.forEach(col => {
      html += `<td>${row[col] ?? ''}</td>`;
    });
    html += '</tr>';
  });

  html += `
            </tbody>
          </table>
        </div>
      </div>

      <div class="card-footer d-flex justify-content-between align-items-center">
        <button class="btn btn-sm btn-secondary"
          onclick="prevPage()" ${currentPage === 1 ? 'disabled' : ''}>
          Anterior
        </button>

        <span>Página ${currentPage} / ${totalPages || 1}</span>

        <button class="btn btn-sm btn-secondary"
          onclick="nextPage()" ${currentPage === totalPages ? 'disabled' : ''}>
          Siguiente
        </button>
      </div>
    </div>
  `;

  container.innerHTML = html;
}

function nextPage() {
  const totalPages = Math.ceil(globalRows.length / pageSize);
  if (currentPage < totalPages) {
    currentPage++;
    renderTable();
  }
}

function prevPage() {
  if (currentPage > 1) {
    currentPage--;
    renderTable();
  }
}

function changePageSize() {
  pageSize = parseInt(document.getElementById('pageSize').value);
  currentPage = 1;
  renderTable();
}

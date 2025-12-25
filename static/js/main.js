document.addEventListener('DOMContentLoaded', function () {
  const fileInput = document.getElementById('fileInput');
  const imgPreview = document.getElementById('imgPreview');
  const uploadForm = document.getElementById('uploadForm');
  const resultCard = document.querySelector('.result-card');

  function showPreview(file) {
    const reader = new FileReader();
    reader.onload = function (e) {
      imgPreview.innerHTML = `<img src="${e.target.result}" alt="preview" />`;
    };
    reader.readAsDataURL(file);
  }

  fileInput.addEventListener('change', function (e) {
    const f = e.target.files[0];
    if (!f) return;
    showPreview(f);
  });

  uploadForm.addEventListener('submit', function (e) {
    e.preventDefault();
    const f = fileInput.files[0];
    if (!f) {
      alert('Please choose an image first');
      return;
    }

    const fd = new FormData();
    fd.append('image', f);

    // show a loading state
    resultCard.innerHTML = '<div class="empty-state muted">Predicting…</div>';

    fetch(uploadForm.action, {
      method: 'POST',
      body: fd,
      headers: {
        'X-Requested-With': 'XMLHttpRequest',
        'Accept': 'application/json'
      }
    })
      .then(resp => {
        if (!resp.ok) throw new Error('Network response not ok');
        return resp.json();
      })
      .then(data => {
        // build result HTML
        // Build suggestions HTML
        let suggestionsHtml = '';
        if (Array.isArray(data.suggestions) && data.suggestions.length > 0) {
          suggestionsHtml = '<ul>' + data.suggestions.map(s => `<li>${s}</li>`).join('') + '</ul>';
        } else if (data.suggestions) {
          suggestionsHtml = `<p class="muted">${data.suggestions}</p>`;
        } else {
          suggestionsHtml = '<ul><li>Isolate affected plants</li><li>Prune damaged leaves</li><li>Apply recommended organic fungicide</li></ul>';
        }

        const html = `
          <div class="result-header">
            <h3>Prediction</h3>
            <div class="badge">${data.confidence}%</div>
          </div>
          <div class="result-body">
            <div class="result-image">
              <img src="${data.img_path}" alt="Uploaded leaf" />
            </div>
            <div class="result-meta">
              <h2 class="disease-name">${data.result}</h2>
              <p class="muted">Suggested action:</p>
              ${suggestionsHtml}
            </div>
          </div>
        `;
        resultCard.innerHTML = html;
      })
      .catch(err => {
        console.error(err);
        resultCard.innerHTML = `<div class="alert">Prediction failed. Try again.</div>`;
      });
  });
});

const initialImages = window.__INITIAL_IMAGES__ || [];
const initialFilters = window.__INITIAL_FILTERS__ || {};

const filterLabels = {
  garment_type: 'Garment type',
  style: 'Style',
  material: 'Material',
  color_palette: 'Color palette',
  pattern: 'Pattern',
  occasion: 'Occasion',
  consumer_profile: 'Consumer profile',
  trend_notes: 'Trend notes',
  continent: 'Continent',
  country: 'Country',
  city: 'City',
  year: 'Year',
  month: 'Month',
  time_season: 'Time season',
  designer: 'Designer'
};

function renderFilters(filters) {
  const root = document.getElementById('filters');
  root.innerHTML = '';
  Object.entries(filterLabels).forEach(([key, label]) => {
    const values = filters[key] || [];
    const wrap = document.createElement('div');
    const select = document.createElement('select');
    select.id = key;
    select.innerHTML = `<option value="">${label}</option>` + values.map(v => `<option value="${String(v)}">${String(v)}</option>`).join('');
    wrap.appendChild(select);
    root.appendChild(wrap);
  });
}

function pillGroup(title, values, css = 'pill') {
  if (!values || !values.length) return '';
  return `<div><strong>${title}:</strong><div class="pills">${values.map(v => `<span class="${css}">${v}</span>`).join('')}</div></div>`;
}

function renderImages(images) {
  document.getElementById('result-count').textContent = `${images.length} item(s)`;
  const grid = document.getElementById('grid');
  grid.innerHTML = images.map(img => {
    const a = img.attributes;
    const annotations = img.annotations || { tags: [], notes: '', observations: '' };
    return `
      <article class="card">
        <img src="${img.image_url}" alt="${img.filename}" />
        <div class="card-body">
          <h3>${img.filename}</h3>
          <p>${img.description}</p>
          ${pillGroup('AI garment type', a.garment_type)}
          ${pillGroup('AI style', a.style)}
          ${pillGroup('AI material', a.material)}
          ${pillGroup('AI color palette', a.color_palette)}
          ${pillGroup('AI trend notes', a.trend_notes)}
          <div class="meta-block">
            <div><strong>AI location:</strong> ${a.location_context?.continent || 'Unknown'} / ${a.location_context?.country || 'Unknown'} / ${a.location_context?.city || 'Unknown'}</div>
            <div><strong>AI time:</strong> ${a.time_context?.year || 'Unknown'} / ${a.time_context?.month || 'Unknown'} / ${a.time_context?.season || 'Unknown'}</div>
            <div><strong>Designer:</strong> ${a.designer || 'Unknown'}</div>
          </div>
          <div class="annotation-box">
            <h4>Designer annotations</h4>
            ${pillGroup('Tags', annotations.tags)}
            <div class="meta-block"><strong>Notes:</strong> ${annotations.notes || 'None'}</div>
            <div class="meta-block"><strong>Observations:</strong> ${annotations.observations || 'None'}</div>
            <form class="annotation-form" data-id="${img.id}">
              <input class="annotation-tags" name="tags" value="${(annotations.tags || []).join(', ')}" placeholder="tags, comma separated" />
              <textarea name="notes" rows="2" placeholder="notes">${annotations.notes || ''}</textarea>
              <textarea name="observations" rows="2" placeholder="observations">${annotations.observations || ''}</textarea>
              <button type="submit">Save annotations</button>
            </form>
          </div>
        </div>
      </article>`;
  }).join('');

  document.querySelectorAll('.annotation-form').forEach(form => {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const imageId = form.dataset.id;
      const fd = new FormData(form);
      await fetch(`/api/images/${imageId}/annotations`, { method: 'POST', body: fd });
      await applyFilters();
    });
  });
}

async function applyFilters() {
  const params = new URLSearchParams();
  Object.keys(filterLabels).forEach(key => {
    const value = document.getElementById(key)?.value;
    if (value) params.set(key, value);
  });
  const q = document.getElementById('q').value;
  const annotation = document.getElementById('annotation').value;
  if (q) params.set('q', q);
  if (annotation) params.set('annotation', annotation);
  const res = await fetch(`/api/images?${params.toString()}`);
  const data = await res.json();
  renderImages(data.items);
  renderFilters(data.filters);
  Object.keys(filterLabels).forEach(key => {
    const node = document.getElementById(key);
    if (node && params.get(key)) node.value = params.get(key);
  });
}

document.getElementById('apply-filters').addEventListener('click', applyFilters);
document.getElementById('reset-filters').addEventListener('click', () => {
  document.getElementById('q').value = '';
  document.getElementById('annotation').value = '';
  renderFilters(initialFilters);
  renderImages(initialImages);
});

renderFilters(initialFilters);
renderImages(initialImages);

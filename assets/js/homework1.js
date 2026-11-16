const prefix = document.getElementById('prefix');
const picker = document.getElementById('fork-picker');
const selected = document.getElementById('selected');
const rows = [...document.querySelectorAll('#fork-list tr')];

let visible = [];

function filterForks() {
  const query = prefix.value.trim().toLowerCase();
  history.replaceState(null, '', location.pathname + location.search + (query ? `#${encodeURIComponent(prefix.value.trim())}` : ''));
  picker.length = 1;
  selected.hidden = true;
  visible = [];
  for (const row of rows) {
    row.hidden = !row.dataset.owner.toLowerCase().startsWith(query);
    if (!row.hidden) {
      const link = row.querySelector('a');
      picker.add(new Option(link.textContent, link.href));
      visible.push(link);
    }
  }
  const count = visible.length;
  picker.disabled = count === 0;
  document.getElementById('matches').textContent = `${count} matching / ${rows.length} total forks`;
}

prefix.addEventListener('input', filterForks);
prefix.addEventListener('keydown', event => {
  if (event.key === 'Enter' && visible.length === 1) location.href = visible[0].href;
});
picker.addEventListener('change', () => {
  selected.hidden = !picker.value;
  if (picker.value) {
    selected.href = picker.value;
    selected.textContent = `Open ${picker.selectedOptions[0].textContent}`;
  }
});
try {
  prefix.value = decodeURIComponent(location.hash.slice(1));
} catch {}
filterForks();

document.addEventListener('click', async (event) => {
  const button = event.target.closest('button[data-copy]');
  if (!button) return;
  const field = document.getElementById(button.dataset.copy);
  if (!field || typeof field.value !== 'string') return;
  let status = document.getElementById('local-copy-status');
  if (!status) {
    status = document.createElement('span');
    status.id = 'local-copy-status';
    status.setAttribute('role', 'status');
  }
  button.after(status);
  try {
    await navigator.clipboard.writeText(field.value);
    status.textContent = ' Copied.';
  } catch {
    field.focus();
    field.select();
    status.textContent = ' Text selected. Use your usual copy shortcut.';
  }
});

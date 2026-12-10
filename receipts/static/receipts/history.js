let pendingRequest;

async function showHistory(url, push, focusId) {
  pendingRequest?.abort();
  const controller = new AbortController();
  pendingRequest = controller;
  try {
    const response = await fetch(url, { signal: controller.signal });
    if (!response.ok || response.redirected) {
      location.assign(response.url);
      return;
    }
    const html = await response.text();
    const next = new DOMParser().parseFromString(html, 'text/html').getElementById('receipt-history');
    if (!next) throw new Error('Missing receipt history');
    document.getElementById('receipt-history').replaceWith(next);
    if (push) history.pushState(null, '', url);
    document.getElementById(focusId || 'history-title').focus({ preventScroll: Boolean(focusId) });
  } catch {
    if (!controller.signal.aborted) location.assign(url);
  }
}

document.addEventListener('click', (event) => {
  const link = event.target.closest('#receipt-history a[data-history-link]');
  if (!link || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  event.preventDefault();
  showHistory(link.href, true, link.id);
});

window.addEventListener('popstate', () => showHistory(location.href, false));

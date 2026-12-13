/* Same-origin request helper for authenticated JSON/multipart mutations. */
window.smFetch = function(input, init = {}) {
  const url = new URL(input instanceof Request ? input.url : input, location.href);
  const method = String(init.method || (input instanceof Request ? input.method : 'GET')).toUpperCase();
  if (url.origin !== location.origin || ['GET', 'HEAD', 'OPTIONS'].includes(method)) return fetch(input, init);
  const token = document.querySelector('meta[name="sm-csrf-token"]')?.content || '';
  const headers = new Headers(init.headers || (input instanceof Request ? input.headers : undefined));
  headers.set('X-CSRF-Token', token);
  return fetch(input, {...init, headers});
};

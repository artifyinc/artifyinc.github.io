// Copy buttons on a blog article: put the whole article on the clipboard as plain text
// ("text") or as formatted text with a plain-text alternative ("html").
(function () {
  var source = document.getElementById('press-copy');
  if (!source) return;
  var article = JSON.parse(source.textContent);

  function copy(kind) {
    if (kind === 'html' && window.ClipboardItem && navigator.clipboard && navigator.clipboard.write) {
      return navigator.clipboard.write([new ClipboardItem({
        'text/html': new Blob([article.html], { type: 'text/html' }),
        'text/plain': new Blob([article.text], { type: 'text/plain' })
      })]);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(article.text);
    }
    // Browsers without the async clipboard API, and pages not served over HTTPS.
    var area = document.createElement('textarea');
    area.value = article.text;
    area.setAttribute('readonly', '');
    area.style.position = 'fixed';
    area.style.opacity = '0';
    document.body.appendChild(area);
    area.select();
    var copied = document.execCommand('copy');
    document.body.removeChild(area);
    return copied ? Promise.resolve() : Promise.reject(new Error('copy failed'));
  }

  document.querySelectorAll('button[data-copy]').forEach(function (button) {
    var label = button.textContent;
    button.addEventListener('click', function () {
      copy(button.getAttribute('data-copy')).then(function () {
        button.textContent = button.getAttribute('data-done');
        setTimeout(function () { button.textContent = label; }, 1800);
      }, function () {});
    });
  });
})();

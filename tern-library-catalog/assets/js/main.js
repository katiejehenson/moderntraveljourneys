/* Tern Library Catalog – page behavior (no dependencies) */
(function () {
  // Label table cells for the stacked mobile layout
  document.querySelectorAll('.stack').forEach(function (table) {
    var heads = Array.prototype.map.call(table.rows[0].cells, function (c) { return c.textContent; });
    table.querySelectorAll('tbody td').forEach(function (td) {
      td.setAttribute('data-l', heads[td.cellIndex] || '');
    });
  });

  // Open/close all dropdowns in a section
  document.querySelectorAll('.ddbtn').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var open = btn.getAttribute('data-open') === '1';
      document.querySelectorAll('#' + btn.getAttribute('data-target') + ' details').forEach(function (d) { d.open = open; });
    });
  });

  // A link to a row or form inside a closed dropdown opens it first
  function openTarget() {
    var id = decodeURIComponent(location.hash.slice(1));
    if (!id) return;
    var el = document.getElementById(id);
    if (!el) return;
    var d = el.closest('details');
    if (d && !d.open) { d.open = true; el.scrollIntoView(); }
  }
  window.addEventListener('hashchange', openTarget);
  openTarget();

  // Print: expand every dropdown, then restore
  var remembered = [];
  window.addEventListener('beforeprint', function () {
    remembered = [];
    document.querySelectorAll('details').forEach(function (d) { remembered.push(d.open); d.open = true; });
  });
  window.addEventListener('afterprint', function () {
    document.querySelectorAll('details').forEach(function (d, i) { if (remembered[i] === false) d.open = false; });
  });

  // Save as PDF button
  var btn = document.getElementById('pdf');
  var msg = document.getElementById('pdfmsg');
  if (btn) btn.addEventListener('click', function () {
    try { window.print(); } catch (e) { /* blocked in some embedded viewers */ }
    if (msg) msg.hidden = false;
  });
})();

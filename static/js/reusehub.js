/* Small progressive enhancements. The site works without JavaScript. */
(function () {
  // 1. Show a preview of the chosen image before uploading.
  document.querySelectorAll('input[type="file"][data-preview]').forEach(function (input) {
    var box = document.getElementById(input.dataset.preview);
    if (!box) return;
    input.addEventListener('change', function () {
      var file = input.files && input.files[0];
      if (!file) return;
      var limitMb = parseFloat(input.dataset.maxMb || '2');
      if (file.size > limitMb * 1024 * 1024) {
        alert('That image is ' + (file.size / 1048576).toFixed(1) + ' MB. The limit is ' + limitMb + ' MB.');
        input.value = '';
        return;
      }
      var reader = new FileReader();
      reader.onload = function (e) {
        box.innerHTML = '';
        var img = document.createElement('img');
        img.src = e.target.result;
        img.alt = 'Preview of the selected image';
        box.appendChild(img);
      };
      reader.readAsDataURL(file);
    });
  });

  // 2. Only ask for a price when the listing type is "For sale".
  var type = document.getElementById('id_listing_type');
  var priceRow = document.getElementById('price-row');
  if (type && priceRow) {
    var sync = function () { priceRow.hidden = type.value !== 'sale'; };
    type.addEventListener('change', sync);
    sync();
  }

  // 3. Confirm before actions that cannot be undone.
  document.querySelectorAll('form[data-confirm]').forEach(function (form) {
    form.addEventListener('submit', function (e) {
      if (!window.confirm(form.dataset.confirm)) e.preventDefault();
    });
  });
})();

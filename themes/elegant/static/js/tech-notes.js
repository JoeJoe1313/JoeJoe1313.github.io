(function () {
    'use strict';

    var search = document.getElementById('tech-notes-search');
    if (!search) {
        return;
    }

    var years = document.querySelectorAll('#tech-notes-list > section');
    var count = document.querySelector('.tech-notes-count');
    var empty = document.querySelector('.tech-notes-empty');

    function filterNotes() {
        var query = search.value.trim().toLowerCase();
        var visible = 0;
        years.forEach(function (year) {
            var matches = 0;
            year.querySelectorAll('[data-summary]').forEach(function (note) {
                var text = note.textContent + ' ' + note.dataset.summary;
                note.hidden = text.toLowerCase().indexOf(query) === -1;
                if (!note.hidden) {
                    matches += 1;
                }
            });
            year.hidden = matches === 0;
            visible += matches;
        });
        count.textContent = visible + (visible === 1 ? ' note' : ' notes');
        empty.hidden = visible !== 0;
    }

    document.querySelector('.tech-notes-search').hidden = false;
    search.addEventListener('input', filterNotes);
    window.addEventListener('pageshow', filterNotes);
    filterNotes();
}());

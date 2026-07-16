Cel.plugins.diary = {
  id: 'diary',
  name: 'Diary',
  icon: '\u{1F4D6}',

  async fetchRange(start, end) {
    const list = await Cel.db.diary.getByRange(start, end);
    const map = {};
    list.forEach(d => { map[d.date] = d; });
    return map;
  },

  renderCellHTML(date, data) {
    const entry = data ? data[date] : null;
    if (!entry) return '';
    return `<div class="day-dot day-dot-diary" title="${Cel.util.esc(entry.title || 'Diary')}">${Cel.util.esc(entry.title || 'Diary entry')}</div>`;
  },

  async renderPanel(container, date) {
    const entry = await Cel.db.diary.getByDate(date);
    const hasEntry = !!entry;
    container.innerHTML = `
      <div class="diary-panel">
        <input type="text" class="diary-title" placeholder="Title" value="${Cel.util.esc(entry?.title || '')}">
        <div class="mood-bar" id="moodBar">
          ${['😊','😄','😐','😢','😠','🤔','❤️','🎉'].map(m => `<span class="mood-emoji${entry?.mood === m ? ' active' : ''}" data-mood="${m}">${m}</span>`).join('')}
        </div>
        <textarea class="diary-content" placeholder="Write something...">${Cel.util.esc(entry?.content || '')}</textarea>
        <div class="diary-actions">
          <button class="btn-sm" id="saveDiaryBtn">${hasEntry ? 'Update' : 'Save'}</button>
          ${hasEntry ? '<button class="btn-sm btn-sm-danger" id="delDiaryBtn">Delete</button>' : ''}
        </div>
      </div>
    `;

    let selectedMood = entry?.mood || '';
    container.querySelectorAll('.mood-emoji').forEach(el => {
      el.onclick = () => {
        container.querySelectorAll('.mood-emoji').forEach(e => e.classList.remove('active'));
        el.classList.add('active');
        selectedMood = el.dataset.mood;
      };
    });

    const saveBtn = container.querySelector('#saveDiaryBtn');
    if (saveBtn) {
      saveBtn.onclick = async () => {
        const title = container.querySelector('.diary-title').value.trim();
        const content = container.querySelector('.diary-content').value.trim();
        if (!title && !content) return;
        await Cel.db.diary.save(date, title, content, selectedMood);
        Cel.app.refresh();
      };
    }

    const delBtn = container.querySelector('#delDiaryBtn');
    if (delBtn) {
      delBtn.onclick = async () => {
        if (!confirm('Delete this diary entry?')) return;
        await Cel.db.diary.delete(date);
        Cel.app.refresh();
      };
    }
  }
};

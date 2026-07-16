Cel.plugins.habits = {
  id: 'habits',
  name: 'Habits',
  icon: '\u{2705}',

  async fetchRange(start, end) {
    const logs = await Cel.db.habitLogs.getByRange(start, end);
    const map = {};
    logs.forEach(l => {
      if (!map[l.date]) map[l.date] = [];
      map[l.date].push(l.habitId);
    });
    return map;
  },

  renderCellHTML(date, data) {
    const doneIds = data ? (data[date] || []) : [];
    if (!doneIds.length) return '';

    const habits = Cel.app._habitCache || [];
    if (!habits.length) return '';

    let h = '<div class="day-habits">';
    habits.filter(hb => doneIds.includes(hb.id)).forEach(hb => {
      h += `<span class="day-habit-dot" style="background:${hb.color}" title="${Cel.util.esc(hb.name)}"></span>`;
    });
    h += '</div>';
    return h;
  },

  async renderPanel(container, date) {
    const habits = await Cel.db.habits.getAll();
    Cel.app._habitCache = habits;
    const logs = await Cel.db.habitLogs.getByDate(date);
    const doneIds = new Set(logs.map(l => l.habitId));

    container.innerHTML = `
      <div class="habits-panel">
        <div class="habits-list">
          ${habits.length === 0 ? '<p class="empty-hint">No habits defined yet. Add your first habit below.</p>' :
            habits.filter(h => h.active).map(h => `
              <label class="habit-row">
                <input type="checkbox" ${doneIds.has(h.id) ? 'checked' : ''} data-habit-id="${h.id}">
                <span class="habit-color" style="background:${h.color}"></span>
                <span class="habit-name">${Cel.util.esc(h.name)}</span>
              </label>
            `).join('')}
        </div>
        <div class="habit-manage">
          <button class="btn-sm" id="manageHabitsBtn">Manage Habits</button>
        </div>
      </div>
    `;

    container.querySelectorAll('.habit-row input').forEach(cb => {
      cb.onchange = async () => {
        await Cel.db.habitLogs.toggle(date, parseInt(cb.dataset.habitId), cb.checked);
        Cel.app.refresh();
      };
    });

    container.querySelector('#manageHabitsBtn').onclick = () => {
      Cel.plugins.habits.showManageModal();
    };
  },

  async showManageModal() {
    const habits = await Cel.db.habits.getAll();
    const html = `
      <div class="modal-overlay open" id="habitManageModal" onclick="if(event.target===this)this.remove()">
        <div class="modal" onclick="event.stopPropagation()">
          <div class="modal-header">
            <h3>Manage Habits</h3>
            <button class="btn-close" onclick="document.getElementById('habitManageModal').remove()">&times;</button>
          </div>
          <div class="modal-body">
            <div class="habit-edit-list" id="habitEditList">
              ${habits.map(h => `
                <div class="habit-edit-row" data-habit-id="${h.id}">
                  <span class="habit-color" style="background:${h.color}"></span>
                  <input type="text" value="${Cel.util.esc(h.name)}" class="habit-edit-name">
                  <input type="color" value="${h.color}" class="habit-edit-color">
                  <label class="habit-active-label"><input type="checkbox" ${h.active ? 'checked' : ''}> Active</label>
                  <button class="btn-sm btn-sm-danger btn-del-habit" data-id="${h.id}">Del</button>
                </div>
              `).join('')}
            </div>
            <div class="habit-add-row">
              <input type="text" id="newHabitName" placeholder="New habit name">
              <input type="color" id="newHabitColor" value="#10b981">
              <button class="btn-sm" id="addHabitBtn">Add</button>
            </div>
          </div>
          <div class="modal-footer">
            <button class="btn btn-cancel" onclick="document.getElementById('habitManageModal').remove()">Close</button>
            <button class="btn btn-save" id="saveHabitsBtn">Save Changes</button>
          </div>
        </div>
      </div>
    `;
    document.body.insertAdjacentHTML('beforeend', html);

    document.getElementById('addHabitBtn').onclick = async () => {
      const name = document.getElementById('newHabitName').value.trim();
      if (!name) return;
      const color = document.getElementById('newHabitColor').value;
      await Cel.db.habits.add(name, color);
      document.querySelector('#habitManageModal').remove();
      Cel.plugins.habits.showManageModal();
    };

    document.getElementById('saveHabitsBtn').onclick = async () => {
      const rows = document.querySelectorAll('#habitEditList .habit-edit-row');
      for (const row of rows) {
        const id = parseInt(row.dataset.habitId);
        const name = row.querySelector('.habit-edit-name').value.trim();
        const color = row.querySelector('.habit-edit-color').value;
        const active = row.querySelector('.habit-active-label input').checked;
        await Cel.db.habits.update(id, { name, color, active });
      }
      document.querySelector('#habitManageModal').remove();
      Cel.app.refresh();
    };

    document.querySelectorAll('.btn-del-habit').forEach(btn => {
      btn.onclick = async () => {
        const id = parseInt(btn.dataset.id);
        if (!confirm('Delete this habit? All logs will be removed.')) return;
        await Cel.db.habits.delete(id);
        document.querySelector('#habitManageModal').remove();
        Cel.plugins.habits.showManageModal();
      };
    });
  }
};
